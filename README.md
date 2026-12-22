# Kumiki Bambu Monitor

Widget für den [Kumiki](https://kumiki.xyz/) und dazu eine Home-Assistant-App, die ihm die Daten deines Bambu-Lab-Druckers gibt.

## Einrichtung
1. Home Assistant: Einstellungen → Apps → App installieren → ⋮ → Repositorys. Link dieser Seite einfügen.
2. "Kumiki Bambu Monitor" installieren und starten.
3. `bambu-monitor.zip` am Kumiki unter "Widgets" hochladen.
4. Bei allen drei Zielen `http://IP-von-Home-Assistant:8099` eintragen, Haken setzen, aktivieren.

Voraussetzung: Home Assistant OS und die Integration ha-bambulab.

**Sicherheit:** keine Verschlüsselung, keine Anmeldung. Jeder im Heimnetz kann den Status sehen, das Licht schalten und pausieren. Port 8099 nie ins Internet freigeben.

Getestet mit Beispieldaten; entwickelt anhand eines A1 mit deutschem Home Assistant.
