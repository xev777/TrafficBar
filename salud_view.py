"""Ventana «Salud de la conexión»: un botón mide y la ventana explica el resultado. No cambia nada del equipo."""
import threading
import tkinter as tk
from tkinter import ttk

import salud
import temas
from i18n import tr

ETIQUETA = {"bien": "✓ bien", "regular": "● regular", "mal": "✗ mal", "sinrespuesta": "– no responde a ping"}


class VentanaSalud(tk.Toplevel):
    def __init__(self, app, cfg, save_cfg):
        self.p = p = temas.ventana(getattr(app, "theme_name", None), "B")
        super().__init__(app, bg=p["BG"])
        self.app, self.cfg, self.save_cfg = app, cfg, save_cfg
        self.title("TrafficBar – Salud de la conexión")
        self.attributes("-topmost", True)
        if hasattr(app, "place_near"):
            app.place_near(self, 760, 600)
        self.after(500, lambda: self.attributes("-topmost", False))
        self.trabajando = False
        self.parar = threading.Event()
        BG, PANEL, FG, MUTED, BTN = p["BG"], p["PANEL"], p["FG"], p["MUTED"], p["BTN"]
        tk.Label(self, text=tr("Mide tu conexión y te explica dónde está el problema. Solo lee: no cambia nada de tu equipo."),
                 bg=BG, fg=FG, anchor="w", wraplength=720, justify="left").pack(fill="x", padx=12, pady=(10, 4))
        fila = tk.Frame(self, bg=BG)
        fila.pack(fill="x", padx=12, pady=4)
        self.boton = tk.Button(fila, text=tr("📶 Diagnosticar"), command=self.diagnosticar, bg=p["ACCBTN"], fg=p["ACCFG"],
                               relief="flat", padx=16, pady=5, cursor="hand2", font=("Segoe UI", 10, "bold"))
        self.boton.pack(side="left")
        self.publico = tk.BooleanVar(value=bool(cfg.get("salud_publico")))
        tk.Checkbutton(fila, text=tr("Incluir un servidor público (1.1.1.1 de Cloudflare)"), variable=self.publico,
                       command=self._guardar_opcion, bg=BG, fg=FG, selectcolor=PANEL, activebackground=BG,
                       activeforeground=FG).pack(side="left", padx=14)
        self.estado = tk.Label(self, text="", bg=BG, fg=MUTED, anchor="w")
        self.estado.pack(fill="x", padx=12)
        self.contacto = tk.Label(self, text=tr("Al diagnosticar solo se contacta con tu router, con el DNS que ya usa tu equipo "
                                               "y, si lo activas, con 1.1.1.1. Nada se guarda ni se envía a nadie."),
                                 bg=BG, fg=MUTED, anchor="w", wraplength=720, justify="left")
        self.contacto.pack(fill="x", padx=12, pady=(0, 6))

        self.veredicto = tk.Label(self, text="", bg=BG, fg=FG, anchor="w", wraplength=720, justify="left",
                                  font=("Segoe UI", 14, "bold"))
        self.veredicto.pack(fill="x", padx=12, pady=(6, 2))
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("Sa.Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG,
                     rowheight=int(26 * getattr(app, "ui_scale", 1.0)), borderwidth=0)
        st.configure("Sa.Treeview.Heading", background=PANEL, foreground=MUTED, relief="flat")
        self.tree = ttk.Treeview(self, columns=("d", "m", "j", "p", "e"), show="headings", style="Sa.Treeview", height=4)
        for c, txt, w, a in (("d", "Destino", 230, "w"), ("m", "Respuesta media", 120, "e"), ("j", "Variación", 90, "e"),
                             ("p", "Pérdida", 80, "e"), ("e", "Estado", 170, "w")):
            self.tree.heading(c, text=tr(txt))
            self.tree.column(c, width=w, anchor=a)
        self.tree.pack(fill="x", padx=12, pady=6)
        self.texto = tk.Text(self, bg=PANEL, fg=FG, relief="flat", height=11, wrap="word", font=("Segoe UI", 10),
                             padx=10, pady=8)
        self.texto.tag_configure("h", font=("Segoe UI", 10, "bold"), foreground=p["ACC"], spacing1=6)
        self.texto.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self.texto.insert("end", tr("Pulsa «Diagnosticar»: tarda unos 10 segundos. Para que sea más útil, hazlo cuando notes el problema "
                                    "(la lentitud o los cortes)."))
        self.texto.config(state="disabled")
        self.protocol("WM_DELETE_WINDOW", self._cerrar)

    def _guardar_opcion(self):
        self.cfg["salud_publico"] = bool(self.publico.get())
        self.save_cfg(self.cfg)

    def _cerrar(self):
        self.parar.set()
        self.destroy()

    def diagnosticar(self):
        if self.trabajando:
            return
        self.trabajando = True
        self.parar.clear()
        self.boton.config(state="disabled")
        self.veredicto.config(text="")
        self.tree.delete(*self.tree.get_children())
        engine = self.app._get_engine() if hasattr(self.app, "_get_engine") else None
        publico = bool(self.publico.get())       # se lee aquí: las variables de Tk no se tocan desde otra hebra

        def ir():
            try:
                r = salud.diagnosticar(lambda t: self._poner("estado", t), engine, publico, self.parar)
            except Exception as e:                      # un fallo de medición no debe romper la ventana
                r = {"error": str(e)}
            self._en_interfaz(lambda: self._mostrar(r))
        threading.Thread(target=ir, daemon=True).start()

    def _en_interfaz(self, accion):
        """Las hebras no tocan Tk: la acción se encola y la ejecuta el hilo de la interfaz (si la ventana sigue abierta)."""
        def ir():
            try:
                if self.winfo_exists():
                    accion()
            except tk.TclError:
                pass
        self.app._acts.put(ir)

    def _poner(self, que, texto):
        self._en_interfaz(lambda: self.estado.config(text=tr(texto)))

    @staticmethod
    def _f(plantilla_datos):
        plantilla, datos = plantilla_datos
        try:
            return tr(plantilla).format(**datos)
        except (KeyError, IndexError, ValueError):
            return tr(plantilla)

    def _fila(self, nombre, m, tipo):
        if m is None or not m["recibidos"]:
            self.tree.insert("", "end", values=(nombre, "–", "–", "–", tr(ETIQUETA["sinrespuesta"])))
            return
        self.tree.insert("", "end", values=(nombre, f"{m['media']:.0f} ms", f"{m['jitter']:.0f} ms",
                                            f"{m['perdida']:.0f} %", tr(ETIQUETA[salud.estado(m, tipo)])))

    def _mostrar(self, r):
        self.trabajando = False
        self.boton.config(state="normal")
        self.estado.config(text="")
        if "error" in r:
            self.veredicto.config(text=tr("No se pudo medir la conexión."), fg=self.p["ALERT"])
            return
        v = salud.veredicto(r)
        color = {"bien": self.p["OKC"], "regular": self.p["WARN"], "mal": self.p["ALERT"]}[v["nivel"]]
        self.veredicto.config(text=self._f(v["titulo"]), fg=color)
        if r["gateway"]:
            self._fila(f"{tr('Tu router')} ({r['gateway']})", r["router"], "router")
            for ip, m in r["dns"]:
                if ip != r["gateway"]:
                    self._fila(f"{tr('Tu DNS')} ({ip})", m, "internet")
            if r["publico"] is not None or self.publico.get():
                self._fila(f"{tr('Servidor público')} ({salud.PUBLICO})", r["publico"], "internet")
            ms = salud.mediana(r["dns_ms"] or [])
            if ms is not None:
                self.tree.insert("", "end", values=(tr("Consulta DNS (example.com)"), f"{ms:.0f} ms", "", "",
                                                    tr("✓ bien") if ms <= salud.DNS_LENTO_MS else tr("✗ lenta")))
            self.contacto.config(text=tr("Se contactó con:") + " " + ", ".join(f"{tr(n)} {ip}" for n, ip in r["contactados"]) + ".")
        t = self.texto
        t.config(state="normal")
        t.delete("1.0", "end")
        for linea in v["detalle"]:
            t.insert("end", "• " + self._f(linea) + "\n")
        if v["consejos"]:
            t.insert("end", "\n" + tr("Qué puedes hacer") + "\n", "h")
            for c in v["consejos"]:
                t.insert("end", "• " + self._f(c) + "\n")
        if r.get("consumo"):
            t.insert("end", "\n" + tr("Programas que más usaron la red durante la medición") + "\n", "h")
            for prog, d, u in r["consumo"][:3]:
                t.insert("end", f"• {prog}: ↓ {salud._vel(d)}  ↑ {salud._vel(u)}\n")
        t.config(state="disabled")
