## ValoScope 0.4.4

- **Security fix**: the local server now only answers requests for `127.0.0.1` / `localhost`. Before, a prepared website open in your browser could have read your ValoScope data (DNS rebinding). Your Riot login was never exposed.
- **Live features at your own risk**: enemy scouting, detecting enemy parties and the overlay now ask for a one-time confirmation. Riot's developer policies don't officially allow live info about other players for third-party tools; similar tools like VRY have been tolerated so far, but there's no guarantee against a ban. **If you had enemy scouting turned on, it is off after this update** until you confirm.
- **Enemy parties** are now only detected if you turn this on in the settings. Parties on your own team are always detected.
- README: new privacy section (what is stored, which connections, how to delete everything).

### Deutsch

- **Sicherheitskorrektur**: Der lokale Server antwortet nur noch auf Anfragen an `127.0.0.1` / `localhost`. Vorher hätte eine präparierte Webseite im Browser deine ValoScope-Daten auslesen können (DNS-Rebinding). Deine Riot-Anmeldung war nie betroffen.
- **Live-Funktionen auf eigenes Risiko**: Gegner-Scouting, abgeleitete Gegner-Partys und das Overlay fragen jetzt einmal nach einer Bestätigung. Riots Entwicklerregeln erlauben Live-Infos über andere Spieler für Drittanbieter-Tools offiziell nicht; ähnliche Tools wie VRY duldet Riot bisher, eine Garantie gegen eine Sperre gibt es aber nicht. **Wer das Gegner-Scouting an hatte, findet es nach dem Update ausgeschaltet**, bis er bestätigt.
- **Gegner-Partys** werden nur noch erkannt, wenn du das in den Einstellungen einschaltest. Partys im eigenen Team werden immer erkannt.
- README: neuer Abschnitt Datenschutz (was gespeichert wird, welche Verbindungen, wie man alles löscht).
