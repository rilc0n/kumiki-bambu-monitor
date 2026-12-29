# Kumiki Bambu A1 Monitor

Zeigt auf dem [Kumiki](https://kumiki.xyz), was dein Bambu Lab A1 gerade macht: Fortschritt, Restzeit, Schicht,
Temperaturen und Filamentfarben. Bei Störungen meldet er sich mit einem Ton, und das Druckerlicht lässt sich
direkt am Kumiki schalten.

![So sieht das Widget auf dem Kumiki aus](vorschau.png)

Für **A1 und A1 mini**, mit AMS lite oder ohne AMS. Der A1 mini ist noch nicht getestet.

## Voraussetzungen

- Kumiki ab Firmware 0.24.0
- Home Assistant OS
- Drucker in Home Assistant eingebunden über die Integration [ha-bambulab](https://github.com/greghesp/ha-bambulab)
- Kumiki, Drucker und Home Assistant im selben Netzwerk

## Installation

Du installierst zwei Dinge: eine **App in Home Assistant**, die die Druckerdaten bereitstellt, und das
**Widget auf dem Kumiki**, das sie anzeigt.

### 1. App in Home Assistant

1. **Einstellungen → Apps → App installieren** öffnen.
2. Über **⋮ → Repositorys** diese Adresse hinzufügen: `https://github.com/rilc0n/kumiki-bambu-monitor`
3. **Kumiki Bambu A1 Monitor** installieren und starten.

### 2. Widget auf dem Kumiki

1. Oben in der Dateiliste `bambu-monitor.zip` anklicken und herunterladen (nicht entpacken).
2. Auf der Einstellungsseite des Kumiki unter **Widgets** hochladen.
3. In **beide** Adressfelder `http://IP-von-Home-Assistant:8099` eintragen, z. B. `http://192.168.178.50:8099`.
   Die IP steht in Home Assistant unter **Einstellungen → System → Netzwerk**.
4. Haken setzen, Widget aktivieren, speichern.

## Bedienung

| Anzeige | Bedeutung |
|---|---|
| Balken über dem Gesicht | Es wird gedruckt. Antippen öffnet den Monitor. |
| Große Taste unten | Druckerlicht ein- oder ausschalten |
| Licht bleibt AN/AUS | Bei aktivem Zeitraffer ist die Taste gesperrt. |
| Schmaler roter Streifen | Meldung vom Drucker. Antippen zum Lesen, erneut antippen zum Ausblenden. |
| Großer roter Kasten | Störung, der Drucker braucht dich. |
| Graues Boot | Drucker ist aus oder nicht erreichbar. |

## Probleme

- **Keine Verbindung:** Adresse in beiden Feldern prüfen. Läuft die App?
- **Kein Drucker gefunden:** ha-bambulab ist noch nicht eingerichtet.
- **Nach einem Widget-Update:** Adressen und Haken müssen neu gesetzt werden.

## Gut zu wissen

- Bei einem großen AMS werden nur die ersten vier Slots angezeigt.
- Die Verbindung ist unverschlüsselt und ohne Anmeldung. Port 8099 **nicht** im Router nach außen freigeben.
