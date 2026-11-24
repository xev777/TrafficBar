# TrafficBar 1.3.0

## What's new / Novedades
- **Scheduled blocks.** Right-click the bar → "Scheduled blocks…": pick a program, a start and end time (it can cross midnight, e.g. 22:00–07:00)
  and the days. While the schedule is in effect the program has no Internet (Windows Firewall rule); when it ends, it is released. A program you
  blocked by hand is never touched. Needs administrator rights and TrafficBar running.
  / **Bloqueos con horario.** Clic derecho en la barra → «Bloqueos con horario…»: elige un programa, hora de inicio y de fin (puede cruzar la
  medianoche, p. ej. 22:00–07:00) y los días. Mientras el horario está en vigor, el programa no tiene Internet (regla del Cortafuegos); al
  terminar se libera. Un programa que bloqueaste a mano nunca se toca. Requiere administrador y TrafficBar abierto.
- **Global shortcuts** (optional, off by default): **Ctrl+Alt+T** shows/hides the bar, **Ctrl+Alt+P** turns the protection on/off, from any program.
  / **Atajos globales** (opcionales, desactivados): **Ctrl+Alt+T** muestra/oculta la barra y **Ctrl+Alt+P** enciende/apaga la protección, desde cualquier programa.
- **Follow the Windows theme**: in the theme menu, the bar switches to Dark or Light according to Windows' app mode.
  / **Seguir el tema de Windows**: en el menú de temas, la barra pasa a Oscuro o Claro según el modo de aplicaciones de Windows.
- The built-in help now covers themes, shortcuts, scheduled blocks and CSV export. / La ayuda integrada explica temas, atajos, bloqueos con horario y exportación a CSV.

## Notes / Notas
- **Requires Windows 10 or 11 (64-bit).** / **Requiere Windows 10 u 11 (64 bits).**
- **The executables are not code-signed**; SmartScreen may warn ("More info" → "Run anyway"). Check the SHA-256 below, or verify
  the build with `gh attestation verify <file> --repo xev777/TrafficBar`. / **Los ejecutables no están firmados**; SmartScreen puede
  avisar. Comprueba el SHA-256 o verifica la compilación con `gh attestation verify`.
- The installer offers to install Npcap if it is missing (needed only by the traffic monitor). / El instalador ofrece instalar Npcap
  si falta (solo lo necesita el monitor de tráfico).
- Licensed under **GPL-3.0**. / Licencia **GPL-3.0**.

Full history: [CHANGELOG.md](CHANGELOG.md). / Historial completo: [CHANGELOG.md](CHANGELOG.md).
