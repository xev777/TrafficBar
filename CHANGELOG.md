# Changelog / Registro de cambios

## 1.4.0 — 2026-12-11

**New / Novedades**
- **Connection health** (right-click → "Connection health…"): a button measures latency, jitter and packet loss to your router and to the DNS
  your PC already uses, times a DNS lookup and, on Wi-Fi, reads the signal, then explains in plain language where the problem is (Wi-Fi, local
  network, provider, or just the site). If the traffic monitor is on, it names the programs using the most network. Read-only: it changes
  nothing, stores nothing and sends nothing; only your router and your DNS are contacted (a public server, 1.1.1.1, is optional and off by
  default). / **Salud de la conexión** (clic derecho → «Salud de la conexión…»): un botón mide respuesta, variación y pérdida hasta tu router
  y hasta el DNS que ya usa tu PC, cronometra una consulta DNS y, en Wi-Fi, lee la señal; y explica en lenguaje sencillo dónde está el problema
  (Wi-Fi, red local, proveedor o el propio sitio). Con el monitor de tráfico activo, nombra los programas que más red usan. Solo lee: no cambia
  nada, no guarda nada y no envía nada; solo se contacta con tu router y tu DNS (un servidor público, 1.1.1.1, es opcional y viene desactivado).
- Fix: the "Scheduled blocks" list now follows the chosen theme. / Corrección: la lista de «Bloqueos con horario» sigue el tema elegido.

## 1.3.0 — 2026-11-24

**New / Novedades**
- **Follow the Windows theme**: the bar switches to Dark or Light by itself when the system's app mode changes. / **Seguir el tema de Windows**:
  la barra pasa sola a Oscuro o Claro cuando cambia el modo de aplicaciones del sistema.
- **Global shortcuts** (optional, off by default): Ctrl+Alt+T shows/hides the bar and Ctrl+Alt+P turns the protection on/off. If another
  program already uses a shortcut, you are told and the other one keeps working. / **Atajos globales** (opcionales, desactivados): Ctrl+Alt+T
  muestra/oculta la barra y Ctrl+Alt+P enciende/apaga la protección. Si otro programa ya usa un atajo, se te avisa y el otro sigue funcionando.
- **Scheduled blocks**: cut a program off from the Internet at set times and days (it may cross midnight, e.g. 22:00–07:00). It uses the same
  Firewall rules as "Blocked programs", lifts itself when the schedule ends and never touches a program you blocked by hand. Needs
  administrator rights. / **Bloqueos con horario**: deja un programa sin Internet en ciertas horas y días (puede cruzar la medianoche, p. ej.
  22:00–07:00). Usa las mismas reglas del Cortafuegos que «Programas bloqueados», se levanta solo al terminar y no toca un programa que
  bloqueaste a mano. Requiere administrador.
- The built-in help now covers themes, shortcuts, scheduled blocks and CSV export. / La ayuda integrada explica ahora los temas, los atajos,
  los bloqueos con horario y la exportación a CSV.

## 1.2.1 — 2026-11-02

**New / Novedades**
- **Themes in every window**: History, Privacy report, Traffic monitor, Telemetry, Monthly quota, Blocked programs, Microsoft Store
  apps and Help now follow the bar theme (applied when the window opens). Data colors adapt to stay readable on light backgrounds;
  the Dark theme looks exactly as before. / **Temas en todas las ventanas**: Historial, Informe de privacidad, Monitor de tráfico,
  Telemetría, Cuota mensual, Programas bloqueados, Apps de la Tienda y Ayuda siguen el tema de la barra (se aplica al abrir la
  ventana). Los colores de los datos se adaptan para leerse sobre fondos claros; el tema Oscuro queda igual que antes.

## 1.2.0 — 2026-11-01

**New / Novedades**
- **Bar color themes** (right-click menu): Dark (default), Quiet (gray), Light and High contrast; text contrast is checked (WCAG AA).
  / **Temas de color de la barra** (menú del clic derecho): Oscuro (por defecto), Discreto (gris), Claro y Alto contraste; el
  contraste del texto está comprobado (WCAG AA).
- **Bar opacity** (100 / 85 / 70 / 55 / 40 %): a more discreet bar that becomes opaque when the mouse is over it. Never below 30 %. /
  **Opacidad de la barra** (100 / 85 / 70 / 55 / 40 %): una barra más discreta que se vuelve opaca al pasar el ratón. Nunca menos del 30 %.
- **Page-load panel**: adjustable size (100 / 80 / 65 %), and it follows the bar theme and opacity. / **Panel de carga de sitios**:
  tamaño ajustable (100 / 80 / 65 %) y sigue el tema y la opacidad de la barra.
- **Tooltips follow the theme**; the page-load panel has tighter rows. / **Los globos de ayuda siguen el tema**; el panel de carga tiene las filas más juntas.
- Dependency updates (PyInstaller 6.22.3, hooks 2026.9, setuptools 84.2.1, packaging 26.3). / Dependencias actualizadas.

## 1.1.0 — 2026-10-26

**New / Novedades**
- **Export to CSV in every History tab** (Traffic, Connections, Alerts, Programs, Pages). The tabs that contain sites or paths ask
  whether to omit them; cells are formula-injection safe. / **Exportar a CSV en cada pestaña del Historial** (Tráfico, Conexiones,
  Alertas, Programas, Páginas). Las que contienen sitios o rutas preguntan si omitirlos; a prueba de inyección de fórmulas.
- **Click the "new program" notification to block it**: the balloon invites you to click it, which opens the usual confirmation
  (1 h / 4 h / until unblocked); nothing is blocked without confirming. / **Haz clic en el aviso de «programa nuevo» para
  bloquearlo**: el globo te invita a hacer clic y se abre la confirmación de siempre (1 h / 4 h / hasta desbloquear); nunca
  se bloquea nada sin confirmar.
- **Check for updates** (manual, in the right-click menu): one HTTPS request to GitHub, nothing is sent, nothing is downloaded,
  never automatic. / **Buscar actualizaciones** (manual, en el menú del clic derecho): una petición HTTPS a GitHub, no envía
  nada, no descarga nada, nunca es automático.
- **SBOM** (CycloneDX) attached to each build. / **SBOM** (CycloneDX) en cada compilación.

## 1.0.3 — 2026-10-19

**Fixes / Correcciones**
- **The Windows proxy is now restored when Windows shuts down or you sign out** with the ⏻ button on. Before, only a normal exit
  or the next launch cleaned it up; if the process was killed during shutdown, Internet could stay broken until TrafficBar was
  opened again. / **El proxy de Windows ahora se restaura al apagar Windows o cerrar sesión** con el botón ⏻ encendido. Antes
  solo se limpiaba al salir con normalidad o al abrir de nuevo; si el proceso moría durante el apagado, Internet podía quedar
  sin funcionar hasta volver a abrir TrafficBar.

**Under the hood / Por dentro**
- The 163 automated tests now run in GitHub Actions before every build, and a failing test stops the build. / Las 163 pruebas
  automáticas ahora se ejecutan en GitHub Actions antes de cada compilación, y una prueba fallida detiene la compilación.
- GitHub Actions are pinned to exact commits and kept up to date by Dependabot (also for Python dependencies). / Las acciones de
  GitHub quedan fijadas a commits exactos y Dependabot las mantiene al día (y también las dependencias de Python).

## 1.0.2 — 2026-10-02

- Credits reworded to say who did what: "Design and direction: Fernando Erazo. Development with assistance from Claude
  (Anthropic)" (README and About window). / Créditos reformulados para reflejar quién hizo qué: «Diseño y dirección:
  Fernando Erazo. Desarrollo con asistencia de Claude (Anthropic)» (README y ventana «Acerca de»).

## 1.0.1 — 2026-10-02

**Fixes / Correcciones**
- **Windows 10 or 11 (64-bit) is now required, and the installer says so.** On Windows 7/8/8.1 the program failed with
  cryptic errors ("api-ms-win-core-path-l1-1-0.dll is missing", "Failed to load Python DLL"): the Python runtime it is built
  on does not run there. The installer now stops at the start with a clear message instead. / **Ahora se requiere Windows 10 u
  11 (64 bits), y el instalador lo dice.** En Windows 7/8/8.1 el programa fallaba con errores crípticos («falta
  api-ms-win-core-path-l1-1-0.dll», «Failed to load Python DLL»): el runtime de Python no funciona ahí. Ahora el instalador se
  detiene al inicio con un mensaje claro.
- **The installer now offers to install Npcap** (needed only by the traffic monitor) when it is missing: it asks first, downloads
  the official installer from npcap.com, runs it only if its SHA-256 matches, and Npcap's own setup (with its license) opens.
  Saying no changes nothing else. / **El instalador ahora ofrece instalar Npcap** (solo lo necesita el monitor de tráfico) si
  falta: pregunta antes, descarga el instalador oficial de npcap.com, lo ejecuta solo si su SHA-256 coincide, y se abre el
  asistente del propio Npcap (con su licencia). Decir que no no cambia nada más.
- The installer and the portable zip now include `LICENSE` (GPL-3.0) and `LICENCIAS-TERCEROS.md`. / El instalador y el zip portable
  ahora incluyen `LICENSE` (GPL-3.0) y `LICENCIAS-TERCEROS.md`.

**Under the hood / Por dentro**
- UPX compression explicitly disabled (`--noupx`), fewer antivirus false positives. / Compresión UPX desactivada explícitamente.
- The GitHub Actions build now publishes a build-provenance attestation (`gh attestation verify <file> --repo xev777/TrafficBar`),
  and builds with Python 3.12, the same as local builds. / La compilación de GitHub Actions publica una attestation de procedencia
  y usa Python 3.12, igual que las compilaciones locales.

**Code signing / Firma de código**
- The SignPath Foundation application was **declined** (30 Sep 2026: not enough public visibility yet). Releases remain
  **unsigned**; verify them with the SHA-256 in the release notes. All mentions of SignPath were removed from the README, the
  signing policy and old release notes. / La solicitud a SignPath Foundation fue **rechazada** (30 sep 2026: aún sin suficiente
  visibilidad pública). Las versiones siguen **sin firmar**; verifícalas con el SHA-256 de las notas. Se quitaron las menciones
  a SignPath del README, la política de firma y las notas anteriores.

## 1.0.0 — 2026-09-24

**Renamed: NavTool is now TrafficBar / Cambio de nombre: NavTool ahora se llama TrafficBar**
- Same app, same GPL-3.0 license, same author, same features — only the name changes. The old name
  coincided with an unrelated company (automotive video interfaces), so the project moves to a name
  of its own. / Es la misma app, misma licencia GPL-3.0, mismo autor, mismas funciones — solo cambia
  el nombre. El nombre anterior coincidía con el de una empresa sin relación (interfaces de video para
  autos), así que el proyecto pasa a tener un nombre propio.
- New name everywhere: executable (`TrafficBar.exe`), installer, tray icon, window titles, Windows
  Firewall rules, autostart entry. / Nuevo nombre en todas partes: ejecutable (`TrafficBar.exe`),
  instalador, icono de la bandeja, títulos de ventana, reglas del Cortafuegos, entrada de inicio
  automático.
- **If you had NavTool installed**: uninstall it first (Settings → Apps → NavTool), then install
  TrafficBar — they are registered as separate programs. Your settings and history move automatically
  the first time TrafficBar runs (from `%LOCALAPPDATA%\NavTool` to `%LOCALAPPDATA%\TrafficBar`).
  / **Si tenías NavTool instalado**: desinstálalo primero (Configuración → Aplicaciones → NavTool) y
  luego instala TrafficBar — quedan registrados como programas separados. Tu configuración e historial
  se mudan solos la primera vez que abras TrafficBar (de `%LOCALAPPDATA%\NavTool` a
  `%LOCALAPPDATA%\TrafficBar`).
- The GitHub repository moves from `xev777/NavTool` to `xev777/TrafficBar` (GitHub redirects the old
  URL automatically). / El repositorio de GitHub pasa de `xev777/NavTool` a `xev777/TrafficBar`
  (GitHub redirige la URL anterior automáticamente).

**New / Novedades**
- **New icon and splash screen**: the old icon and the 3-second startup animation showed the NavTool
  name/mark; both are now TrafficBar's own (a bar-chart mark instead of a letter). / **Icono y
  pantalla de bienvenida nuevos**: el icono y la animación de 3 segundos al abrir mostraban el nombre
  de NavTool; ahora son propios de TrafficBar (una marca de barras en vez de una letra).
- **Traffic button LED**: a small green dot next to «📡 Tráfico» lights up only while the per-program
  background capture is actually running (Npcap, administrator) — the button itself no longer needs to
  change color to show this. / **Punto en el botón de Tráfico**: un pequeño punto verde junto a
  «📡 Tráfico» se enciende solo mientras la captura por programa en segundo plano está realmente activa
  (Npcap, administrador) — el botón ya no necesita cambiar de color para mostrarlo.

## 1.1.5 — 2026-09-23

**New / Novedades**
- **Telemetry detector**: NavTool now flags when a program on your PC contacts a known
  telemetry/diagnostics server (crash reports, usage statistics sent to its maker). It only detects
  and logs it in a new **📊 Telemetría detectada** window (tray menu) with its own history — it never
  blocks the connection or the program. Needs per-program monitoring (Npcap) already used by the
  traffic monitor. This does not change what NavTool itself sends: still nothing, ever.
  / **Detector de telemetría**: NavTool avisa cuando un programa de tu PC contacta con un servidor de
  telemetría/diagnóstico conocido (informes de fallos, estadísticas de uso que envía a su fabricante).
  Solo lo detecta y lo registra en una nueva ventana **📊 Telemetría detectada** (menú de la bandeja)
  con su propio historial — nunca bloquea la conexión ni el programa. Necesita el monitoreo por
  programa (Npcap) que ya usa el monitor de tráfico. Esto no cambia lo que NavTool mismo envía: sigue
  sin enviar nada, nunca.

## 1.1.4 — 2026-09-23

**Fixes / Correcciones**
- **The bar could open off-screen and get stuck there** if its last position was on a monitor that is no longer
  connected (e.g. after undocking a laptop or unplugging an external display) — it looked as if NavTool had
  frozen or wasn't opening. The tray menu now has **"Reset bar position"**, which brings it back to the main
  monitor, and showing the bar (from the tray icon or from another launch) now re-checks that its position is
  still on a connected monitor. / **La barra podía abrirse fuera de la pantalla y quedarse así** si su última
  posición estaba en un monitor ya desconectado (por ejemplo, al quitar una pantalla externa) — parecía que
  NavTool se había colgado o no abría. El menú de la bandeja ahora tiene **"Restaurar posición de la barra"**,
  que la trae de vuelta al monitor principal, y mostrar la barra (desde la bandeja o al abrir NavTool de nuevo)
  ahora comprueba que su posición sigue estando en un monitor conectado.

## 1.1.3 — 2026-09-21

**Preparing code signing / Preparando la firma de código**
- Builds now run on GitHub Actions (`.github/workflows/build.yml`), a requirement of the SignPath Foundation free signing program.
  / Las compilaciones se hacen en GitHub Actions (requisito de la firma gratuita de SignPath Foundation).
- The executable and installer carry version metadata (product, version, author, license). / El ejecutable y el instalador llevan metadatos de versión.
- New `CODE_SIGNING_POLICY.md` and `PRIVACY.md`. / Nuevas políticas de firma y de privacidad.
- `compilar.ps1` never closes the NavTool you have installed or running (only the one from its own build folder).
  / `compilar.ps1` ya no cierra el NavTool que tengas instalado o en uso.

**New / Novedades**
- Optional donation link (PayPal) in the About screen and the README — off unless configured, never shown as a
  pop-up. / Enlace de donación opcional (PayPal) en «Acerca de» y el README — apagado salvo que se configure, nunca en una ventana emergente.

## 1.1.2 — 2026-09-21

**Fixes / Correcciones**
- **Microsoft Defender flagged NavTool 1.1.1 as malware** (`Behavior:Win32/Impact.A!ml`) and quarantined `NavTool.exe` right after
  installing. Cause: the Store-apps wizard relaunched NavTool **elevated with a hidden window**, a pattern antivirus engines
  associate with malware. It now uses a normal (visible) elevation prompt. Bisected by building 1.1 (clean), 1.1.1 (flagged) and
  1.1.1 with only that change (clean).
  / **Defender marcó la 1.1.1 como malware** y puso `NavTool.exe` en cuarentena tras instalar. Causa: el asistente de la Tienda
  relanzaba NavTool con permisos elevados y **ventana oculta**. Ahora usa el aviso de administrador normal.
- **The build now scans the executable with Defender and refuses to continue if it is flagged**, and a test forbids hidden
  elevations. / **La compilación analiza el ejecutable con Defender y se detiene si lo marca**; una prueba prohíbe elevaciones ocultas.
- **If you installed 1.1.1:** uninstall it (Start menu → NavTool → Uninstall, or Settings → Apps), reboot the shortcut leftovers,
  and install 1.1.2. / **Si instalaste la 1.1.1:** desinstálala e instala la 1.1.2.

## 1.1.1 — 2026-09-21

**New / Novedades**
- **Microsoft Store apps compatibility wizard** (right-click the bar, or the tray menu). Windows forbids Store (UWP) apps
  such as WhatsApp or the Microsoft Store from reaching `127.0.0.1`, so they could not connect while the NavTool proxy was on.
  The wizard lists the installed apps and adds/removes the official *loopback exemption* for the ones you choose.
  It asks for administrator rights, only touches installed apps, only removes exemptions NavTool created, and the
  uninstaller removes them. A one-time notification explains this when you first turn the proxy on.
  / **Asistente de compatibilidad con apps de la Tienda**: WhatsApp, la Microsoft Store y otras apps UWP no podían conectarse
  con el proxy encendido (restricción de Windows). El asistente añade o quita la exención oficial de loopback para las apps
  que elijas, con permisos de administrador, solo sobre apps instaladas y solo quitando lo que NavTool creó.
- Help updated (Tips section). / Ayuda actualizada (sección Consejos).
- 17 new tests (94 in `pruebas_funciones.py`). / 17 pruebas nuevas.

**Fixes / Correcciones**
- Building NavTool no longer leaves the Windows proxy pointing to a dead port (the build script now restores the proxy
  before closing NavTool). That leftover proxy made download managers such as IDM fail with «cannot connect to proxy».
  / El script de compilación ya no deja el proxy de Windows apuntando a un puerto muerto (hacía fallar a gestores como IDM).

## 1.1 — 2026-09-20

**New / Novedades**
- Monthly data quota with warnings at 80 % and 100 %. / Cuota mensual de datos con avisos al 80 % y al 100 %.
- Block a program's Internet access with Windows Firewall rules (1 h, 4 h or until unblocked). / Bloqueo de programas con reglas del Cortafuegos.
- Language packs: English (default) and Spanish included, load more from the app. / Packs de idioma.
- Installer in English with a Spanish option. / Instalador en inglés con opción de español.
- Three bar states, smaller text and windows (configurable), help, About, 3-second intro. / Barra en 3 estados, ventanas más pequeñas, ayuda, «Acerca de», introducción.
- Credits, GPL-3.0 license. / Créditos y licencia GPL-3.0.

**Fixes / Correcciones**
- The traffic monitor lost most packets on fast downloads (a 6 GB ISO showed 6 %). It now reads Npcap directly and the totals
  match the network card exactly. / El monitor perdía la mayoría de paquetes en descargas rápidas.
- The Traffic window stayed blank until clicked (it simulated the Alt key, which Windows treats as «enter the window menu»).
  / La ventana de Tráfico quedaba en blanco hasta hacer clic (simulaba la tecla Alt).
- With the proxy on, browser traffic appeared as `NavTool.exe`; it now shows the real browser. / Con el proxy encendido, todo aparecía como NavTool.exe.
- Installer messages with accents were garbled (missing UTF-8 BOM). / Mensajes del instalador con tildes rotos.
- Hardened language-pack loading against hostile files (nesting limit, no regex). / Carga de packs de idioma reforzada.

**Under the hood / Por dentro**
- Removed Scapy, pystray and Pillow: own Npcap reader (`pcap.py`), packet parser (`netparse.py`) and tray icon (`tray.py`).
  Only `psutil` remains. Installer went from 28.9 MB to 11 MB, and no GPL-incompatible code ships in the executable.
  / Sin Scapy, pystray ni Pillow; instalador de 11 MB.
- `NavTool.exe --diagnostico` checks Npcap, capture and the tray icon. / Modo de diagnóstico.
