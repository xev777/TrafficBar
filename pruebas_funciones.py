"""Pruebas de las funciones nuevas: cuota mensual, bloqueo de programas, idiomas y créditos.

    python pruebas_funciones.py

Usa carpetas temporales y un cortafuegos simulado (no crea reglas reales).
"""
import ctypes
import faulthandler; faulthandler.dump_traceback_later(240, exit=True)
import os, shutil, sys, tempfile, time
os.environ["TRAFFICBAR_LANG"] = "es"        # las comprobaciones de textos son sobre el original
tmp = tempfile.mkdtemp(prefix="navfeat_")
os.environ["APPDATA"] = os.path.join(tmp, "r"); os.environ["LOCALAPPDATA"] = os.path.join(tmp, "l")
os.makedirs(os.environ["APPDATA"]); os.makedirs(os.environ["LOCALAPPDATA"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trafficbar as n, cuota, programas
from history import History

ok = fail = 0
def check(name, cond, detail=""):
    global ok, fail
    ok += cond; fail += (not cond)
    print(f"[{'OK   ' if cond else 'FALLA'}] {name}" + (f"  → {detail}" if detail else ""))

# ---------------- cuota
h = History(os.path.join(tmp, "h.db"))
now = time.mktime((2026, 9, 20, 12, 0, 0, 0, 0, -1))
s, e = cuota.ciclo(now, 1)
check("Ciclo día 1: del 1 sep al 1 oct", time.localtime(s)[:3] == (2026, 9, 1) and time.localtime(e)[:3] == (2026, 10, 1))
s2, e2 = cuota.ciclo(now, 25)
check("Ciclo día 25 (hoy es 20): del 25 ago al 25 sep", time.localtime(s2)[:3] == (2026, 8, 25) and time.localtime(e2)[:3] == (2026, 9, 25))
s3, _ = cuota.ciclo(time.mktime((2026, 1, 10, 0, 0, 0, 0, 0, -1)), 15)
check("Ciclo cruza el año (10 ene, día 15 → 15 dic)", time.localtime(s3)[:3] == (2025, 12, 15))
check("El día se limita a 1-28", cuota.ciclo(now, 99)[0] == cuota.ciclo(now, 28)[0])
GB = 1024 ** 3
for d in range(0, 19):                                    # 2 GB de bajada y 0,5 de subida por día
    h.add_minute(s + d * 86400 + 600, 2 * GB, GB // 2)
cfg = {"quota_gb": 50.0, "quota_day": 1, "quota_count": "both"}
r = cuota.resumen(h, cfg, now)
check("Suma exacta del ciclo", r["used"] == 19 * int(2.5 * GB), f"{r['used'] / GB:.1f} GB")
check("Porcentaje y días restantes", abs(r["pct"] - 95.0) < 0.1 and r["days_left"] == 10, f"{r['pct']:.1f} %, {r['days_left']} días")
check("Proyección supera la cuota", r["projected"] > r["quota"])
cfg2 = dict(cfg, quota_count="down")
check("«Solo bajada» cuenta menos", cuota.resumen(h, cfg2, now)["used"] == 19 * 2 * GB)
check("Sin cuota → porcentaje 0 y sin error", cuota.resumen(h, {"quota_gb": 0, "quota_day": 1}, now)["pct"] == 0)
got = []
cuota.comprobar_alertas(h, cfg, lambda k, t, d: (got.append(k), h.add_alert(k, t, d)), now)
cuota.comprobar_alertas(h, cfg, lambda k, t, d: (got.append(k), h.add_alert(k, t, d)), now)
check("Avisa una sola vez por umbral (80 % sí, 100 % aún no)", got == ["quota80"], str(got))
h.add_minute(s + 20 * 86400, 5 * GB, 0)
now2 = now + 86400 * 2
cuota.comprobar_alertas(h, cfg, lambda k, t, d: (got.append(k), h.add_alert(k, t, d)), now2)
check("Al superar el 100 % avisa una vez más", got == ["quota80", "quota100"], str(got))
d = h.daily(s, e)
check("Consumo por día agrupado", len(d) >= 19 and d[0]["d"] == 0)
hp = History(os.path.join(tmp, "hp.db"))        # base propia: los datos fijos de arriba dependen de la fecha de hoy
hp.add_minute(int(time.time() - 40 * 86400), 1, 1); hp.add_alert("x", "viejo", "", "")
hp.purge(30)
check("La purga conserva 62 días de tráfico", hp.totals(time.time() - 45 * 86400, time.time() - 35 * 86400) == (1, 1))

# ---------------- programas
progdir = os.path.join(tmp, "app"); os.makedirs(progdir)
exe = os.path.join(progdir, "Mi Programa (x86).exe"); open(exe, "wb").write(b"MZ")
programas.configurar(os.path.join(tmp, "bloq.json"))
check("Acepta un .exe normal", programas.validar(exe)[0])
sysexe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "notepad.exe")
check("Rechaza componentes de Windows", not programas.validar(sysexe)[0], programas.validar(sysexe)[1])
for bad in ("", "svchost.exe", r"C:\x\..\y.exe", 'C:\\a"b.exe', exe.replace(".exe", ".txt"), exe + "x", "a" * 400 + ".exe", "C:\\x\x00.exe"):
    check(f"Rechaza ruta inválida {bad[:22]!r}", not programas.validar(bad)[0])
prot = os.path.join(progdir, "svchost.exe"); open(prot, "wb").write(b"MZ")
check("Rechaza nombres protegidos aunque estén en otra carpeta", not programas.validar(prot)[0])
check("El nombre de regla es estable y lleva el prefijo", programas.nombre_regla(exe) == programas.nombre_regla(exe.upper()) and programas.nombre_regla(exe).startswith(programas.PREFIJO))

calls = []
def fake(*a):
    calls.append(a); return 0, "Aceptar"
programas._netsh = fake
programas.es_admin = lambda: False
ok1, why = programas.bloquear(exe, 60)
check("Sin administrador no toca el cortafuegos", not ok1 and not calls, why[:50])
programas.es_admin = lambda: True
ok2, _ = programas.bloquear(exe, 60)
adds = [c for c in calls if c[0] == "add"]
check("Crea dos reglas (salida y entrada) con argumentos separados", ok2 and len(adds) == 2 and {c[3] for c in adds} == {"dir=out", "dir=in"} and f"program={exe}" in adds[0], str(adds[0])[:110])
check("El estado queda guardado con caducidad", programas.listar()[0]["hasta"] > time.time() and programas.bloqueado(exe))
calls.clear(); ok3, _ = programas.desbloquear(exe)
check("Desbloquear borra la regla y el estado", ok3 and calls and calls[0][0] == "delete" and not programas.listar())
programas.bloquear(exe, 1)
lst = programas.listar(); lst[0]["hasta"] = time.time() - 5; programas._guardar(lst)
check("Los bloqueos vencidos se levantan solos", programas.caducados() == ["Mi Programa (x86).exe"] and not programas.listar())
import json
json.dump([{"nombre": "x", "ruta": exe, "regla": "Regla de OTRO programa", "desde": 0, "hasta": 0}], open(os.path.join(tmp, "bloq.json"), "w"))
check("Ignora reglas que no son de TrafficBar (no las toca)", programas.listar() == [])
open(os.path.join(tmp, "bloq.json"), "w").write("{corrupto")
check("Estado corrupto no rompe nada", programas.listar() == [])
programas.bloquear(exe, 0); calls.clear()
check("«Quitar todos» (desinstalación) borra las reglas", programas.quitar_todos() == 1 and calls[0][0] == "delete" and not programas.listar())

# ---------------- ventanas
app = n.Floating(); app.geometry("+300+60"); app.update(); app.watcher.stop()
def pump(s=.4):
    t = time.time()
    while time.time() - t < s: app.update(); time.sleep(0.02)
n.HIST = h
app.win_quota(); pump(.6)
w = app._quota
check("Ventana de cuota abre y muestra el ciclo", "usados" in w.head.cget("text"), w.head.cget("text"))
w.gb.set("40"); w.day.set("5"); w.mode.set("solo bajada"); w.save(); pump(.2)
check("Guardar cuota persiste en la configuración", n.CFG["quota_gb"] == 40.0 and n.CFG["quota_day"] == 5 and n.CFG["quota_count"] == "down")
programas.configurar(os.path.join(tmp, "bloq2.json")); programas.bloquear(exe, 0)
app.win_blocked(); pump(.4)
check("Ventana de bloqueados lista el programa", len(app._blocked.tree.get_children()) == 1)
app._blocked.tree.selection_set(app._blocked.tree.get_children()[0]); app._blocked.unblock(); pump(.2)
check("Desbloquear desde la ventana", not programas.listar())
json.dump({"quota_gb": "abc", "quota_day": 99, "quota_count": "x"}, open(n.CFG_FILE, "w"))
c = n.load_cfg()
check("Una configuración de cuota dañada se sanea", c["quota_gb"] == 0.0 and c["quota_day"] == 28 and c["quota_count"] == "both")

# ---------------- idiomas
import re
import i18n, json as _j
AQUI = os.path.dirname(os.path.abspath(__file__))
IDIOMAS = os.path.join(AQUI, "idiomas")
d = os.path.join(tmp, "packs"); os.makedirs(d)
def pack(name, datos):
    p = os.path.join(d, name); open(p, "w", encoding="utf-8").write(_j.dumps(datos, ensure_ascii=False)); return p
good = {"meta": {"code": "fr", "name": "Français", "version": 1, "author": "x"},
        "strings": {"Guardar": "Enregistrer", "Bloqueadas: {}": "Bloquées : {}", "{} de {}": "{2} sur {1}", "Hola\nmundo": "Salut\nmonde"}}
p, e = i18n.leer_pack(pack("good.json", good))
check("Un pack válido se lee", p and p["code"] == "fr" and len(p["strings"]) == 4)
for nombre, datos in {
    "no es un dict": [1, 2], "sin strings": {"meta": {"code": "fr"}}, "código «es» (reservado)": {"meta": {"code": "es"}, "strings": {"a": "b"}},
    "código con ruta": {"meta": {"code": "../evil"}, "strings": {"a": "b"}}, "código en mayúsculas": {"meta": {"code": "FR"}, "strings": {"a": "b"}},
    "código larguísimo": {"meta": {"code": "x" * 50}, "strings": {"a": "b"}}, "sin entradas útiles": {"meta": {"code": "fr"}, "strings": {"a": "", "b": 3}},
}.items():
    check(f"Rechaza pack: {nombre}", i18n.leer_pack(pack("m.json", datos))[0] is None)
big = {"meta": {"code": "fr"}, "strings": {str(i): "x" for i in range(7000)}}
check("Rechaza demasiadas entradas", i18n.leer_pack(pack("big.json", big))[0] is None)
open(os.path.join(d, "huge.json"), "w").write("{" + " " * 3_000_000 + "}")
check("Rechaza un archivo enorme sin leerlo", i18n.leer_pack(os.path.join(d, "huge.json"))[0] is None)
open(os.path.join(d, "roto.json"), "w").write("{no es json")
check("Un JSON roto no rompe nada", i18n.leer_pack(os.path.join(d, "roto.json"))[0] is None)
open(os.path.join(d, "bin.json"), "wb").write(b"\xff\xfe\x00\x01" * 50)
check("Un archivo binario no rompe nada", i18n.leer_pack(os.path.join(d, "bin.json"))[0] is None)
hostil = {"meta": {"code": "de", "name": "Deutsch\u202e\x00" + "N" * 100}, "strings": {
    "Guardar": "Sp\u202eeichern\x07", "Uno {}": "Eins {5}", "Dos {}": "Zwei {} {}", "Tres {} y {}": "{2}-{1}", "Ok": "{__class__}"}}
ph, _ = i18n.leer_pack(pack("h.json", hostil))
check("Quita controles y marcas RTL de nombres y textos", ph and "\u202e" not in ph["name"] and "\x00" not in ph["name"] and ph["strings"]["Guardar"] == "Speichern" and len(ph["name"]) <= 40, str(ph["name"])[:30])
check("Descarta marcadores imposibles ({5}, más huecos de los que hay)", "Uno {}" not in ph["strings"] and "Dos {}" not in ph["strings"])
check("Conserva los reordenados válidos", ph["strings"].get("Tres {} y {}") == "{2}-{1}")
i18n.activar("fr", [(d, False)])
check("Traducción exacta", i18n.tr("Guardar") == "Enregistrer")
check("Plantilla con partes variables", i18n.tr("Bloqueadas: 42") == "Bloquées : 42")
check("Marcadores reordenados", i18n.tr("3 de 9") == "9 sur 3")
check("Conserva espacios de los bordes", i18n.tr("  Guardar  ") == "  Enregistrer  ")
check("Texto de varias líneas, línea a línea", i18n.tr("Hola\nmundo") == "Salut\nmonde" and i18n.tr("Guardar\nBloqueadas: 7") == "Enregistrer\nBloquées : 7")
check("Lo que no está traducido queda igual", i18n.tr("Algo raro 123") == "Algo raro 123")
t0 = time.time(); i18n.tr("x" * 200000); i18n.tr(("{} de " * 500) + "fin"); i18n.tr("a de " * 40000)
check("Textos gigantes no cuelgan (sin regex)", time.time() - t0 < 1.0, f"{time.time() - t0:.3f} s")
i18n._st["tmpl"].append(("Z", ["Z", "", "", "", "", "", "Q"], "{}{}{}{}{}"))
t0 = time.time(); i18n.tr("Z" + "a" * 3000 + "x"); check("Plantilla con muchos huecos no explota", time.time() - t0 < 0.5)
i18n.activar("fr", [(d, False)])
check("«{__class__}» no se evalúa como código", i18n.tr("Ok") in ("{__class__}", "Ok"))
user = os.path.join(tmp, "userlang")
pk, err = i18n.importar(pack("good2.json", good), user)
check("Importar guarda una copia limpia con el nombre del código", pk and os.path.exists(os.path.join(user, "fr.json")) and not os.path.exists(os.path.join(user, "good2.json")))
pk2, err2 = i18n.importar(pack("evil.json", {"meta": {"code": "../../evil"}, "strings": {"a": "b"}}), user)
check("Un código con ruta no puede escribir fuera de la carpeta", pk2 is None and not os.path.exists(os.path.join(tmp, "evil.json")) and len(os.listdir(user)) == 1)
lst = i18n.paquetes([(IDIOMAS, True), (user, False)])
check("Se listan el inglés incluido y el pack del usuario", "en" in lst and "fr" in lst and lst["en"]["builtin"] and not lst["fr"]["builtin"])
check("La plantilla no cuenta como idioma", "xx" not in lst)
check("Un idioma inexistente vuelve al original", i18n.activar("zz", [(user, False)]) is False and i18n.idioma() == "es")
ok_en = i18n.activar("en", [(IDIOMAS, True)])
check("El inglés incluido carga y traduce", ok_en and i18n.tr("Guardar") == "Save" and i18n.tr("12 bloq.") == "12 blocked")
en, _ = i18n.leer_pack(os.path.join(IDIOMAS, "en.json"))
malos = [k for k, v in en["strings"].items() if len(i18n.HOLE_RE.findall(v)) != len(i18n.HOLE_RE.findall(k))]
check("En el pack de inglés cada traducción conserva sus {}", not malos, str(malos[:2]))
import extraer_textos as ex
ids = set(ex.extraer())
falta = [k for k in ids if k not in en["strings"] and len(k) > 12 and " " in k and not k.startswith(("<script", "Get-", "%", "[", '"'))
         and not re.fullmatch(r"[\w.\-() /{}]+", k) and k not in ("TrafficBar block:", "pcap_activate = {}", "🌐 Idioma / Language")]
check("El inglés cubre las frases de la interfaz", len(falta) == 0, f"{len(falta)} sin traducir: {falta[:2]}")
import tkinter as tk
from tkinter import ttk
lb = tk.Label(app, text="Guardar"); mn = tk.Menu(app, tearoff=0); mn.add_command(label="Cerrar")
tv = ttk.Treeview(app, columns=("a",), show="headings"); tv.heading("a", text="Programa"); tv.insert("", "end", values=("Hoy",))
tx = tk.Text(app); tx.insert("end", "Cancelar")
check("Etiquetas, menús, tablas y cuadros de texto se traducen", lb.cget("text") == "Save" and mn.entrycget(0, "label") == "Close" and tv.heading("a", "text") == "Program" and tv.item(tv.get_children()[0], "values")[0] == "Today" and tx.get("1.0", "end").strip() == "Cancel")
i18n.activar("es", [])
check("En español todo queda como el original", tk.Label(app, text="Guardar").cget("text") == "Guardar")
import ayuda
check("Los créditos incluyen al autor", ayuda.CREDITOS["autor"] == "Fernando Erazo")
def about_text(dons=None, repo=""):
    ayuda.CREDITOS["donaciones"] = dons or []; ayuda.CREDITOS["repo"] = repo
    hw = ayuda.HelpWindow(app, "Acerca de", n.CFG, n.save_cfg, n.DATA_DIR); t = hw.txt.get("1.0", "end"); hw.destroy(); return t
t0_ = about_text()
check("Acerca de muestra los créditos", "Diseño y dirección: Fernando" in t0_ and "Claude" in t0_)
check("Sin donaciones configuradas no aparece nada de donar", "Apoyar el proyecto" not in t0_ and "Código fuente" not in t0_)
t1_ = about_text([{"nombre": "PayPal", "url": "https://paypal.me/x"}, {"nombre": "Malo", "url": "javascript:alert(1)"}, {"nombre": "Cartera", "texto": "abc123"}], "https://github.com/x/TrafficBar")
btns = []
def walk(w):
    for c in w.winfo_children(): yield c; yield from walk(c)
hw = ayuda.HelpWindow(app, "Acerca de", n.CFG, n.save_cfg, n.DATA_DIR)
etiquetas = [b.cget("text") for b in walk(hw.txt) if b.winfo_class() == "Button"]
hw.destroy()
check("Con donaciones válidas aparece la sección opcional", "Apoyar el proyecto (opcional)" in t1_ and "Comprueba siempre" in t1_)
check("Solo se aceptan enlaces https:// (no javascript:)", any("PayPal" in x for x in etiquetas) and not any("Malo" in x for x in etiquetas), str(etiquetas))
ayuda.CREDITOS["donaciones"] = []; ayuda.CREDITOS["repo"] = ""


# ---------------- apps de la Tienda (exención de loopback)
import tienda
tienda.configurar(os.path.join(tmp, "datos_tienda")); os.makedirs(os.path.join(tmp, "datos_tienda"))
WA, ST, EV = "5319275A.WhatsAppDesktop_cv1g1gvanyjgm", "Microsoft.WindowsStore_8wekyb3d8bbwe", "Malo.App_" + "a" * 13
llamadas = []
listado = _j.dumps([{"Name": "5319275A.WhatsAppDesktop", "PackageFamilyName": WA},
                    {"Name": "Microsoft.WindowsStore", "PackageFamilyName": ST},
                    {"Name": "Otra.App", "PackageFamilyName": "Otra.App_8wekyb3d8bbwe"},
                    {"Name": "Sin.Formato", "PackageFamilyName": "no valido; calc"}])
salida_s = ("Lista de exenciones de bucle invertido de aplicaciones\\n\\n    [1] -----------------------------------------------------------------\\n"
            "        Nombre: microsoft.windowsstore_8wekyb3d8bbwe\\n        SID: S-1-15-2-1\\n")


def fake_run(args, timeout=40):
    llamadas.append(list(args))
    if "LoopbackExempt" in " ".join(map(str, args)) and "-s" in args:
        return 0, salida_s
    if "LoopbackExempt" in " ".join(map(str, args)):
        return 0, "Aceptar"
    return 0, listado


tienda._run = fake_run
apps = tienda.apps_instaladas()
check("Lista las apps instaladas y descarta nombres inválidos", [a["pfn"] for a in apps] == [WA, "Otra.App_8wekyb3d8bbwe", ST][:0] + sorted([WA, ST, "Otra.App_8wekyb3d8bbwe"], key=str.lower) or len(apps) == 3, str([a["pfn"] for a in apps]))
check("Nunca acepta un nombre con espacios, «;» o comandos", not any(" " in a["pfn"] or ";" in a["pfn"] for a in apps))
check("Lee las exenciones que ya existen (también en Windows en español)", tienda.exentas() == {ST.lower()})
check("Expresión de nombres: rechaza inyección y formatos raros", not any(tienda.PFN_RE.match(x) for x in ("a b_" + "a" * 13, "x;calc_" + "a" * 13, "../x_" + "a" * 13, "x_corto", "x_" + "A" * 13, "")))
tienda.es_admin = lambda: False
r = tienda.aplicar([WA], [])
check("Sin administrador no cambia nada", r["ok"] == [] and r["error"] and not any("-a" in c for c in llamadas))
tienda.es_admin = lambda: True
llamadas.clear()
r = tienda.aplicar([WA, EV, "x; calc"], [])
add = [c for c in llamadas if "-a" in c]
check("Añade solo lo que está instalado y con argumentos separados (sin shell)", r["ok"] == [WA] and len(add) == 1 and add[0][-1] == f"-n={WA}" and len(r["error"]) == 2, str(add[:1]))
check("Se apunta lo que hizo TrafficBar", tienda.gestionadas() == {WA.lower()})
llamadas.clear()
r = tienda.aplicar([], [ST, WA])
rem = [c for c in llamadas if "-d" in c]
check("Solo quita lo que TrafficBar creó (nunca una exención ajena)", r["ok"] == [WA] and len(rem) == 1 and any(e[0] == ST for e in r["error"]) and tienda.gestionadas() == set())
tienda.aplicar([WA], [])
n_ = tienda.quitar_todas()
check("Al desinstalar se quitan las de TrafficBar", n_ == 1 and tienda.gestionadas() == set())
# pedido elevado
import json as _jj
pedido = tienda._cfg["pedido"]
_jj.dump({"hora": time.time(), "agregar": [WA], "quitar": []}, open(pedido, "w"))
res = tienda.ejecutar_pedido()
check("El pedido de la copia elevada se aplica, se borra y deja resultado", res["ok"] == [WA] and not os.path.exists(pedido) and os.path.exists(tienda._cfg["resultado"]))
_jj.dump({"hora": time.time() - 4000, "agregar": [ST], "quitar": []}, open(pedido, "w"))
llamadas.clear(); res = tienda.ejecutar_pedido()
check("Un pedido caducado (más de 5 min) se ignora", res["ok"] == [] and not any("-a" in c for c in llamadas))
open(pedido, "w").write("{corrupto"); res = tienda.ejecutar_pedido()
check("Un pedido corrupto no rompe nada", res["ok"] == [])
tienda._guardar_estado([WA, "x; calc", 5, "../x_" + "a" * 13])
check("El estado en disco solo conserva nombres válidos", tienda.gestionadas() == {WA.lower()})
tienda._guardar_estado([])
# ventana
tienda.es_admin = lambda: False
app.win_tienda(); t1 = time.time()
while time.time() - t1 < 3 and not app._tienda.filas: pump(.1)
w = app._tienda
check("La ventana lista las apps y marca las que ya tienen exención", len(w.filas) == 3 and sum(f["exenta"] for f in w.filas.values()) == 1, str(len(w.filas)))
w.recomendadas()
marcadas = sorted(f["nombre"] for f in w.filas.values() if f["marcada"])
check("«Marcar las recomendadas» marca WhatsApp y la Tienda", any("WhatsApp" in x for x in marcadas) and any("WindowsStore" in x for x in marcadas), str(marcadas))
ajena = next(i for i, f in w.filas.items() if f["exenta"])
w.tree.event_generate("<Button-1>", x=5, y=5)
w.filas[ajena]["propia"] = False
class E_: pass
ev = E_(); ev.x, ev.y = 5, 5
w.tree.identify_row = lambda y: ajena; w.tree.identify_column = lambda x: "#1"
antes = w.filas[ajena]["marcada"]; w._clic(ev)
check("Una exención ajena no se puede desmarcar desde TrafficBar", w.filas[ajena]["marcada"] == antes)
w.destroy()
# el aviso de una sola vez
n.CFG["store_hint"] = False; avisos = []
app._notify = lambda t, m: avisos.append(t); app._store_hint(); app._store_hint()
check("El aviso de las apps de la Tienda sale una sola vez (sin ventana emergente)", len(avisos) == 1 and n.CFG["store_hint"] is True)


# ---------------- Defender: patrones que se han comportado como malware
import glob as _glob
malos = []
for f in _glob.glob(os.path.join(AQUI, "*.py")):
    if os.path.basename(f).startswith("pruebas_"):
        continue
    for i, ln in enumerate(open(f, encoding="utf-8").read().splitlines(), 1):
        if "ShellExecuteW" in ln and '"runas"' in ln and re.search(r",\s*0\)\s*>\s*32", ln):
            malos.append(f"{os.path.basename(f)}:{i}")
check("Ninguna elevación (runas) se lanza con la ventana OCULTA (Defender lo marca como malware)", not malos, str(malos))

# ---------------- recuperar la barra si queda fuera de la pantalla (p. ej. al quitar un monitor)
app.geometry("+50000+50000")           # posición imposible: ningún monitor real llega ahí
n.CFG["bar_dock"] = "top"
app._acts.put("reset_position")
app._poll_acts()
app.update_idletasks()
mx, my = app.winfo_x(), app.winfo_y()
left, top, right, bottom = n.monitor_work_area(0, 0)
check("«Restaurar posición» devuelve la barra al monitor principal, visible y sin anclar",
      left <= mx <= right and top <= my <= bottom and n.CFG["bar_dock"] is None
      and app.state() != "withdrawn")
import tray as _tray
tr_test = _tray.Tray("x.ico", lambda a: None, lambda: {"proxy_on": False, "unseen": 0, "has_report": False,
                                                        "autostart": False, "can_autostart": False})
check("El menú de la bandeja incluye la opción de restaurar posición",
      any(item and item[1] == "reset_position" for item in tr_test._items()))
_fin = []
tr_fin = _tray.Tray("x.ico", lambda a: None, lambda: {"proxy_on": False, "unseen": 0, "has_report": False,
                                                       "autostart": False, "can_autostart": False},
                    on_end_session=lambda: _fin.append(1))
check("Al apagar Windows (WM_ENDSESSION) la bandeja restaura el proxy y permite el cierre",
      tr_fin._proc(0, _tray.WM_QUERYENDSESSION, 0, 0) == 1 and tr_fin._proc(0, _tray.WM_ENDSESSION, 1, 0) == 0
      and _fin == [1])
tr_fin._proc(0, _tray.WM_ENDSESSION, 0, 0)
check("Si el cierre de sesión se cancela (wParam=0) no se restaura nada", _fin == [1])
check("La bandeja de la app está conectada a la restauración de emergencia del proxy",
      app.tray is None or app.tray.on_end_session == app._emergency_restore)

# ---------------- telemetría: detección, historial y ventana
import traffic_monitor as tm
check("Detecta un dominio de telemetría conocido y sus subdominios, no cosas al azar",
      tm.is_telemetry("vortex.data.microsoft.com") and tm.is_telemetry("a.b.sentry.io")
      and not tm.is_telemetry("example.com") and not tm.is_telemetry(""))

h2 = History(os.path.join(tmp, "h2.db"))
h2.add_alert("telemetry", "Chrome envió telemetría a sentry.io", "detalle", "Chrome")
h2.add_alert("new", "Nuevo programa", "detalle", "Otro")
check("alerts_by_kind solo devuelve las del tipo pedido",
      len(h2.alerts_by_kind("telemetry")) == 1 and h2.alerts_by_kind("telemetry")[0]["proc"] == "Chrome")
check("unseen_alerts(kind) cuenta solo ese tipo, sin kind cuenta todas",
      h2.unseen_alerts("telemetry") == 1 and h2.unseen_alerts() == 2)
h2.mark_alerts_seen("telemetry")
check("mark_alerts_seen(kind) no marca como leídas las de otro tipo",
      h2.unseen_alerts("telemetry") == 0 and h2.unseen_alerts("new") == 1)

import watcher as wt
class _FakeEngine:
    def snapshot(self):
        return {"rows": [{"proc": "Chrome", "host": "sentry.io", "company": "", "cat": "telemetry",
                          "active": True}]}
avisos_tel = []
w = wt.Watcher(h2, lambda: n.CFG, lambda t, m: avisos_tel.append(t), lambda: _FakeEngine())
w.check_telemetry()
check("El vigilante registra una alerta al ver tráfico activo a un servidor de telemetría",
      len(h2.alerts_by_kind("telemetry")) == 2 and bool(avisos_tel))
w.check_telemetry()
check("No repite la misma alerta antes de que pase el tiempo de espera (cooldown)",
      len(h2.alerts_by_kind("telemetry")) == 2)

from telemetria import TelemetryWindow
avisos_badge = []
tw = TelemetryWindow(app, h2, lambda: avisos_badge.append(1))
tw.refresh()
check("La ventana de telemetría lista las detecciones guardadas", len(tw.rows) == 2)
check("Abrirla marca como leídas sus detecciones y avisa a la barra para refrescar el contador",
      h2.unseen_alerts("telemetry") == 0 and bool(avisos_badge))
tw.destroy()
check("El menú de la bandeja incluye Telemetría detectada",
      any(item and item[1] == "telemetria" for item in tr_test._items()))

# ---------------- punto verde junto a «Tráfico»: activo solo con captura por programa real
class _FakeBgEngine:
    running = True
app.bg_engine = None
app._update_traffic_led()
apagado = app.traffic_led.itemcget(app._traffic_led_dot, "fill")
app.bg_engine = _FakeBgEngine()
app._update_traffic_led()
encendido = app.traffic_led.itemcget(app._traffic_led_dot, "fill")
check("El punto junto a «Tráfico» se enciende en verde solo con captura por programa activa",
      encendido == "#3fb97f" and apagado != encendido)
check("El botón de «Tráfico» no cambia de color con el modo administrador",
      app._btns["traffic"].cget("bg") == "#1f6fa8")
app.bg_engine = None

# ---------------- exportación a CSV
import csv
import exportar
check("CSV: las celdas que empiezan por = + - @ se neutralizan (inyección de fórmulas)",
      all(exportar.celda(x).startswith("'") for x in ("=1+1", "+cmd", "-2", "@SUM(A1)")) and exportar.celda("chrome.exe") == "chrome.exe")
he = History(os.path.join(tmp, "he.db"))
t0 = int(time.time()) - 3 * 86400
he.add_minute(t0 + 60, 5 * 1024 * 1024, 1024 * 1024)
he.add_proc_minute(t0 + 60, '=HYPERLINK("http://x")', 4 * 1024 * 1024, 0)
he.add_proc_minute(t0 + 60, "chrome.exe", 1024 * 1024, 1024 * 1024)
filas = exportar.filas_uso(he, t0, t0 + 86400)
check("CSV: incluye el día y los programas del rango con los MB correctos",
      ("dia" in {f[0] for f in filas}) and ("programa", "chrome.exe", 1.0, 1.0) in filas)
rcsv = os.path.join(tmp, "uso.csv")
n = exportar.escribir_csv(rcsv, filas)
leidas = list(csv.reader(open(rcsv, encoding="utf-8-sig", newline="")))
check("CSV: se escribe con cabecera y el nombre peligroso queda neutralizado",
      n == len(filas) and leidas[0][0] == "tipo" and any(r[1].startswith("'=HYPERLINK") for r in leidas[1:]))

# ---------------- aviso de programa nuevo con clic para bloquear
import tray as _tray2
_avisos_b = []
hb = History(os.path.join(tmp, "hb.db"))
hb.add_program("viejo.exe|c:\\viejo.exe", "viejo.exe", "C:\\viejo.exe", baseline=True)
wb = wt.Watcher(hb, lambda: n.CFG, lambda *a: _avisos_b.append(a), lambda: None)
wb.baseline_pending = False
wb.process_connections([(1, "8.8.8.8", 443)], lambda pid: ("nuevo.exe", "C:\\Apps\\nuevo.exe"))
wb.process_connections([(2, "8.8.4.4", 443)], lambda pid: ("sinruta.exe", ""))
check("Programa nuevo con ruta: el aviso trae (nombre, ruta) para bloquearlo y la invitación a hacer clic",
      len(_avisos_b) == 2 and len(_avisos_b[0]) == 3 and _avisos_b[0][2] == ("nuevo.exe", "C:\\Apps\\nuevo.exe")
      and "bloquear" in _avisos_b[0][1].lower())
check("Programa nuevo sin ruta conocida: aviso normal, sin acción de bloqueo", len(_avisos_b[1]) == 2)
_posts = []
tb = _tray2.Tray("x.ico", _posts.append, lambda: {"proxy_on": False, "unseen": 0, "has_report": False,
                                                    "bar_visible": True, "autostart": False})
_f = lambda: None
tb._accion_globo = (_f, time.time() + 60); tb._clic_globo()
tb._clic_globo()
check("Bandeja: el clic en el globo ejecuta la acción una sola vez", _posts == [_f])
tb._accion_globo = (_f, time.time() - 1); _posts.clear(); tb._clic_globo()
check("Bandeja: un clic en un globo viejo (más de 60 s) no hace nada", _posts == [])
import programas as _pg
from tkinter import messagebox as _mb
_o = (_pg.es_admin, _pg.preguntar, _pg.bloquear, _mb.showinfo, _mb.showerror)
_llam = {"bloq": [], "msg": []}
_mb.showinfo = lambda *a, **k: _llam["msg"].append(a)
_mb.showerror = lambda *a, **k: _llam["msg"].append(a)
_pg.bloquear = lambda ruta, m: (_llam["bloq"].append((ruta, m)), (True, ""))[1]
_pg.es_admin = lambda: False
_pg.preguntar = lambda *a: 60
app.block_from_alert("nuevo.exe", "C:\\Apps\\nuevo.exe")
check("Bloquear desde el aviso sin permisos de administrador: avisa y no crea reglas", _llam["bloq"] == [] and bool(_llam["msg"]))
_pg.es_admin = lambda: True; _pg.preguntar = lambda *a: None
app.block_from_alert("nuevo.exe", "C:\\Apps\\nuevo.exe")
check("Bloquear desde el aviso: si el usuario cancela la confirmación no se bloquea nada", _llam["bloq"] == [])
_pg.preguntar = lambda *a: 60
app.block_from_alert("nuevo.exe", "C:\\Apps\\nuevo.exe")
check("Bloquear desde el aviso: tras confirmar se bloquea esa ruta durante los minutos elegidos",
      _llam["bloq"] == [("C:\\Apps\\nuevo.exe", 60)])
_pg.es_admin, _pg.preguntar, _pg.bloquear, _mb.showinfo, _mb.showerror = _o

# ---------------- temas de color y opacidad de la barra
import temas as _tm
import trafficbar as _tb
check("Temas: hay 4 y el texto tiene contraste suficiente (WCAG ≥ 4.5) en todos",
      len(_tm.TEMAS) == 4 and all(
          _tm.contraste(p["fg"], p["bg"]) >= 4.5 and _tm.contraste(p["fg"], p["btn"]) >= 4.5
          and _tm.contraste(p["fg"], p["field"]) >= 4.5 and _tm.contraste(p["muted"], p["bg"]) >= 4.5
          and _tm.contraste("#ffffff", p["accbtn"]) >= 4.5
          for _, p in _tm.TEMAS.values()))
check("Temas: los botones de acento y el texto sobre el color de acento se leen (claro, discreto, alto contraste)",
      all(_tm.contraste(_tm.paleta(k)["accfg"], _tm.paleta(k)["acc"]) >= 4.5 for k in ("quiet", "light", "contrast")))
check("Temas y opacidad: valores raros en config.json se corrigen",
      _tm.nombre_valido("hack") == "dark" and _tm.nombre_valido(None) == "dark"
      and _tm.opacidad_valida(5) == 30 and _tm.opacidad_valida(500) == 100
      and _tm.opacidad_valida("x") == 100 and _tm.opacidad_valida(float("nan")) == 100 and _tm.opacidad_valida(True) == 100
      and _tb.sanitize_cfg({"bar_theme": {"x": 1}, "bar_opacity": -3})["bar_theme"] == "dark"
      and _tb.sanitize_cfg({"bar_opacity": -3})["bar_opacity"] == 30)
app.set_theme("light")
check("Tema claro: la barra cambia de color y se reconstruye sin perder botones",
      app.cget("bg") == "#f2f4f7" and app.outer.cget("bg") == "#f2f4f7" and _tb.CFG["bar_theme"] == "light"
      and app._btns["traffic"].cget("bg") == _tb.ACCBTN and len(app._btns) >= 5)
app.set_theme("contrast")
check("Tema alto contraste: la rejilla de ventanas nuevas usa la paleta del tema", _tb.BG == "#000000" and _tb.ACC == "#ffd400" and _tb.ACCFG == "#000000")
app.set_theme("dark")
check("Volver al tema oscuro restaura los colores originales", _tb.BG == "#1b2a41" and app.cget("bg") == "#1b2a41")
app.set_opacity(55)
app._apply_opacity(hover=False)
reposo = round(float(app.attributes("-alpha")), 2)
app._apply_opacity(hover=True)
cerca = round(float(app.attributes("-alpha")), 2)
app.set_opacity(100)
check("Opacidad: 55 % en reposo, 100 % al pasar el ratón, y se guarda", reposo == 0.55 and cerca == 1.0 and _tb.CFG["bar_opacity"] == 100)

# ---------------- panel de carga: tamaño, tema y opacidad
import load_panel as _lp
class _FakeLoader:
    last = (0.5, 2, 6)
    def rows(self):
        return [{"id": i, "host": f"cdn{i}.example.com", "state": "active" if i < 2 else "done", "kind": "tunnel",
                 "bytes": 1000 * i, "start": time.time() - 3, "end": 0} for i in range(6)]
    def cut_item(self, i): pass
def _panel(escala, tema="dark", op=100):
    p = _lp.LoadPanel(app, _FakeLoader(), lambda h: False, lambda: None, lambda w: True,
                      theme=tema, scale=escala, opacity=op)
    app.update_idletasks()
    return p
p1, p2, p3 = _panel(1.0), _panel(0.8), _panel(0.65)
a1, a2, a3 = p1.cv.winfo_reqwidth(), p2.cv.winfo_reqwidth(), p3.cv.winfo_reqwidth()
h1, h3 = p1.cv.winfo_reqheight(), p3.cv.winfo_reqheight()
import tooltip as _tt
app.set_theme("light")
_luz = (_tt.BG_TIP, _tt.FG_TIP, _tt.BORDER)
app.set_theme("dark")
check("Los globos de ayuda (tooltips) siguen el tema: claro cambia sus colores y oscuro los restaura",
      _luz == ("#ffffff", "#1c2430", "#2b6cb0") and (_tt.BG_TIP, _tt.FG_TIP, _tt.BORDER) == ("#0f1a2b", "#e8eef7", "#3fa9f5"))
check("Panel de carga: 100 % / 80 % / 65 % son cada vez más estrechos y bajos",
      a1 > a2 > a3 and h1 > h3 and abs(a2 - 0.8 * a1) < 4 and abs(a3 - 0.65 * a1) < 4)
check("Panel de carga: las zonas de clic se ajustan a la escala (el botón «Cortar todo» sigue donde se dibuja)",
      all(0 <= z[0] < a3 + 2 and z[2] <= a3 + 8 for z in p3.hits) and any(z[4] == "cut_all" for z in p3.hits)
      and any(z[4] == "close" for z in p3.hits))
check("Panel de carga: el tooltip de una fila funciona también reducido",
      p3._tip_at(40, p3.row_boxes[0][0] + 2) is not None)
p1.destroy(); p2.destroy(); p3.destroy()
pl = _panel(1.0, "light", 55)
check("Panel de carga: usa el tema elegido y su opacidad en reposo",
      pl.cget("bg") == "#ffffff" and round(float(pl.attributes("-alpha")), 2) == 0.55)
pl._set_alpha(True)
check("Panel de carga: con el ratón encima es opaco", round(float(pl.attributes("-alpha")), 2) == 1.0)
pl.destroy()
check("Panel de carga: escalas inválidas del config.json vuelven a 100 %",
      _tm.escala_panel_valida(0.5) == 1.0 and _tm.escala_panel_valida("x") == 1.0 and _tm.escala_panel_valida(None) == 1.0
      and _tm.escala_panel_valida(0.8) == 0.8 and _tb.sanitize_cfg({"panel_scale": {"a": 1}})["panel_scale"] == 1.0)
app.set_panel_scale(0.65)
check("La barra guarda el tamaño del panel y cierra el panel abierto", _tb.CFG["panel_scale"] == 0.65 and app.panel is None)
app.set_panel_scale(1.0)

# ---------------- exportación CSV por pestaña (con y sin datos de navegación)
he.add_conn(t0 + 100, "chrome.exe", "93.184.216.34", 443, "example.com")
he.add_alert("new", "Nuevo programa", "x.exe se conectó a 1.2.3.4:443. Ruta: C:\\Users\\yo\\x.exe", "x.exe")
he.add_program("x.exe|c:\\x.exe", "x.exe", "C:\\Users\\yo\\x.exe")
he.add_report({"main": "banco.example", "grade": "B", "score": 80, "n_hosts": 3, "trackers": 2,
               "active_trackers": 1, "protected": 1, "bytes": 1000, "time": t0 + 200})
def _vuelca(par): return " ".join(str(c) for fila in par[1] for c in fila) + " " + " ".join(par[0])
cc, cp = exportar.filas_conexiones(he.conns(t0, t0 + 1000), False), exportar.filas_conexiones(he.conns(t0, t0 + 1000), True)
aa, ap = exportar.filas_alertas(he.alerts(), False), exportar.filas_alertas(he.alerts(), True)
pp, pq = exportar.filas_programas(he.programs(), False), exportar.filas_programas(he.programs(), True)
gg, gp = exportar.filas_paginas(he.reports(), False), exportar.filas_paginas(he.reports(), True)
check("CSV por pestaña: completo incluye destino, IP, detalle, ruta y sitio",
      "example.com" in _vuelca(cc) and "93.184.216.34" in _vuelca(cc) and "1.2.3.4" in _vuelca(aa)
      and "C:\\Users\\yo" in _vuelca(pp) and "banco.example" in _vuelca(gg))
check("CSV por pestaña: el modo privado NO contiene destinos, IP, detalles, rutas ni sitios",
      not any(x in _vuelca(cp) + _vuelca(ap) + _vuelca(pq) + _vuelca(gp)
              for x in ("example.com", "93.184.216.34", "1.2.3.4", "C:\\Users", "banco.example")))
check("CSV por pestaña: cada fila tiene tantas columnas como la cabecera",
      all(len(f) == len(par[0]) for par in (cc, cp, aa, ap, pp, pq, gg, gp) for f in par[1]) and bool(cc[1] and aa[1] and pp[1] and gg[1]))

import re as _re
import history_view
_nombres = [history_view.HistoryWindow._nombre_csv(p) for p in
            ("Línea de tiempo", "Conexiones", "Alertas", "Programas", "Páginas visitadas")]
check("CSV: cada pestaña propone un nombre de archivo distinto, con fecha y sin caracteres raros",
      len(set(_nombres)) == 5 and all(_re.fullmatch(r"trafficbar-[a-z0-9-]+-\d{4}-\d{2}-\d{2}\.csv", n) for n in _nombres))

# ---------------- comprobación manual de versión
import actualizar
import json as _json
import io
def _resp(tag="v9.9.9", url="https://github.com/xev777/TrafficBar/releases/tag/v9.9.9", **extra):
    return _json.dumps({"tag_name": tag, "html_url": url, **extra})
check("Actualizar: detecta una versión mayor y devuelve su página",
      actualizar.analizar(_resp(), "1.0.3") == (True, "9.9.9", "https://github.com/xev777/TrafficBar/releases/tag/v9.9.9"))
check("Actualizar: la misma versión o una menor no avisa",
      actualizar.analizar(_resp("v1.0.3"), "1.0.3")[0] is False and actualizar.analizar(_resp("v1.0.2"), "1.0.3")[0] is False)
check("Actualizar: ignora pre-lanzamientos y borradores",
      actualizar.analizar(_resp(prerelease=True), "1.0.3")[0] is False)
check("Actualizar: rechaza respuestas con una URL ajena o una versión rara (no abre páginas de terceros)",
      actualizar.analizar(_resp(url="https://evil.example/x"), "1.0.3") is None
      and actualizar.analizar(_resp(tag="9.9.9-rc; calc"), "1.0.3") is None
      and actualizar.analizar("no es json", "1.0.3") is None)
class _R(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): self.close()
check("Actualizar: comprobar() funciona con una respuesta simulada y descarta las gigantes",
      actualizar.comprobar("1.0.3", abrir=lambda r, t: _R(_resp().encode()))[0] is True
      and actualizar.comprobar("1.0.3", abrir=lambda r, t: _R(b"x" * (300 * 1024))) is None)
def _falla(r, t): raise OSError("sin red")
check("Actualizar: sin red devuelve None sin lanzar excepciones", actualizar.comprobar("1.0.3", abrir=_falla) is None)

# ---------------- temas en las demás ventanas
check("Temas de ventanas: en el tema oscuro los colores semánticos no cambian (nada se mueve para quien no usa temas)",
      _tm.ventana("dark")["WARN"] == "#ffd166" and _tm.ventana("dark")["UP_C"] == "#ffa94d"
      and _tm.ventana("dark")["BG"] == "#14202f" and _tm.ventana("dark", "B")["BG"] == "#1b2a41")
check("Temas de ventanas: en todos los temas, los colores de texto y de datos se leen sobre el campo (≥ 3)",
      all(_tm.contraste(v[k], v["FIELD"]) >= 3.0 for n in _tm.TEMAS for v in (_tm.ventana(n),)
          for k in ("DOWN_C", "UP_C", "WARN", "HOT", "OKC", "DIM", "FG", "MUTED")))
check("Temas de ventanas: ajustar() deja igual lo que ya se lee y corrige lo que no",
      _tm.ajustar("#ffd166", "#0f1a2b") == "#ffd166" and _tm.contraste(_tm.ajustar("#ffd166", "#ffffff"), "#ffffff") >= 4.5)
_tm_vals = {}
for _a in ('history_win', '_quota', '_blocked', '_help'):
    _w = getattr(app, _a, None)
    if _w is not None and _w.winfo_exists():
        _w.destroy()
for _t in ("light", "contrast"):
    _tb.CFG["bar_theme"] = _t
    app.win_history(); app.win_quota(); app.win_blocked(); app.win_help(); app._open_report_dict(
        {"main": "example.com", "time": 0, "grade": "C", "score": 55, "verdict": "x", "n_hosts": 1, "n_third": 1, "protected": 0,
         "bytes": 10, "seconds": 1.0, "count": {"ads": 1, "analytics": 0, "social": 0}, "hosts": [], "main_host": "example.com"})
    app.update()
    _bg = _tm.paleta(_t)
    _tm_vals[_t] = (app.history_win.cget("bg") == _bg["pbg"], app._quota.cget("bg") == _bg["bg"],
                    app._blocked.cget("bg") == _bg["bg"], app._help.cget("bg") == _bg["bg"])
    for _w in (app.history_win, app._quota, app._blocked, app._help):
        _w.destroy()
    for _w in app.winfo_children():
        if _w.winfo_class() == "Toplevel" and "Informe" in str(_w.title()):
            _w.destroy()
check("Temas de ventanas: Historial, Cuota, Bloqueados y Ayuda estrenan el tema al abrirse", all(all(v) for v in _tm_vals.values()), str(_tm_vals))
_tb.CFG["bar_theme"] = "dark"

app.set_theme("dark"); app.win_quota(); app.update(); _q0 = app._quota
app.set_theme("light"); app.update()
check("Cambiar de tema con una ventana abierta: se reabre con los colores nuevos",
      app._quota is not _q0 and app._quota.winfo_exists() and app._quota.cget("bg") == _tm.paleta("light")["bg"])
app._quota.destroy(); app.set_theme("dark")

# ---------------- 1.3.0: horarios, atajos globales, tema de Windows
import atajos as _at
import horarios as _hr
def _t(h, m, wd):
    return time.struct_time((2026, 11, 23 + wd, h, m, 0, wd, 0, -1))
_noche = {"ruta": exe, "ini": "22:00", "fin": "07:00", "dias": [0]}
_dia = {"ruta": exe, "ini": "09:00", "fin": "17:00", "dias": [0, 1, 2, 3, 4]}
check("Horarios: un tramo normal está activo dentro y no fuera (el fin no cuenta)",
      _hr.activo(_dia, _t(10, 0, 0)) and not _hr.activo(_dia, _t(17, 0, 0)) and not _hr.activo(_dia, _t(10, 0, 5))
      and _hr.activo(_dia, _t(9, 0, 4)))
check("Horarios: un tramo que cruza la medianoche cuenta por el día en que empieza",
      _hr.activo(_noche, _t(23, 0, 0)) and _hr.activo(_noche, _t(3, 0, 1)) and not _hr.activo(_noche, _t(23, 0, 1))
      and not _hr.activo(_noche, _t(3, 0, 0)) and not _hr.activo(_noche, _t(12, 0, 0)))
check("Horarios: rechaza horas raras, tramos vacíos y días inválidos",
      all(_hr.normalizar(x) is None for x in (
          {**_noche, "ini": "24:00"}, {**_noche, "fin": "22:00"}, {**_noche, "dias": []}, {**_noche, "dias": [True, 9]},
          {**_noche, "dias": "lun"}, {**_noche, "ini": 5}, {"ruta": 3}, "x", None))
      and _hr.normalizar({**_noche, "dias": [3, 1, 1]})["dias"] == [1, 3])
_hr.configurar(os.path.join(tmp, "horarios.json"))
programas.configurar(os.path.join(tmp, "bloq2.json"))
calls.clear()
check("Horarios: agregar valida el programa (no deja programar componentes de Windows)",
      not _hr.agregar(sysexe, "22:00", "07:00", [0])[0] and _hr.agregar(exe, "22:00", "07:00", [0, 1])[0]
      and len(_hr.cargar()) == 1)
programas.es_admin = lambda: False
check("Horarios: sin administrador no hace nada", _hr.aplicar(_t(23, 0, 0)) == [] and not programas.listar())
programas.es_admin = lambda: True
_c1 = _hr.aplicar(_t(23, 0, 0))
check("Horarios: al empezar bloquea (con marca de horario) y no repite",
      _c1 == [("Mi Programa (x86).exe", True)] and programas.listar()[0]["horario"] is True and _hr.aplicar(_t(23, 30, 0)) == [])
_c2 = _hr.aplicar(_t(12, 0, 1))
check("Horarios: al terminar desbloquea", _c2 == [("Mi Programa (x86).exe", False)] and not programas.listar())
programas.bloquear(exe, 0)
check("Horarios: un bloqueo manual no se toca ni al empezar ni al terminar",
      _hr.aplicar(_t(23, 0, 0)) == [] and _hr.aplicar(_t(12, 0, 1)) == [] and programas.listar()[0]["horario"] is False)
programas.desbloquear(exe)
_hr.aplicar(_t(23, 0, 0)); _hr.quitar(0)
check("Horarios: quitar un horario en vigor libera el programa", not _hr.cargar() and not programas.listar())
json.dump([{"ruta": exe, "ini": "zz", "fin": "07:00", "dias": [0]}, {"ruta": exe, "ini": "22:00", "fin": "07:00", "dias": [0]}], open(os.path.join(tmp, "horarios.json"), "w"))
check("Horarios: un archivo con entradas dañadas solo conserva las válidas", len(_hr.cargar()) == 1)
json.dump([{"nombre": "x", "ruta": exe, "regla": programas.PREFIJO + "viejo", "desde": 0, "hasta": 0}], open(os.path.join(tmp, "bloq2.json"), "w"))
check("Programas: un archivo de bloqueos de una versión anterior (sin marca de horario) se sigue leyendo",
      programas._cargar()[0]["horario"] is False)

_ev = []
_a = _at.Atajos(_ev.append)
_f = _a.start()
check("Atajos: arrancan y se detienen limpiamente", isinstance(_f, list) and _a.activo())
if "Ctrl+Alt+T" not in _f:
    ctypes.windll.user32.PostThreadMessageW(_a._tid, 0x0312, 1, 0)
    time.sleep(0.3)
    check("Atajos: un WM_HOTKEY llega como la acción «toggle_bar»", _ev == ["toggle_bar"], str(_ev))
_a.stop()
check("Atajos: tras parar el hilo termina", not _a.activo())
check("Config: los ajustes nuevos aceptan solo booleanos",
      _tb.sanitize_cfg({"hotkeys": "x", "bar_theme_auto": 1})["hotkeys"] is False
      and _tb.sanitize_cfg({"hotkeys": True, "bar_theme_auto": True})["bar_theme_auto"] is True)
check("Tema de Windows: devuelve claro, oscuro o None", _tm.tema_de_windows() in ("light", "dark", None))
_orig = _tm.tema_de_windows
_tm.tema_de_windows = lambda: "light"
app.set_theme("dark"); app.set_theme_auto(True); app.update()
check("Tema automático: toma el tema de Windows y se mantiene activado",
      _tb.CFG["bar_theme"] == "light" and _tb.CFG["bar_theme_auto"] is True)
_tm.tema_de_windows = lambda: "dark"
app._seguir_windows_ahora(); app.update()
check("Tema automático: sigue el cambio del sistema", _tb.CFG["bar_theme"] == "dark" and _tb.CFG["bar_theme_auto"] is True)
app.set_theme("quiet")
check("Tema automático: elegir un tema a mano lo apaga", _tb.CFG["bar_theme_auto"] is False and _tb.CFG["bar_theme"] == "quiet")
_tm.tema_de_windows = _orig
app.set_theme("dark")

_menus = []
_pop = tk.Menu.tk_popup
tk.Menu.tk_popup = lambda self, x, y, entry="": _menus.append(self)
class _Ev: x_root = y_root = 0
app._bar_menu(_Ev())
tk.Menu.tk_popup = _pop
_m = _menus[0]
_top = [_m.entrycget(i, "label") for i in range(_m.index("end") + 1) if _m.type(i) in ("command", "cascade")]
def _todos(m):
    yield m
    for i in range(m.index("end") + 1):
        if m.type(i) == "cascade":
            yield from _todos(m.nametowidget(m.entrycget(i, "menu")))
check("Menú de la barra: opciones agrupadas en Aspecto, Posición y General (no una lista larga)",
      len(_top) <= 14 and {"🎨 Aspecto", "📌 Posición", "⚙ General"} <= set(_top), str(_top))
check("Menú de la barra: las marcas de verificación usan un color que se ve (selectcolor = texto)",
      all(str(x.cget("selectcolor")).lower() == _tb.FG.lower() for x in _todos(_m)))
app._bar_menu.__self__  # el menú se reconstruye en cada clic derecho

# ---------------- 1.4.0: salud de la conexión
import salud as _sa
_r1 = _sa.resumen([10.0, 20.0, 10.0], 1)
check("Salud: media, jitter y pérdida se calculan bien",
      round(_r1["media"], 2) == 13.33 and _r1["jitter"] == 10.0 and _r1["perdida"] == 25.0 and _r1["enviados"] == 4)
check("Salud: sin ninguna respuesta no hay media y el estado es «sinrespuesta»",
      _sa.resumen([], 5)["media"] is None and _sa.estado(_sa.resumen([], 5), "router") == "sinrespuesta" and _sa.estado(None, "router") == "sinrespuesta")
check("Salud: los umbrales distinguen bien, regular y mal",
      _sa.estado(_sa.resumen([5.0] * 20, 0), "router") == "bien"
      and _sa.estado(_sa.resumen([40.0] * 20, 0), "router") == "regular"
      and _sa.estado(_sa.resumen([5.0] * 19, 1), "router") == "mal"
      and _sa.estado(_sa.resumen([10.0, 80.0] * 10, 0), "internet") == "mal")
_ruta = """IPv4 Route Table
Active Routes:
Network Destination        Netmask          Gateway       Interface  Metric
          0.0.0.0          0.0.0.0      192.168.1.1    192.168.1.50     50
          0.0.0.0          0.0.0.0      10.0.0.1       10.0.0.7         25
        127.0.0.0        255.0.0.0         On-link         127.0.0.1    331
"""
check("Salud: la puerta de enlace es la de menor métrica y no depende del idioma",
      _sa.parsear_gateway(_ruta) == "10.0.0.1" and _sa.parsear_gateway("sin rutas") is None and _sa.parsear_gateway(None) is None)
check("Salud: parsear los DNS descarta loopback y duplicados y limita a 2",
      _sa.parsear_ips("127.0.0.1\n192.168.1.1\n192.168.1.1\n::1\n8.8.8.8\nbasura\n9.9.9.9\n") == ["192.168.1.1", "8.8.8.8"])
check("Salud: lee la señal Wi-Fi en inglés y en español, y devuelve None sin Wi-Fi",
      _sa.parsear_wifi("    SSID : casa\n    Channel : 6\n    Signal : 82%\n")["senal"] == 82
      and _sa.parsear_wifi("    Canal : 36\n    Señal : 41%\n") == {"senal": 41, "canal": 36, "banda": "5/6 GHz"}
      and _sa.parsear_wifi("There is no wireless interface") is None and _sa.parsear_wifi("") is None)
_q = _sa.construir_consulta("example.com", 0x1234)
check("Salud: la consulta DNS está bien formada y solo se aceptan respuestas a ella",
      _q[:2] == b"\x12\x34" and b"\x07example\x03com\x00" in _q
      and _sa.respuesta_valida(b"\x12\x34\x81\x80" + b"\x00" * 8, 0x1234)
      and not _sa.respuesta_valida(b"\x12\x35\x81\x80" + b"\x00" * 8, 0x1234)
      and not _sa.respuesta_valida(b"\x12\x34\x01\x00" + b"\x00" * 8, 0x1234) and not _sa.respuesta_valida(b"x", 1))
import socket as _so, threading as _th
_srv = _so.socket(_so.AF_INET, _so.SOCK_DGRAM); _srv.bind(("127.0.0.1", 0)); _srv.settimeout(3)
def _eco():
    for _ in range(3):
        try:
            d, ad = _srv.recvfrom(512)
            _srv.sendto(d[:2] + b"\x81\x83" + d[4:], ad)      # «no existe»: también cuenta como respuesta
        except OSError:
            return
_th.Thread(target=_eco, daemon=True).start()
_td = _sa.tiempos_dns("127.0.0.1", puerto=_srv.getsockname()[1], n=3, espera=1.0)
check("Salud: mide el tiempo de un servidor DNS (aquí uno local simulado)", len(_td) == 3 and all(x is not None and x < 500 for x in _td), str(_td))
_srv.close()
_sin = _so.socket(_so.AF_INET, _so.SOCK_DGRAM); _sin.bind(("127.0.0.1", 0))
check("Salud: un DNS que no contesta da None, sin colgarse",
      _sa.tiempos_dns("127.0.0.1", puerto=_sin.getsockname()[1], n=1, espera=0.3) == [None])
_sin.close()
check("Salud: la mediana ignora los fallos", _sa.mediana([10, None, 30, 20]) == 20 and _sa.mediana([None]) is None)
_p0 = {"rows": [{"id": 1, "proc": "a.exe", "down": 1000, "up": 0}]}
_p1 = {"rows": [{"id": 1, "proc": "a.exe", "down": 11000, "up": 0}, {"id": 2, "proc": "b.exe", "down": 0, "up": 40000},
                {"id": 3, "proc": "a.exe", "down": 5000, "up": 0}]}
_cp = _sa.consumo_por_programa(_p0, _p1, 10)
check("Salud: el consumo por programa usa la diferencia entre dos instantáneas",
      _cp[0][0] == "b.exe" and _cp[0][2] == 4000 and _cp[1] == ("a.exe", 1500.0, 0.0) and _sa.consumo_por_programa(None, _p1, 10) == [])
_ping_real = _sa.ping_una("127.0.0.1")
check("Salud: el ping ICMP nativo responde en la propia máquina", _ping_real is not None and _ping_real < 500, str(_ping_real))
_seq = iter([5.0, None, 7.0])
check("Salud: medir_destino cuenta las pérdidas",
      _sa.medir_destino("x", n=3, intervalo=0, ping=lambda ip: next(_seq))["perdida"] == (100 / 3))
def _res(**k):
    base = {"gateway": "192.168.1.1", "router": _sa.resumen([5.0] * 20, 0), "dns": [("8.8.4.4", _sa.resumen([20.0] * 20, 0))],
            "dns_ms": [10, 12, 11], "publico": None, "wifi": None, "consumo": None, "monitor": False, "contactados": []}
    base.update(k)
    return base
_mal = _sa.resumen([5.0] * 15, 5)
check("Salud: veredicto «sin red» si no hay router", _sa.veredicto(_res(gateway=None))["codigo"] == "sin_red")
check("Salud: router malo con Wi-Fi débil culpa al Wi-Fi", _sa.veredicto(_res(router=_mal, wifi={"senal": 30, "canal": 6, "banda": "2,4 GHz"}))["codigo"] == "wifi")
check("Salud: router malo sin Wi-Fi culpa a la red local", _sa.veredicto(_res(router=_mal))["codigo"] == "router")
check("Salud: router bien e Internet mal culpa al proveedor", _sa.veredicto(_res(dns=[("8.8.4.4", _mal)]))["codigo"] == "internet")
check("Salud: DNS lento con la red bien lo señala", _sa.veredicto(_res(dns_ms=[300, 320, 310]))["codigo"] == "dns_lento")
_vb = _sa.veredicto(_res())
check("Salud: todo bien lo dice, y sin monitor avisa de cómo saber qué programa gasta",
      _vb["nivel"] == "bien" and any("monitor de tráfico" in d[0] for d in _vb["detalle"]))
_vc = _sa.veredicto(_res(router=_mal, consumo=[("nube.exe", 100.0, 2 * 1024 * 1024)], monitor=True))
check("Salud: con un programa subiendo mucho y problemas, lo propone como causa y no repite el aviso del monitor",
      "nube.exe" in _vc["consejos"][0][1].get("p", "") and not any("monitor de tráfico" in d[0] for d in _vc["detalle"]))
check("Salud: el router que no contesta a ping se avisa, no se toma por caído",
      any("no responde a ping" in d[0] for d in _sa.veredicto(_res(router=_sa.resumen([], 20)))["detalle"]))
_orig = (_sa.gateway, _sa.dns_servidores, _sa.wifi, _sa.medir_destino, _sa.tiempos_dns)
_sa.gateway = lambda: "192.168.1.1"; _sa.dns_servidores = lambda: ["192.168.1.1", "8.8.4.4"]; _sa.wifi = lambda: None
_med = []
_sa.medir_destino = lambda ip, **k: (_med.append(ip), _sa.resumen([5.0] * 4, 0))[1]
_sa.tiempos_dns = lambda sv, **k: [10, 11, 12]
_dg = _sa.diagnosticar(publico=False)
check("Salud: diagnosticar solo contacta con el router y con el DNS (sin servidor público por defecto) y no repite el router",
      sorted(_med) == ["192.168.1.1", "8.8.4.4"] and not any(ip == _sa.PUBLICO for ip in _med) and _dg["publico"] is None, str(_med))
_med.clear(); _dg2 = _sa.diagnosticar(publico=True)
check("Salud: con la opción activada incluye 1.1.1.1", _sa.PUBLICO in _med and _dg2["publico"] is not None)
_sa.gateway, _sa.dns_servidores, _sa.wifi, _sa.medir_destino, _sa.tiempos_dns = _orig

app.set_theme("light")
app.win_salud(); app.update()
_sv = app._salud
check("Salud: la ventana se abre con el tema de la barra", _sv.winfo_exists() and _sv.cget("bg") == _tm.paleta("light")["bg"])
_sv._mostrar(_dg2); app.update()
check("Salud: la ventana muestra una fila por destino y el veredicto",
      len(_sv.tree.get_children()) >= 3 and _sv.veredicto.cget("text") != "" and "bien" in _sv.veredicto.cget("text").lower())
_orig_d = _sa.diagnosticar
_sa.diagnosticar = lambda progreso=None, engine=None, publico=False, parar=None: _dg
_sv.diagnosticar()
for _ in range(40):
    app.update(); time.sleep(0.05)
    if not _sv.trabajando:
        break
check("Salud: el botón mide en un hilo y vuelve a estar disponible", not _sv.trabajando and str(_sv.boton.cget("state")) == "normal")
_sa.diagnosticar = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("fallo simulado"))
_sv.diagnosticar()
for _ in range(40):
    app.update(); time.sleep(0.05)
    if not _sv.trabajando:
        break
check("Salud: si la medición falla, la ventana lo dice y no se rompe", not _sv.trabajando and "No se pudo" in _sv.veredicto.cget("text"))
_sa.diagnosticar = _orig_d
_sv.publico.set(True); _sv._guardar_opcion()
check("Salud: la opción del servidor público se recuerda", _tb.CFG["salud_publico"] is True and _tb.sanitize_cfg({"salud_publico": "x"})["salud_publico"] is False)
_tb.CFG["salud_publico"] = False
_sv.destroy(); app.set_theme("dark")

app.quit_app(); shutil.rmtree(tmp, ignore_errors=True)
print(f"\nRESULTADO: {ok} bien, {fail} fallos")
sys.stdout.flush()
os._exit(1 if fail else 0)
