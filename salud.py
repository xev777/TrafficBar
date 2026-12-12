"""Salud de la conexión: mide a demanda y explica en lenguaje claro dónde está el problema. Solo lee, no cambia nada.

Contacta únicamente con tu router (la puerta de enlace), con el servidor DNS que ya usa tu equipo y, si lo activas, con un
servidor público (1.1.1.1). Mide latencia, variación (jitter) y pérdida con ping ICMP, el tiempo de respuesta del DNS con
unas consultas UDP a «example.com» y, si usas Wi-Fi, la señal que dice Windows. Nada se guarda ni se envía a nadie.

Este módulo no usa la interfaz: la ventana está en salud_view.py. Las frases se devuelven como (plantilla, datos) para que
la interfaz las traduzca antes de rellenarlas.
"""
import ctypes
import ipaddress
import random
import re
import socket
import struct
import subprocess  # nosec B404
import threading
import time

from safety import powershell_exe, system_exe

PINGS = 20                 # paquetes por destino (a ~0,4 s: unos 8 segundos)
INTERVALO = 0.4
TIMEOUT_MS = 1000
PUBLICO = "1.1.1.1"        # servidor público opcional (Cloudflare); solo si el usuario lo activa
NOMBRE_DNS = "example.com"
CONSULTAS_DNS = 5
OCULTO = 0x08000000        # CREATE_NO_WINDOW
# estado de un destino: (media «bien», media «mal», jitter «bien», jitter «mal») en ms
UMBRALES = {"router": (30, 60, 10, 40), "internet": (80, 150, 15, 40)}
DNS_LENTO_MS = 150
WIFI_DEBIL = 50
SUBIDA_ALTA = 500 * 1024   # B/s: un programa que sube tanto puede estar saturando la conexión


# ---------------------------------------------------------------- ping ICMP (sin ping.exe: no depende del idioma)
class _Opciones(ctypes.Structure):
    _fields_ = [("Ttl", ctypes.c_ubyte), ("Tos", ctypes.c_ubyte), ("Flags", ctypes.c_ubyte),
                ("OptionsSize", ctypes.c_ubyte), ("OptionsData", ctypes.c_void_p)]


class _Respuesta(ctypes.Structure):
    _fields_ = [("Address", ctypes.c_ulong), ("Status", ctypes.c_ulong), ("RoundTripTime", ctypes.c_ulong),
                ("DataSize", ctypes.c_ushort), ("Reserved", ctypes.c_ushort), ("Data", ctypes.c_void_p),
                ("Options", _Opciones)]


def ping_una(ip, timeout_ms=TIMEOUT_MS):
    """Milisegundos que tarda un eco ICMP hasta `ip`, o None si no hay respuesta."""
    try:
        dest = struct.unpack("<L", socket.inet_aton(ip))[0]
        icmp = ctypes.windll.iphlpapi
        icmp.IcmpCreateFile.restype = ctypes.c_void_p
        icmp.IcmpSendEcho.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_char_p, ctypes.c_ushort,
                                      ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong]
        icmp.IcmpCloseHandle.argtypes = [ctypes.c_void_p]
    except (OSError, AttributeError):
        return None
    h = icmp.IcmpCreateFile()
    if not h or h == ctypes.c_void_p(-1).value:
        return None
    datos = b"TrafficBar"
    buf = ctypes.create_string_buffer(ctypes.sizeof(_Respuesta) + len(datos) + 16)
    try:
        t0 = time.perf_counter()
        n = icmp.IcmpSendEcho(h, dest, datos, len(datos), None, buf, len(buf), timeout_ms)
        ms = (time.perf_counter() - t0) * 1000
    finally:
        icmp.IcmpCloseHandle(h)
    if n < 1 or _Respuesta.from_buffer(buf).Status != 0:
        return None
    return ms


def resumen(rtts, perdidos):
    """Media, jitter (diferencia media entre respuestas seguidas) y % de pérdida de una serie de pings."""
    enviados = len(rtts) + perdidos
    if enviados == 0:
        return None
    m = {"enviados": enviados, "recibidos": len(rtts), "perdida": 100.0 * perdidos / enviados,
         "media": None, "jitter": 0.0, "min": None, "max": None}
    if rtts:
        m["media"] = sum(rtts) / len(rtts)
        m["min"], m["max"] = min(rtts), max(rtts)
        if len(rtts) > 1:
            m["jitter"] = sum(abs(a - b) for a, b in zip(rtts, rtts[1:])) / (len(rtts) - 1)
    return m


def medir_destino(ip, n=PINGS, intervalo=INTERVALO, ping=ping_una, parar=None):
    rtts, perdidos = [], 0
    for i in range(n):
        if parar is not None and parar.is_set():
            break
        r = ping(ip)
        if r is None:
            perdidos += 1
        else:
            rtts.append(r)
        if i < n - 1:
            time.sleep(intervalo)
    return resumen(rtts, perdidos)


def estado(m, tipo):
    """«bien», «regular», «mal» o «sinrespuesta» (el destino no contesta a ping: muchos routers lo bloquean)."""
    if m is None or not m["recibidos"]:
        return "sinrespuesta"
    mb, mm, jb, jm = UMBRALES[tipo]
    if m["perdida"] >= 5 or m["media"] >= mm or m["jitter"] >= jm:
        return "mal"
    if m["perdida"] > 1 or m["media"] > mb or m["jitter"] > jb:
        return "regular"
    return "bien"


# ---------------------------------------------------------------- lo que ya sabe tu equipo
def _ejecutar(cmd, espera=15):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=espera, creationflags=OCULTO)  # nosec B603
        return r.stdout.decode("cp850", "replace")
    except (OSError, subprocess.SubprocessError):
        return ""


def parsear_gateway(texto):
    """Puerta de enlace con menor métrica en la salida de «route print -4» (solo números: no depende del idioma)."""
    mejor = None
    for m in re.finditer(r"^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)\s+\d+\.\d+\.\d+\.\d+\s+(\d+)",
                         texto or "", re.M):
        if mejor is None or int(m.group(2)) < mejor[1]:
            mejor = (m.group(1), int(m.group(2)))
    return mejor[0] if mejor else None


def gateway():
    return parsear_gateway(_ejecutar([system_exe("route"), "print", "-4"], 10))


def parsear_ips(texto, maximo=2):
    out = []
    for linea in (texto or "").splitlines():
        try:
            ip = ipaddress.ip_address(linea.strip())
        except ValueError:
            continue
        if ip.version == 4 and not ip.is_loopback and not ip.is_unspecified and str(ip) not in out:
            out.append(str(ip))
    return out[:maximo]


def dns_servidores():
    """Servidores DNS de los adaptadores que están conectados."""
    cmd = ("Get-NetAdapter | Where-Object Status -eq 'Up' | Get-DnsClientServerAddress -AddressFamily IPv4 | "
           "ForEach-Object { $_.ServerAddresses } | Select-Object -Unique")
    return parsear_ips(_ejecutar([powershell_exe(), "-NoProfile", "-NonInteractive", "-Command", cmd], 20))


def parsear_wifi(texto):
    """{«senal»: %, «canal»: n, «banda»: texto} o None si no hay Wi-Fi conectado o Windows no lo deja leer."""
    senal = canal = None
    for linea in (texto or "").splitlines():
        m = re.search(r"(\d{1,3})\s*%", linea)
        if m and senal is None:
            senal = min(100, int(m.group(1)))
        m = re.match(r"^\s*(?:channel|canal)\s*:\s*(\d+)\s*$", linea, re.I)
        if m:
            canal = int(m.group(1))
    if senal is None:
        return None
    banda = None if canal is None else ("2,4 GHz" if canal <= 14 else "5/6 GHz")
    return {"senal": senal, "canal": canal, "banda": banda}


def wifi():
    return parsear_wifi(_ejecutar([system_exe("netsh"), "wlan", "show", "interfaces"], 10))


# ---------------------------------------------------------------- tiempo de respuesta del DNS
def construir_consulta(nombre, ident):
    qname = b"".join(bytes([len(p)]) + p.encode("ascii") for p in nombre.split(".")) + b"\x00"
    return struct.pack(">HHHHHH", ident, 0x0100, 1, 0, 0, 0) + qname + struct.pack(">HH", 1, 1)


def respuesta_valida(datos, ident):
    """¿Es una respuesta DNS a nuestra consulta? Sirve cualquier código (también «no existe»: el servidor contestó)."""
    if len(datos) < 12:
        return False
    i, flags = struct.unpack(">HH", datos[:4])
    return i == ident and bool(flags & 0x8000)


def tiempos_dns(servidor, nombre=NOMBRE_DNS, puerto=53, n=CONSULTAS_DNS, espera=2.0):
    """Milisegundos de cada consulta a `servidor` (None si no contestó)."""
    out = []
    for _ in range(n):
        ident = random.randint(1, 0xFFFF)  # nosec B311
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(espera)
                s.connect((servidor, puerto))
                t0 = time.perf_counter()
                s.send(construir_consulta(nombre, ident))
                datos = s.recv(1500)
                ms = (time.perf_counter() - t0) * 1000
            out.append(ms if respuesta_valida(datos, ident) else None)
        except OSError:
            out.append(None)
        time.sleep(0.2)
    return out


def mediana(valores):
    v = sorted(x for x in valores if x is not None)
    if not v:
        return None
    return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2


# ---------------------------------------------------------------- qué programa usa la red
def consumo_por_programa(s0, s1, segundos):
    """[(programa, bajada B/s, subida B/s)] de mayor a menor uso, comparando dos instantáneas del monitor de tráfico."""
    if not s0 or not s1 or segundos <= 0:
        return []
    antes = {r["id"]: r for r in s0["rows"]}
    acum = {}
    for r in s1["rows"]:
        a = antes.get(r["id"])
        d = max(0, r["down"] - (a["down"] if a else 0))
        u = max(0, r["up"] - (a["up"] if a else 0))
        t = acum.setdefault(r["proc"] or "?", [0, 0])
        t[0] += d
        t[1] += u
    lista = [(p, d / segundos, u / segundos) for p, (d, u) in acum.items() if d or u]
    return sorted(lista, key=lambda x: -(x[1] + x[2]))[:5]


# ---------------------------------------------------------------- el veredicto
def _m(plantilla, **datos):
    return (plantilla, datos)


def _vel(bps):
    for unidad, f in (("MB/s", 1024 ** 2), ("KB/s", 1024)):
        if bps >= f:
            return f"{bps / f:.1f} {unidad}"
    return f"{bps:.0f} B/s"


def veredicto(r):
    """`r`: resultado de diagnosticar(). Devuelve {nivel, codigo, titulo, detalle, consejos}; las frases son
    (plantilla, datos) para traducirlas antes de rellenarlas."""
    detalle, consejos = [], []
    router, gw = r.get("router"), r.get("gateway")
    wf, consumo = r.get("wifi"), r.get("consumo") or []
    er = estado(router, "router") if gw else "sinrespuesta"
    internet = [estado(m, "internet") for _ip, m in r.get("dns", [])]
    if r.get("publico") is not None:
        internet.append(estado(r["publico"], "internet"))
    internet = [e for e in internet if e != "sinrespuesta"]
    ei = "mal" if "mal" in internet else "regular" if "regular" in internet else "bien" if internet else None
    dns_ms = mediana(r.get("dns_ms") or [])
    wifi_debil = bool(wf and wf["senal"] < WIFI_DEBIL)

    if not gw:
        nivel, codigo = "mal", "sin_red"
        titulo = _m("No se encontró tu router: no parece haber conexión a la red.")
        consejos += [_m("Comprueba que el Wi-Fi o el cable de red estén conectados.")]
    elif er == "mal":
        nivel = "mal"
        if wifi_debil:
            codigo = "wifi"
            titulo = _m("Tu Wi-Fi está débil o inestable.")
            consejos += [_m("Acércate al router o ponlo en un lugar más despejado."),
                         _m("Si puedes, usa un cable de red: es lo más estable."),
                         _m("Si tu router tiene banda de 5 GHz, prueba esa: suele ir con menos interferencias.")]
        else:
            codigo = "router"
            titulo = _m("Hay problemas entre tu equipo y tu router (red local).")
            consejos += [_m("Prueba con un cable de red para descartar el Wi-Fi."),
                         _m("Reinicia el router: desenchúfalo 30 segundos."),
                         _m("Comprueba si otros aparatos de casa están usando mucha red.")]
        detalle.append(_m("Hasta tu router: respuesta media {ms:.0f} ms, variación {j:.0f} ms, pérdida {p:.0f} %.",
                          ms=router["media"] or 0, j=router["jitter"], p=router["perdida"]))
    elif ei == "mal":
        nivel, codigo = "mal", "internet"
        titulo = _m("Tu red local va bien, pero hacia Internet hay pérdida o retardo.")
        detalle.append(_m("El problema está después de tu router: tu proveedor o su línea."))
        consejos += [_m("Reinicia el router y el módem. Si sigue igual, avisa a tu proveedor con estas cifras."),
                     _m("Repite el diagnóstico en otro momento del día: si solo falla por la noche, es saturación de la zona.")]
        if gw in [ip for ip, _m2 in r.get("dns", [])]:
            detalle.append(_m("Tu DNS es tu propio router, así que esta medida no separa bien router y proveedor. "
                              "Activa la opción del servidor público para distinguirlos."))
    elif dns_ms is not None and dns_ms > DNS_LENTO_MS:
        nivel, codigo = "regular", "dns_lento"
        titulo = _m("Tu conexión funciona, pero tu DNS responde lento.")
        detalle.append(_m("Cada consulta de nombres tarda unos {ms:.0f} ms. Eso hace que las páginas tarden en empezar a cargar.",
                          ms=dns_ms))
        consejos += [_m("Cambiar a un DNS más rápido (Cloudflare 1.1.1.1, Google 8.8.8.8 o Quad9 9.9.9.9) suele ayudar.")]
    elif er == "regular" or ei == "regular":
        nivel, codigo = "regular", "regular"
        titulo = _m("Tu conexión funciona, con algo de retardo o variación.")
        consejos += [_m("Si notas cortes en videollamadas o juegos, prueba con cable o más cerca del router.")]
    else:
        nivel, codigo = "bien", "bien"
        titulo = _m("Tu conexión está bien.")
        detalle.append(_m("Si algo va lento, probablemente es ese sitio o servicio, no tu conexión."))

    if er == "sinrespuesta" and gw:
        detalle.append(_m("Tu router no responde a ping (algunos lo bloquean), así que no se pudo medir esa parte."))
    if wf and (wifi_debil or codigo == "wifi") and wf["canal"]:
        detalle.append(_m("Señal Wi-Fi: {s} %, canal {c} ({b}).", s=wf["senal"], c=wf["canal"], b=wf["banda"]))
    elif wf and (wifi_debil or codigo == "wifi" or nivel == "bien"):
        detalle.append(_m("Señal Wi-Fi: {s} %.", s=wf["senal"]))
    if consumo:
        p, d, u = consumo[0]
        detalle.append(_m("Programa que más usa la red ahora: {p} (↓ {d}, ↑ {u}).", p=p, d=_vel(d), u=_vel(u)))
        if nivel != "bien" and u >= SUBIDA_ALTA:
            consejos.insert(0, _m("{p} está subiendo mucho y puede ser la causa: ciérralo o pausa su subida y repite el diagnóstico.", p=p))
    elif not r.get("monitor"):
        detalle.append(_m("Para saber qué programa usa la red, activa el monitor de tráfico (necesita Npcap)."))
    return {"nivel": nivel, "codigo": codigo, "titulo": titulo, "detalle": detalle, "consejos": consejos}


# ---------------------------------------------------------------- orquestación
def diagnosticar(progreso=lambda texto: None, engine=None, publico=False, parar=None):
    """Mide unos 10 segundos y devuelve el resultado listo para veredicto(). Se llama desde un hilo."""
    r = {"gateway": None, "router": None, "dns": [], "dns_ms": None, "publico": None, "wifi": None,
         "consumo": None, "monitor": engine is not None, "contactados": []}
    progreso("Buscando tu router y tu DNS…")
    r["gateway"] = gateway()
    servidores = dns_servidores()
    r["wifi"] = wifi()
    if not r["gateway"]:
        return r
    destinos = [("router", r["gateway"])]
    r["contactados"].append(("Tu router", r["gateway"]))
    for ip in servidores:
        r["contactados"].append(("Tu DNS", ip))
        if ip != r["gateway"]:
            destinos.append(("dns", ip))
    if publico:
        destinos.append(("publico", PUBLICO))
        r["contactados"].append(("Servidor público (Cloudflare)", PUBLICO))
    progreso("Midiendo la conexión (unos 10 segundos)…")
    s0 = engine.snapshot() if engine is not None else None
    t0 = time.time()
    res, hilos = {}, []
    for clave, ip in destinos:
        h = threading.Thread(target=lambda c=clave, i=ip: res.__setitem__((c, i), medir_destino(i, parar=parar)),
                             daemon=True)
        h.start()
        hilos.append(h)
    if servidores:
        h = threading.Thread(target=lambda: res.__setitem__(("dnsms", ""), tiempos_dns(servidores[0])), daemon=True)
        h.start()
        hilos.append(h)
    for h in hilos:
        h.join()
    if engine is not None:
        try:
            r["consumo"] = consumo_por_programa(s0, engine.snapshot(), max(1.0, time.time() - t0))
        except Exception:
            r["consumo"] = None
    r["router"] = res.get(("router", r["gateway"]))
    for ip in servidores:
        r["dns"].append((ip, res.get(("dns", ip)) if ip != r["gateway"] else r["router"]))
    r["publico"] = res.get(("publico", PUBLICO))
    r["dns_ms"] = res.get(("dnsms", ""))
    return r
