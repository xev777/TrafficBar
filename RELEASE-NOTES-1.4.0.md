# TrafficBar 1.4.0

## What's new / Novedades
- **Connection health.** Right-click the bar → "Connection health…" → **Diagnose** (about 10 seconds). It measures latency, jitter and packet
  loss to your router and to the DNS your PC already uses, times a DNS lookup and, on Wi-Fi, reads the signal. Then it explains in plain
  language where the problem is: weak Wi-Fi, your local network, your provider, or just the site you visit. With the traffic monitor on
  (Npcap) it also names the programs using the most network. **Read-only**: it changes nothing, stores nothing and sends nothing. Only your
  router and your DNS are contacted; a public server (Cloudflare 1.1.1.1) is optional and off by default.
  / **Salud de la conexión.** Clic derecho en la barra → «Salud de la conexión…» → **Diagnosticar** (unos 10 segundos). Mide respuesta,
  variación y pérdida hasta tu router y hasta el DNS que ya usa tu PC, cronometra una consulta DNS y, en Wi-Fi, lee la señal. Después explica en
  lenguaje sencillo dónde está el problema: Wi-Fi débil, tu red local, tu proveedor o solo el sitio que visitas. Con el monitor de tráfico
  (Npcap) nombra además los programas que más red usan. **Solo lee**: no cambia nada, no guarda nada y no envía nada. Solo se contacta con tu
  router y tu DNS; un servidor público (Cloudflare 1.1.1.1) es opcional y viene desactivado.
- Fix: the "Scheduled blocks" list follows the chosen theme. / Corrección: la lista de «Bloqueos con horario» sigue el tema elegido.

## Notes / Notas
- **Requires Windows 10 or 11 (64-bit).** / **Requiere Windows 10 u 11 (64 bits).**
- **The executables are not code-signed**; SmartScreen may warn ("More info" → "Run anyway"). Check the SHA-256 below, or verify
  the build with `gh attestation verify <file> --repo xev777/TrafficBar`. / **Los ejecutables no están firmados**; SmartScreen puede
  avisar. Comprueba el SHA-256 o verifica la compilación con `gh attestation verify`.
- The installer offers to install Npcap if it is missing (needed only by the traffic monitor). / El instalador ofrece instalar Npcap
  si falta (solo lo necesita el monitor de tráfico).
- Licensed under **GPL-3.0**. / Licencia **GPL-3.0**.

Full history: [CHANGELOG.md](CHANGELOG.md). / Historial completo: [CHANGELOG.md](CHANGELOG.md).
