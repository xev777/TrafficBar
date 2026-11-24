"""Atajos de teclado globales (opcionales): funcionan aunque TrafficBar no tenga el foco.

Solo hay dos, fijos, para no chocar con otros programas: Ctrl+Alt+T muestra u oculta la barra y Ctrl+Alt+P
enciende o apaga la protección (el proxy). Si Windows rechaza uno porque otro programa ya lo usa, se avisa y el
resto sigue funcionando. Un hilo propio espera los mensajes WM_HOTKEY y los reenvía a la interfaz con `enviar`.
"""
import ctypes
import threading
from ctypes import wintypes

MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x1, 0x2, 0x4000
WM_HOTKEY, WM_QUIT = 0x0312, 0x0012
ATAJOS = {            # acción: (texto, código de tecla virtual)
    "toggle_bar": ("Ctrl+Alt+T", 0x54),
    "toggle_proxy": ("Ctrl+Alt+P", 0x50),
}


class Atajos:
    def __init__(self, enviar):
        self.enviar = enviar               # recibe el nombre de la acción (se ejecuta en el hilo de la interfaz)
        self.fallos = []                   # textos de los atajos que Windows rechazó
        self._hilo = None
        self._tid = None
        self._listo = threading.Event()

    def activo(self):
        return self._hilo is not None and self._hilo.is_alive()

    def start(self):
        if self.activo():
            return self.fallos
        self.fallos = []
        self._listo.clear()
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()
        self._listo.wait(3)
        return self.fallos

    def stop(self):
        if self.activo() and self._tid:
            ctypes.windll.user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
            self._hilo.join(2)
        self._hilo = None

    def _bucle(self):
        user32 = ctypes.windll.user32
        self._tid = ctypes.windll.kernel32.GetCurrentThreadId()
        ids = {}
        for i, (accion, (texto, vk)) in enumerate(ATAJOS.items(), start=1):
            if user32.RegisterHotKey(None, i, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, vk):
                ids[i] = accion
            else:
                self.fallos.append(texto)
        self._listo.set()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY and msg.wParam in ids:
                self.enviar(ids[msg.wParam])
        for i in ids:
            user32.UnregisterHotKey(None, i)
