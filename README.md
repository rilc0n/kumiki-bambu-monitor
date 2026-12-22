# Kumiki Bambu A1 Monitor

Widget für den [Kumiki](https://kumiki.xyz/) und dazu eine Home-Assistant-App, die ihm die Daten deines Druckers gibt.

**Für Bambu Lab A1 und A1 mini, mit AMS lite oder ohne AMS.** Ein großes AMS am A1 zeigt nur die ersten vier Slots.

## Einrichtung
1. Home Assistant: Einstellungen → Apps → App installieren → ⋮ → Repositorys. Link dieser Seite einfügen.
2. "Kumiki Bambu A1 Monitor" installieren und starten.
3. `bambu-monitor.zip` am Kumiki unter "Widgets" hochladen.
4. Bei beiden Zielen `http://IP-von-Home-Assistant:8099` eintragen, Haken setzen, aktivieren.

Voraussetzung: Home Assistant OS und die Integration ha-bambulab.

**Sicherheit:** keine Verschlüsselung, keine Anmeldung. Jeder im Heimnetz kann den Status sehen und das Licht schalten. Port 8099 nie ins Internet freigeben.

Entwickelt mit einem A1 mit AMS lite und deutschem Home Assistant. A1 mini noch nicht getestet.
