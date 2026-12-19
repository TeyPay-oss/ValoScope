# ValoScope

Ein eigenes Valorant-Tool als Desktop-App.

## Was es kann

Aufbau: **Live** · **Statistik** (Übersicht, Matches, Mitspieler) · **Analyse** (Coach, Tode, Utility) · Zahnrad für Einstellungen. Modus- und Match-Filter gelten global für Statistik und Analyse.

**Live-Match** (Agentenauswahl und laufendes Spiel)
- Rang, RR, Leaderboard-Platz, Peak-Rang mit Act, Winrate im aktuellen Act
- Form: RR-Änderungen der letzten 10 Competitive-Matches als Mini-Diagramm, AFK-Strafen
- Letztes Match jedes Spielers mit K/D/A, ACS, HS% und Ergebnis
- Partys farbig markiert (deine Party und Gegner-Partys)
- Level, Skin der gewählten Waffe, Ø-Rang pro Team
- „2× gesehen“: Spieler, die dir schon begegnet sind (Mitspieler oder Gegner)
- Klick auf einen Spieler: die letzten 5 Matches mit ADR und KAST sowie der Rang-Verlauf über alle Acts

**Gegner-Scouting** (optional, in den Einstellungen einschalten)
- Lädt im laufenden Match die letzten Matches jedes Gegners (3–10, einstellbar) und vergleicht ihn mit allen anderen Spielern aus diesen Matches, also ungefähr auf seinem Rang
- Zeigt nur deutliche Auffälligkeiten als kleine Markierungen unter dem Namen: Schwächen (grün, z. B. „stirbt oft als Erster“, „verliert Nahkämpfe“, „selten auf diesem Agenten“), Stärken (rot, z. B. Entry, hohe Kopftreffer-Quote, Operator) und Spielweise (früh aktiv, spät/Lurker) – jeweils mit Zahlen und einem Tipp
- Team-Fazit über der Gegner-Tabelle und im Spieler-Fenster seine Kills und Tode auf der aktuellen Map
- Startet erst im laufenden Spiel (in der Agentenauswahl sind die Gegner noch nicht bekannt) und braucht etwa eine Minute. Spieler im Streamer-Modus werden nicht analysiert.

**Mitspieler** (wie bei tracker.gg)
- Mit wem du am häufigsten in der Party spielst: Spiele zusammen, Winrate zusammen im Vergleich zu deinem Schnitt, deine und ihre K/D, ACS, ADR und HS%, Lieblingsagent und beste gemeinsame Map
- Winrate in der Solo-Queue im Vergleich
- „Häufig getroffen“: Spieler, die öfter in deinen Matches waren, im Team oder als Gegner, mit Winrate (nur Spieler ohne Streamer-Modus)

**Tode** (wie und wo du stirbst)
- Tode mit Kopftreffer und One-Tap-Tode, jeweils im Vergleich zu deinen eigenen Kills
- Trefferbild: wo dich Gegner treffen (Kopf, Körper, Beine) und wo du triffst
- Womit du stirbst: Waffen und Fähigkeiten, jeweils mit Kopftreffer-Anteil
- Distanz beim Duell und Zeitpunkt in der Runde, jeweils deine Tode neben deinen Kills
- Wie oft du getradet wirst und wie oft du als Erster stirbst
- K/D im Angriff und in der Verteidigung, deine Bilanz gegen einzelne Agenten, Erzfeinde
- Todes-Karte: Positionen deiner Tode und Kills auf der Minimap jeder Map
- Filter auf ein einzelnes Match mit Runden-Zeitstrahl: wann du in jeder Runde getötet hast und gestorben bist, durch wen, mit welcher Waffe, Kopftreffer und Distanz. Direkt erreichbar über „Wie bin ich gestorben?“ im Scoreboard.

**Utility** (aus Replay-Dateien, z. B. Smokes)
- Liest die Replays (`.vrf`), die du in Valorant unter Karriere → Match herunterlädst. Standardordner: `%LOCALAPPDATA%\VALORANT\Saved\Demos`, in den Einstellungen änderbar. Jede Datei wird einmal im Hintergrund ausgewertet (ein paar Sekunden) und gecacht.
- Verknüpfung mit dem Match über die Match-ID im Replay-Kopf, also auch für Replays, die du erst Tage später lädst
- Erkennt jede Fähigkeit mit Zeitpunkt, Position und Standzeit, auch Setups aus der Kaufphase. Die Zuordnung der Spielobjekte ist für über 20 Agenten an echten Replays geprüft; angezeigt werden die echten Fähigkeitsnamen aus den Spieldaten. Wo das Replay nur den Wurfort kennt (z. B. Flashes, Drohnen), steht das im Tooltip: Smokes, Wände, Flashes und Concussions, Aufklärung, Mollys, Fallen, Heilung, Ultimates. Der Werfer wird über sein Fähigkeiten-Objekt bestimmt, das funktioniert auch bei Spiegel-Picks (z. B. Miks in beiden Teams).
- Smokes werden mit den Spielerpositionen aus jedem Kill der Riot-Matchdaten bewertet: zwischen den Teams, zu nah am eigenen Team (gibt dem Gegner Raum) oder tief beim Gegner; geblockte Sichtlinien, Kills und Tode durch den Smoke, gewonnene Duelle in seiner Nähe, Timing gegenüber dem ersten Kill der Runde, Post-Plant
- Flash, Concuss und Aufklärung: Hat dein Team kurz danach in der Nähe einen Kill gemacht?
- Filter pro Fähigkeitsart auf der Karte (Shift-Klick: nur diese Art). Stolperdrähte erscheinen als Linie zwischen ihren Ankern.
- Taktikkarte pro Match mit Rundenfilter: alle Smokes in echter Größe, deine farbig nach Bewertung, Kills mit Schusslinien, optional die Utility der Gegner. Dazu ein Runden-Zeitstrahl mit Standzeit jeder Smoke.
- Hinweise wie im Coach, pro Agent. Ist ein einzelnes Match gewählt, gelten Kennzahlen und Hinweise nur für dieses Match.
- Test ohne App: `python -m valoscope.utility <datei.vrf>` zeigt, was im Replay erkannt wurde

**Coach** (Hinweise pro Agent)
- Wähle einen deiner Agenten und sieh, was deine Daten auf ihm aussagen: Stärken, Schwächen und Auffälligkeiten als konkrete Hinweise
- Verglichen wird mit anderen Spielern desselben Agenten in deinen eigenen Lobbys, also ungefähr auf deinem Rang. Gibt es zu wenige davon, mit dir selbst auf anderen Agenten.
- Rollenspezifisch: Eröffnungsduelle bei Duellanten, frühe Tode bei Controllern und Wächtern, Assists bei Initiatoren
- Außerdem: Fähigkeiten-Nutzung, Ultimates, Trades, Todeszeitpunkt, Distanz, Operator-Tode, Angriff gegen Verteidigung, beste und schlechteste Map, Formverlauf

**Eigene Statistiken** (dauerhaft in SQLite gespeichert)
- K/D, ACS, ADR, Headshot-%, KAST, First Kills und Deaths, Multi-Kills
- RR-Verlauf als Diagramm mit Rang-Stufen
- Auswertung nach Map und nach Agent, Serie der letzten 20 Matches
- Winrate zusammen mit Party-Mitgliedern
- Match-Liste mit komplettem Scoreboard und Runden-Verlauf je Match
- Filter nach Modus (Competitive, Unrated …) und Anzahl der Matches

## Sprachen

Deutsch, Englisch, Französisch und Russisch, umschaltbar über das Zahnrad (Einstellungen → Sprache). Übersetzt werden die Oberfläche, die Coach-Hinweise und die Todesursachen. Rangnamen, Spielmodi sowie Agenten-, Map- und Waffennamen kommen von valorant-api.com in der gewählten Sprache. Auf Deutsch bleiben die Rangnamen englisch, wie in der Community üblich. Zahlen und Datum erscheinen im passenden Format.

- Oberflächen-Texte: `web/i18n.js` (Schlüssel = deutscher Text)
- Backend-Texte: `valoscope/i18n.py`
- `python tools\check_i18n.py` prüft, ob jeder Text in allen Sprachen vorhanden ist.

## Herunterladen

Die fertige `ValoScope.exe` gibt es unter **Releases** auf der GitHub-Seite. Herunterladen, in einen eigenen Ordner legen (z. B. `Dokumente\ValoScope`, nicht `Programme`) und starten. Python ist dafür nicht nötig.

Windows zeigt beim ersten Start eventuell „Der Computer wurde durch Windows geschützt“, weil die Datei nicht signiert ist: „Weitere Informationen“ → „Trotzdem ausführen“.

**Updates:** ValoScope fragt beim Start bei GitHub nach einer neuen Version. Gibt es eine, erscheint oben rechts ein Hinweis. Ein Klick zeigt die Änderungen, „Jetzt aktualisieren“ lädt die neue exe, prüft ihre SHA-256-Prüfsumme und tauscht sie aus. Deine Daten in `%APPDATA%\ValoScope` bleiben erhalten. Abschaltbar in den Einstellungen.

## Aus dem Quellcode starten (Windows)

1. Python 3.10 oder neuer installieren und dabei „Add to PATH“ anhaken.
2. `INSTALL.bat` doppelklicken.
3. `START.bat` startet die App. Valorant darf schon laufen oder später gestartet werden.
4. `START_DEMO.bat` startet die App mit Beispieldaten, ganz ohne Valorant.

Optional: `BUILD_EXE.bat` baut eine einzelne `dist\ValoScope.exe` mit ValoScope-Logo und prüft am Ende selbst, ob das Logo eingebettet ist ([OK]/[FEHLER]). Das Logo liegt in `assets\` und kann mit `python tools\make_icon.py` neu erzeugt werden (benötigt `pip install cairocffi pillow`).

Weitere Startoptionen:
- `python main.py --browser` öffnet die App im Browser statt in einem eigenen Fenster.
- `python main.py --port 8800` legt einen festen Port fest.

## Daten

Alles liegt unter `%APPDATA%\ValoScope\`:
- `valoscope.sqlite`: deine Matches, RR-Verlauf und Begegnungen. Die Match-Details werden komplett gespeichert, spätere Auswertungen brauchen also keine neuen Anfragen.
- `config.json`: Einstellungen (Sprache, Skin-Waffe, wie viele Daten live geladen werden)
- `valoscope.log`: Log zur Fehlersuche
- `cache\`: Agenten, Maps, Skins und Ränge von valorant-api.com (alle 3 Tage aktualisiert), `cache\img\` enthält die Rang-, Agenten- und Skin-Bilder

Nach jedem Match synchronisiert die App automatisch, etwa 45 Sekunden nach Spielende. Riot liefert nur eine begrenzte Historie. Je länger ValoScope läuft, desto vollständiger wird deine Datenbank.

## Wie es funktioniert

```
Riot Client (lokal)          Riot-Server (pd / glz / shared)        valorant-api.com
  lockfile → Token  ───────►  Rang, Match-History, Live-Match  ◄──   Namen, Icons
         │                              │
         └──────── valoscope/riot.py ───┘
                         │
                 valoscope/service.py   ← Status-Polling, Live-Match, Sync, Statistiken
                         │                  analysis.py (KAST, ADR, FK …), db.py (SQLite)
                 valoscope/server.py    ← lokale JSON-API auf 127.0.0.1
                         │
                 web/ (HTML/CSS/JS)     ← Oberfläche im pywebview-Fenster
```

| Datei | Inhalt |
|---|---|
| `valoscope/riot.py` | Lockfile, Token, Region, alle Riot-Endpunkte, Rate-Limit |
| `valoscope/service.py` | Spielstatus, Live-Match, History-Sync, Statistik-Abfragen |
| `valoscope/analysis.py` | Auswertung der Match-Details (ADR, ACS, KAST, FK/FD, 3K+) |
| `valoscope/coach.py` | Agenten-Coach (Vergleich mit gleichem Agenten, regelbasierte Hinweise) |
| `valoscope/deaths.py` | Todes-Analyse (Kopftreffer, One-Taps, Waffen, Distanz, Positionen) |
| `valoscope/replay.py` | Replay-Datei: Kopf (Match-ID, Zeit, Map), Chunks, Ereignisse, Oodle-Entpacken |
| `valoscope/ue_replay.py` | Unreal-Netzwerkstrom: Frames, Pakete, Bunches, Objekt-IDs, Actor-Spawns mit Position |
| `valoscope/scout.py` | Gegner-Scouting: Profil aus den letzten Matches, Vergleich mit der Lobby, Hinweise |
| `valoscope/utility.py` | Utility erkennen, Werfer zuordnen, Smokes und Support bewerten, Hinweise |
| `valoscope/db.py` | SQLite-Schema |
| `valoscope/mock.py` | Demo-Modus mit simulierten Daten |
| `web/app.js` | Oberfläche (ohne externe Bibliotheken) |

## Neue Version veröffentlichen

1. Einmalig: Repo auf GitHub anlegen und in `valoscope/version.py` bei `GITHUB_REPO` eintragen, z. B. `"deinname/ValoScope"`.
2. `__version__` in `valoscope/version.py` erhöhen, z. B. auf `0.2.0`, und committen.
3. Tag pushen: `git tag v0.2.0` und `git push origin v0.2.0`.

GitHub Actions (`.github/workflows/release.yml`) prüft, ob Tag und Version zusammenpassen, prüft die Übersetzungen, baut die exe unter Windows, erzeugt `ValoScope.exe.sha256` und veröffentlicht das Release mit automatischen Änderungsnotizen. Die Notizen lassen sich danach auf GitHub bearbeiten; die App zeigt sie im Update-Fenster an.

Versionsnummern: `0.1.1` für Fehlerbehebungen, `0.2.0` für neue Funktionen, `1.0.0` sobald alles stabil läuft. Ändert sich das Datenbank-Schema, kommt in `valoscope/db.py` ein Eintrag in `MIGRATIONS` dazu, damit vorhandene Datenbanken beim Update mitwachsen.

## Lizenz

ValoScope ist freie Software unter der **GNU GPL v3** (siehe `LICENSE`), unter anderem weil der Replay-Entpacker `pyooz` GPL-lizenziert ist. Wer die exe weitergibt, muss auch den Quellcode zugänglich machen – mit dem öffentlichen Repo ist das erfüllt.

ValoScope isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

## Fair Play und Datenschutz

- ValoScope liest **keinen Spielspeicher** und verändert nichts am Spiel. Es nutzt dieselbe lokale API wie vRY. Diese API wird von Riot aber **nicht offiziell unterstützt**. Die Nutzung erfolgt auf eigenes Risiko, und Riot kann die Endpunkte jederzeit ändern.
- **Streamer-Modus wird respektiert.** Bei Spielern im Incognito-Modus werden kein Name, kein Peak und keine Historie geladen. Angezeigt wird nur der aktuelle Rang, wie im Spiel.
- In alten Scoreboards erscheinen Namen nur für dich, deine Party und Spieler, die ValoScope live ohne Streamer-Modus gesehen hat. Alle anderen werden mit ihrem Agenten angezeigt.
- Der Server lauscht nur auf `127.0.0.1` und ist nicht aus dem Netzwerk erreichbar.

## Wenn etwas nicht klappt

- **„Kein Lockfile gefunden“**: Der Riot Client läuft nicht.
- **Live-Tabelle bleibt leer**: In `valoscope.log` nachsehen. Nach Valorant-Patches ändert Riot manchmal Felder.
- **Rate-Limit (429)**: In den Einstellungen „Match-Details pro Spieler“ auf 0 oder 1 setzen.
