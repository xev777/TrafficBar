"""Bloqueos con horario: «este programa sin Internet de 22:00 a 07:00».

Cada horario guarda un programa, una hora de inicio y de fin (puede cruzar la medianoche) y los días de la semana.
Mientras el horario está activo TrafficBar mantiene la regla del Cortafuegos (la misma de «Programas bloqueados»,
marcada como de horario); al terminar la quita. Si ya habías bloqueado el programa a mano, no se toca. Hace falta
TrafficBar abierto como administrador: sin él los horarios no se aplican.
"""
import json
import os
import re
import time
import tkinter as tk
from tkinter import filedialog, ttk

import programas
import temas
from i18n import tr
from safety import clean_text

DIAS = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")      # 0 = lunes, igual que time.localtime().tm_wday
MAX_HORARIOS = 50
_estado = {"ruta": None}
_HORA = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def configurar(ruta_estado):
    _estado["ruta"] = ruta_estado


def a_minutos(texto):
    m = _HORA.match(texto) if isinstance(texto, str) else None
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def normalizar(d):
    """Devuelve el horario limpio o None si no es válido (un archivo editado a mano no debe colar datos raros)."""
    if not isinstance(d, dict) or not isinstance(d.get("ruta"), str):
        return None
    ini, fin = a_minutos(d.get("ini")), a_minutos(d.get("fin"))
    dias = d.get("dias")
    if ini is None or fin is None or ini == fin or not isinstance(dias, list):
        return None
    dias = sorted({x for x in dias if isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 6})
    if not dias:
        return None
    return {"ruta": d["ruta"], "nombre": clean_text(os.path.basename(d["ruta"]), 60), "ini": d["ini"],
            "fin": d["fin"], "dias": dias}


def activo(h, t=None):
    """¿Está el horario `h` en vigor en el instante `t` (struct_time)? Si cruza la medianoche, los días cuentan
    por el día en que empieza el tramo."""
    t = t or time.localtime()
    ahora = t.tm_hour * 60 + t.tm_min
    ini, fin = a_minutos(h["ini"]), a_minutos(h["fin"])
    if ini < fin:
        return t.tm_wday in h["dias"] and ini <= ahora < fin
    return (ahora >= ini and t.tm_wday in h["dias"]) or (ahora < fin and (t.tm_wday - 1) % 7 in h["dias"])


def cargar():
    try:
        with open(_estado["ruta"], encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError, TypeError):
        return []
    return [h for h in (normalizar(d) for d in (datos if isinstance(datos, list) else [])) if h][:MAX_HORARIOS]


def guardar(lista):
    if not _estado["ruta"]:
        return
    tmp = _estado["ruta"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(lista[:MAX_HORARIOS], f, ensure_ascii=False, indent=1)
    os.replace(tmp, _estado["ruta"])


def agregar(ruta, ini, fin, dias):
    """(ok, motivo). Valida el programa con las mismas reglas que el bloqueo manual."""
    ok, motivo = programas.validar(ruta)
    if not ok:
        return False, motivo
    h = normalizar({"ruta": ruta, "ini": ini, "fin": fin, "dias": dias})
    if not h:
        return False, "Revisa las horas (HH:MM, distintas entre sí) y marca al menos un día."
    lista = cargar()
    if len(lista) >= MAX_HORARIOS:
        return False, "Hay demasiados horarios."
    guardar(lista + [h])
    return True, ""


def quitar(indice):
    lista = cargar()
    if 0 <= indice < len(lista):
        h = lista.pop(indice)
        guardar(lista)
        if not any(x["ruta"] == h["ruta"] and activo(x) for x in lista):
            for b in programas.listar():                     # si su bloqueo de horario seguía puesto, se levanta ya
                if b["ruta"] == h["ruta"] and b.get("horario"):
                    programas.desbloquear(b["regla"])


def aplicar(t=None):
    """Pone o quita los bloqueos según la hora. Devuelve [(nombre, True/False)] de lo que cambió (True = bloqueado)."""
    if not programas.es_admin():
        return []
    lista, cambios = cargar(), []
    en_vigor = {h["ruta"] for h in lista if activo(h, t)}
    actuales = {b["ruta"]: b for b in programas.listar()}
    for h in lista:
        if h["ruta"] in en_vigor and h["ruta"] not in actuales:
            if programas.bloquear(h["ruta"], 0, horario=True)[0]:
                cambios.append((h["nombre"], True))
    for ruta, b in actuales.items():
        if b.get("horario") and ruta not in en_vigor and programas.desbloquear(b["regla"])[0]:
            cambios.append((b["nombre"], False))
    return cambios


class VentanaHorarios(tk.Toplevel):
    def __init__(self, app):
        p = temas.ventana(getattr(app, "theme_name", None), "B")
        super().__init__(app, bg=p["BG"])
        self.app = app
        self.title("TrafficBar – Bloqueos con horario")
        self.attributes("-topmost", True)
        if hasattr(app, "place_near"):
            app.place_near(self, 780, 470)
        BG, PANEL, FG, MUTED, BTN = p["BG"], p["PANEL"], p["FG"], p["MUTED"], p["BTN"]
        tk.Label(self, text=tr("Programas que se quedan sin Internet a ciertas horas (reglas del Cortafuegos)"),
                 bg=BG, fg=FG, anchor="w").pack(fill="x", padx=12, pady=(10, 2))
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("Hr.Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG,
                     rowheight=int(26 * getattr(app, "ui_scale", 1.0)), borderwidth=0)
        st.configure("Hr.Treeview.Heading", background=PANEL, foreground=MUTED, relief="flat")
        self.tree = ttk.Treeview(self, columns=("n", "h", "d", "e"), show="headings", style="Hr.Treeview", height=7)
        for c, txt, w in (("n", "Programa", 170), ("h", "Horario", 120), ("d", "Días", 260), ("e", "Ahora", 110)):
            self.tree.heading(c, text=tr(txt))
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=12, pady=6)
        tk.Button(self, text=tr("🗑 Quitar el horario seleccionado"), command=self.quitar, bg=BTN, fg=FG,
                  relief="flat", padx=12, cursor="hand2").pack(anchor="w", padx=12)

        nuevo = tk.LabelFrame(self, text=tr(" Añadir un horario "), bg=BG, fg=MUTED, padx=8, pady=6)
        nuevo.pack(fill="x", padx=12, pady=8)
        fila = tk.Frame(nuevo, bg=BG)
        fila.pack(fill="x")
        self.ruta = tk.StringVar()
        tk.Entry(fila, textvariable=self.ruta, bg=PANEL, fg=FG, insertbackground=FG, relief="flat",
                 width=46).pack(side="left", padx=(0, 6), ipady=3)
        tk.Button(fila, text=tr("Elegir programa…"), command=self.elegir, bg=BTN, fg=FG, relief="flat",
                  padx=10, cursor="hand2").pack(side="left")
        fila2 = tk.Frame(nuevo, bg=BG)
        fila2.pack(fill="x", pady=(6, 0))
        self.ini, self.fin = tk.StringVar(value="22:00"), tk.StringVar(value="07:00")
        for etiqueta, var in (("De", self.ini), ("a", self.fin)):
            tk.Label(fila2, text=tr(etiqueta), bg=BG, fg=FG).pack(side="left", padx=(0, 4))
            tk.Entry(fila2, textvariable=var, width=6, bg=PANEL, fg=FG, insertbackground=FG,
                     relief="flat", justify="center").pack(side="left", padx=(0, 10), ipady=3)
        self.dias = [tk.BooleanVar(value=True) for _ in DIAS]
        for i, d in enumerate(DIAS):
            tk.Checkbutton(fila2, text=tr(d), variable=self.dias[i], bg=BG, fg=FG, selectcolor=PANEL,
                           activebackground=BG, activeforeground=FG).pack(side="left")
        tk.Button(nuevo, text=tr("➕ Añadir horario"), command=self.agregar, bg=p["ACCBTN"], fg=p["ACCFG"],
                  relief="flat", padx=12, cursor="hand2").pack(anchor="w", pady=(8, 0))
        self.msg = tk.Label(self, text="", bg=BG, fg=p["UP_C"], anchor="w", wraplength=740, justify="left")
        self.msg.pack(fill="x", padx=12, pady=(0, 4))
        tk.Label(self, text=tr("Hace falta TrafficBar como administrador. Si el horario cruza la medianoche "
                               "(22:00 a 07:00), los días cuentan por el día en que empieza."),
                 bg=BG, fg=MUTED, anchor="w", wraplength=740, justify="left").pack(fill="x", padx=12, pady=(0, 10))
        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, h in enumerate(cargar()):
            dias = " ".join(tr(DIAS[d]) for d in h["dias"])
            self.tree.insert("", "end", iid=str(i), values=(h["nombre"], f"{h['ini']} – {h['fin']}", dias,
                                                            tr("🚫 sin Internet") if activo(h) else tr("permitido")))
        if not self.tree.get_children():
            self.msg.config(text=tr("Todavía no hay horarios."))
        if not programas.es_admin():
            self.msg.config(text=tr("TrafficBar no está como administrador: los horarios no se aplicarán hasta que lo esté."))

    def elegir(self):
        r = filedialog.askopenfilename(parent=self, title=tr("Elige el programa"),
                                       filetypes=[(tr("Programas"), "*.exe")])
        if r:
            self.ruta.set(os.path.normpath(r))

    def agregar(self):
        ok, why = agregar(self.ruta.get().strip(), self.ini.get().strip(), self.fin.get().strip(),
                          [i for i, v in enumerate(self.dias) if v.get()])
        self.refresh()
        if not ok:
            self.msg.config(text=tr(why))
        else:
            self.ruta.set("")
            self.app.after(200, getattr(self.app, "aplicar_horarios", lambda: None))

    def quitar(self):
        sel = self.tree.selection()
        if sel:
            quitar(int(sel[0]))
            self.refresh()
