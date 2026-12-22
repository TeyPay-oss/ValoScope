<p align="center"><img src="assets/app-icon.svg" width="120" alt="ValoScope logo"></p>

# ValoScope

**[English](#english)** · **[Deutsch](#deutsch)**

A Valorant stats tool as a desktop app: live match info, your own stats, death and utility analysis from replays, and optional enemy scouting. Built with AI – see [Made with AI](#made-with-ai).

---

## English

### Made with AI

ValoScope was built with AI. The idea, the direction, the testing in real matches and all decisions come from me ([TeyPay-oss](https://github.com/TeyPay-oss)). The code, the documentation, the trailer and its music were created by an AI assistant (Claude by Anthropic) based on that; the logo was also designed with AI help. I'm saying this openly because I don't want to take credit for work I didn't write myself.

### Screenshots

<table>
<tr><td width="50%"><a href="docs/screenshots/en-live.jpg"><img src="docs/screenshots/en-live.jpg" alt="Live match with win chance and team scouting"></a><br><sub>Live match with win chance and team scouting</sub></td><td width="50%"><a href="docs/screenshots/en-recap.jpg"><img src="docs/screenshots/en-recap.jpg" alt="Recap after the match"></a><br><sub>Recap after the match</sub></td></tr>
<tr><td width="50%"><a href="docs/screenshots/en-stats.jpg"><img src="docs/screenshots/en-stats.jpg" alt="Stats with RR history and streaks"></a><br><sub>Stats with RR history and streaks</sub></td><td width="50%"><a href="docs/screenshots/en-coach.jpg"><img src="docs/screenshots/en-coach.jpg" alt="Coach tips per agent"></a><br><sub>Coach tips per agent</sub></td></tr>
<tr><td width="50%"><a href="docs/screenshots/en-play.jpg"><img src="docs/screenshots/en-play.jpg" alt="Replaying a match on the minimap"></a><br><sub>Replaying a match on the minimap</sub></td><td width="50%"><a href="docs/screenshots/en-utility.jpg"><img src="docs/screenshots/en-utility.jpg" alt="Smokes and utility from replays"></a><br><sub>Smokes and utility from replays</sub></td></tr>
</table>

### Features

Layout: **Live** · **Matches** (your match list; a click opens a match with Overview, Play, Deaths and Utility) · **Coach** (Tips, Deaths and Utility across all matches, plus Ask) · **Stats** (Overview, Teammates, Hall of Fame, Win chance) · overlay button · gear icon for settings. Mode and match filters apply to everything except a single opened match.

**Live match** (agent select and in game)
- Rank, RR, leaderboard position, peak rank with act, win rate in the current act
- Form: RR changes of the last 10 competitive matches as a mini chart, AFK penalties
- Each player's last match with K/D/A, ACS, HS% and result
- Parties colour-coded (your party and enemy parties)
- Level, skin of the chosen weapon, average rank per team
- Players you've played with or against before, with your record: "6:2 as opponents" or "20× together"; the tooltip shows wins and losses with and against them and the last meeting
- Click a player: their last 5 matches with ADR and KAST, plus rank history across all acts. "Copy as image" puts a player card on the clipboard.

**Recap after the match**
- When you're back in the menu, the Live page shows your last match: result, RR change, new rank, place in the lobby by ACS and the win chance before the match
- K/D, ACS, ADR, HS% and KAST against your average of the last 20 matches in the same mode, highlights (MVP, aces, multi-kills, first kills) and one tip for the next match
- "Copy as image" for sharing, e.g. in Discord

**Overlay**
- Small window that stays on top: map, win chance and both teams with rank, party and the most important scouting tag. Open it with the button next to the gear icon or in the settings.
- Visible over the game when Valorant runs in "Windowed fullscreen"; in exclusive fullscreen Windows hides it

**Agent select and today's record**
- During agent select: your own win rate, K/D and number of matches per agent on this map; agents already locked by teammates are greyed out
- In the menu: today's wins, losses, RR, K/D and ACS compared with your average. If your data clearly shows that you play worse after two losses in a row, ValoScope suggests a break.

**Win chance** (during the match)
- Estimated win probability for your team vs. the enemy, built from average rank, momentum (wins in each player's last 5 matches, extra weight for losing streaks), act win rate and form from scouting (K/D vs. their lobbies)
- Every factor is listed with its effect in percentage points, so you can see why. Deliberately conservative (20–80 %), because a single match has a lot of chance.
- ValoScope saves the win chance of each match and later compares it with the result (Stats → Win chance): how often the favourite won, whether e.g. "60 %" really means about 60 % wins, and which factors were right. Can be hidden in the settings.

**Enemy and team scouting** (optional, enable in settings)
- During a match, loads each enemy's recent matches (3–10, configurable) and compares them with all other players in those matches – roughly at their rank
- Shows only clear patterns as small tags under the name: weaknesses (green, e.g. "often dies first", "loses close fights", "rarely plays this agent"), strengths (red, e.g. entry, high headshot rate, Operator) and playstyle (early fighter, late/lurker) – each with numbers and a tip
- Team summary above the enemy table; in the player window their kills and deaths on the current map
- Your own team can be scouted too (separate switch), already during agent select: strengths you can rely on (green) and weak spots to cover (orange), with a team summary
- Enemy scouting starts once the match is running (enemies aren't known during agent select) and takes about a minute. Players in streamer mode are not analysed.

**Teammates** (like tracker.gg)
- Who you queue with most: games together, win rate together vs. your average, your and their K/D, ACS, ADR and HS%, favourite agent and best map together
- Solo-queue win rate for comparison
- "Met often": players who keep showing up in your matches, as teammate or enemy, with win rate (only players without streamer mode)

**Deaths** (how and where you die)
- Headshot deaths and one-tap deaths, compared with your own kills
- Hit pattern: where enemies hit you (head, body, legs) and where you hit
- What kills you: weapons and abilities, each with headshot share
- Duel distance and time in round, your deaths next to your kills
- How often you get traded and how often you die first
- K/D on attack and defense, your record against individual agents, nemeses
- Death map: your deaths and kills on each map's minimap
- Filter to a single match with a round timeline: when you killed and died, by whom, with which weapon, headshot and distance. Also reachable via "How did I die?" in the scoreboard.

**Utility** (from replay files, e.g. smokes)
- Reads the replays (`.vrf`) you download in Valorant under Career → Match. Default folder: `%LOCALAPPDATA%\VALORANT\Saved\Demos`, changeable in settings. New files are picked up on their own, even if the page is closed, and analysing pauses during a match. Each file is analysed once in the background (a few seconds) and cached.
- Linked to the match via the match ID in the replay header – also for replays you download days later
- Detects every ability with time, position and duration, including buy-phase setups: smokes, walls, flashes and concussions, recon, mollies, traps, heals, ultimates. The mapping of game objects has been checked on real replays for 20+ agents; the real ability names from the game data are shown. Where the replay only knows where an ability was thrown from (e.g. flashes, drones), the tooltip says so. The caster is identified through their ability object, which also works for mirror picks (e.g. Miks on both teams).
- Smokes are rated using the player positions from every kill in Riot's match data: between the teams, too close to your own team (gives the enemy space) or deep in enemy space; blocked sightlines, kills and deaths through the smoke, duels won nearby, timing relative to the round's first kill, post-plant
- Smokes in passages: ValoScope measures the walls from the minimap and checks whether the smoke lines up with the edges on your side. If it sticks out, enemies can move inside the smoke and come out at different angles; the map then shows the better spot as a dashed circle. Open areas and unclear cases are not rated.
- Sentinels (Killjoy, Cypher, Chamber, Vyse): checks whether your traps triggered before you died, since your devices switch off with you, and whether a trap covered the flank on attack
- Further tips: smokes that fade right before the fight, traps or recon in the same spot every round, recharging abilities you never use twice, plus advice that fits the agent. Every flash, concuss and recon ability has its own time window.
- Flash, concuss, recon, traps and damage: did your team get a kill nearby shortly after?
- The page adapts to the agent: smoke analysis only for agents with smokes, otherwise the impact of their flashes, recon, traps and damage
- Filters per ability type on the map (Shift-click: show only that type). Tripwires are drawn as a line between their anchors.
- Tactical map per match with round filter: all smokes at real size, yours coloured by rating, kills with shot lines, optionally the enemy's utility. Plus a round timeline with each smoke's duration.
- Tips like in the coach, per agent. With a single match selected, stats and tips apply to that match only.
- Test without the app: `python -m valoscope.utility <file.vrf>` shows what was detected in a replay

**Ask** (Coach → Ask)
- Type a question such as "why do I lose on Haven?" or "who do I win most with?" and get an answer worked out from your saved matches. No AI, and your question never leaves your PC.
- 22 topics: maps, agents, aim, deaths, enemy agents, weapons, sides, clutches, rank, teammates, progress, tips and more. A map, agent, weapon, side or "last 20 matches" in the question works as a filter.
- Small typos are tolerated. The answer always shows how the question was understood and offers other readings; unclear questions are not guessed.

**Coach** (tips per agent)
- Pick one of your agents and see what your data says: strengths, weaknesses and patterns as concrete tips
- Compared with other players on the same agent in your own lobbies – roughly at your rank. If there are too few, with yourself on other agents.
- Role-specific: opening duels for duelists, early deaths for controllers and sentinels, assists for initiators
- Also: ability usage, ultimates, trades, time of death, distance, Operator deaths, attack vs. defense, best and worst map, form

**Your stats** (stored permanently in SQLite)
- K/D, ACS, ADR, headshot %, KAST, first kills and deaths, multi-kills
- RR history chart with rank tiers, for the current act or overall, with winning and losing streaks highlighted and the RR change, best point and longest streak above it
- Breakdown by map and agent, streak of the last 20 matches
- **Progress & tasks:** charts for headshot rate, K/D, ACS, ADR, KAST and first death rate per match with a 5-match average and your lobby average as reference. From these, ValoScope derives up to three tasks for your next 5 full matches (e.g. "More headshots: your lobbies are at 25 %, you at 18 %, goal 22.5 %") and tracks whether you made them. Your current tasks are also shown in the live match and in the overlay. Goals never ask for more than you already manage in good phases (plus a small step for weaknesses), get smaller after a failed task and stop at a fixed limit, e.g. 35 % headshots. From there it is about keeping the level.
- Attack and defence are judged separately: tips say which side they apply to and use that side's numbers. New: needless pushes as a defender (deaths before the plant in the attackers' half, derived from walking distances on the map; not on Fracture) and too much risk after the plant on attack. Deaths and Utility can be filtered by side.
- Overrotating: rounds in which you started at the site that was planted later, but had already left. Tips on pushes, post-plant risk and rotations name the latest rounds so you can check them in the replay.
- All of this is on one page: tasks on top, then tips per agent, then your progress charts.
- **Replay match:** plays every round as a 2D top-down view on the minimap with kills, plant, defuse and a timeline. Works for every saved match; if you downloaded the replay in Valorant, smokes and abilities are shown too. Riot only provides player positions at kills, plant and defuse (a downloaded replay adds the spots abilities were thrown from), so in between the dots stay at the last known spot and fade. ValoScope does not decode the movement data that Riot obscures in replay files.
- **Clutches:** rounds in which you were the last one alive on your team, reached and won, split by 1v1 to 1v5. Match details show them for every player, the recap names clutches you won. Won means your team took the round, also by defuse, spike or time.
- **Hall of Fame:** your best single-match values from full matches, won or lost (one team reached 13 rounds, overtime included) – highest K/D, most kills, highest ACS, ADR, headshot rate and KAST, most first kills, assists, multi-kills and aces, fewest deaths – each with date, map and agent. On a tie in counts such as aces, the match with fewer rounds wins. "You" shows your best value only; "With mates" includes friends from your party, top 3 per category, one place per account at most. The recap shows which Hall of Fame places a match reached.
- Win rate together with party members
- Match list with full scoreboard and round history per match
- Filter by mode (Competitive, Unrated …) and number of matches

### Languages

English, German, French and Russian, switchable via the gear icon (Settings → Language). The interface, coach tips and causes of death are translated. Rank names, game modes and agent, map, weapon and ability names come from valorant-api.com in the chosen language. Numbers and dates use the matching format.

### Download

Get `ValoScope.exe` from **Releases** on the GitHub page. Put it in its own folder (e.g. `Documents\ValoScope`, not `Program Files`) and run it. No Python needed.

On first start Windows may show "Windows protected your PC" because the file isn't signed: "More info" → "Run anyway". See the [Code signing policy](CODE_SIGNING_POLICY.md).

**Updates:** ValoScope checks GitHub for a new version on start and every 30 minutes while running (can be turned off in the settings). If there is one, a window with the changes opens, but never during agent select or a match. "Later" closes it, the notice at the top right brings it back; "Update now" downloads the new exe, verifies its SHA-256 checksum and swaps it in. Your data in `%APPDATA%\ValoScope` is kept. Can be turned off in settings.

### Running from source (Windows)

1. Install Python 3.10 or newer and tick "Add to PATH".
2. Double-click `INSTALL.bat`.
3. `START.bat` starts the app. Valorant can already be running or be started later.
4. `START_DEMO.bat` starts the app with sample data, no Valorant needed.

`BUILD_EXE.bat` builds a single `dist\ValoScope.exe` with the ValoScope icon. More options: `python main.py --browser` opens the app in your browser, `python main.py --port 8800` sets a fixed port.

### Data

Everything lives in `%APPDATA%\ValoScope\`: `valoscope.sqlite` (your matches, RR history, encounters, replay analyses), `config.json` (settings), `valoscope.log` (log for troubleshooting) and `cache\` (game data and images from valorant-api.com). Nothing is uploaded anywhere. After every match the app asks right away and then every few seconds until Riot provides the data. Recap, statistics and analysis then refresh on their own; the RR follows as soon as it is available. Riot only provides limited history – the longer ValoScope runs, the more complete your database gets.

### Fair play and privacy

- ValoScope **does not read game memory** and changes nothing in the game. It uses the same local API as VALORANT-rank-yoinker. This API is **not officially supported** by Riot; use at your own risk, and Riot can change the endpoints at any time.
- Each user only sees their own account: ValoScope uses the Riot Client logged in on that PC.
- **Streamer mode is respected.** For players in incognito mode no name, peak or history is loaded, and they are not scouted. Only the current rank is shown, as in the game.
- The server only listens on `127.0.0.1` and can't be reached from the network. It also refuses requests made under any other host name, so websites open in your browser can't read it.
- **Live features are off by default and at your own risk.** Enemy scouting, detecting enemy parties and the overlay show you live info about other players. Riot's developer policies don't officially allow this for third-party tools; Riot has tolerated similar tools like VRY so far, but there's no guarantee against a ban. ValoScope asks you to confirm this once before turning one of them on. Stats, recap, deaths, utility analysis and coach are review features after the match.
- ValoScope isn't registered with or approved by Riot Games.

### Privacy

- **No server, no tracking.** ValoScope has no server of its own and sends no usage data. The developer never sees your data.
- **What is stored:** your matches and those of the players in them (Riot IDs, ranks, stats), your settings and a log, all only on your PC in `%APPDATA%\ValoScope\`.
- **Connections:** the Riot Client and Riot's game servers (with your own login, like the game itself), valorant-api.com for names and images, and GitHub to check for updates. These services see your IP address, as with any website.
- **Delete everything:** close ValoScope and delete the folder `%APPDATA%\ValoScope\`. Copied diagnostics contain no names, IDs or user paths.

### How it works

ValoScope is a Python backend plus a web interface. Both run locally and are packed into a single `.exe`.

**Languages and libraries**
- **Python 3.12** for the backend, with `requests` (HTTP), `pywebview` (app window) and `pyooz` (Oodle decompressor for replays)
- **JavaScript, HTML and CSS** without a framework for the interface; charts and maps are drawn directly as SVG
- **SQLite** as the local database
- Interface in English, German, French and Russian

**Connections**

```
Riot Client (local) ──┐
Riot game servers ────┼──► Python backend ──► SQLite (%APPDATA%\ValoScope)
valorant-api.com ─────┤          │
GitHub (updates) ─────┘          ▼
                      HTTP server on 127.0.0.1
                                 │
                                 ▼
                App window (pywebview / WebView2)
```

- ValoScope reads the lockfile of the running Riot Client to get a local login and uses it to query Riot's game servers (rank, match history, live match, parties).
- A small HTTP server serves the interface and a JSON API. It only listens on `127.0.0.1`, only accepts requests for `127.0.0.1`/`localhost`, and changes additionally require the `X-ValoScope` header.
- `pywebview` opens a normal Windows window using Microsoft's WebView2 (Edge engine). The overlay is a second, always-on-top window.
- No server of its own, no telemetry.

**Backend (`valoscope/`)**

| File | Purpose |
|---|---|
| `riot.py` | Lockfile, login, region, all Riot endpoints, rate limit |
| `service.py` | Game state, live match, parties, history sync, stats queries |
| `server.py` | Local HTTP server and JSON API |
| `db.py` | SQLite schema and queries |
| `content.py` | Agents, maps, ranks and images from valorant-api.com (cached) |
| `analysis.py` | Metrics from match details (ADR, ACS, KAST, FK/FD, 3K+) |
| `coach.py` | Agent coach with rule-based tips |
| `ask.py` | Answers typed questions from your own matches, without AI (check: `python tests/ask_cases.py`) |
| `deaths.py` | Death analysis (headshots, one-taps, weapons, distance, positions) |
| `scout.py` | Scouting: profile from recent matches compared with the lobby |
| `prediction.py` | Win chance from rank, momentum, act win rate and form |
| `insights.py` | Post-match recap, win-chance accuracy, shared matches |
| `replay.py`, `ue_replay.py` | Valorant replays (`.vrf`): Unreal Engine 5 network stream, objects with positions |
| `passages.py` | Read walls from the minimap, check smokes in passages |
| `sides.py` | Which half of the map belongs to whom, defender pushes |
| `utility.py` | Detect utility, assign the caster, rate smokes and support |
| `updater.py` | Update check on GitHub, checksum, replacing the exe |
| `i18n.py` | Translations of backend texts |
| `mock.py` | Demo mode with simulated data |

**Frontend (`web/`)**: `index.html` (layout, startup animation), `app.js` (all pages, charts, overlay), `style.css` (design, animations), `i18n.js` (translations). The interface gets all data via `fetch` from the local API.

**Building the `.exe`**
- **PyInstaller** packs Python, all libraries, the `web/` folder and the icon into one file: `--onefile --noconsole --icon assets/valoscope.ico`.
- Locally with `BUILD_EXE.bat` (builds `dist\ValoScope.exe` and the SHA-256 checksum).
- Automatically via GitHub Actions: when a new version number in `valoscope/version.py` lands on `main`, GitHub builds the exe on Windows, checks the translations and creates the release with the exe, checksum and `RELEASE_NOTES.md`.
- `tools/make_icon.py` generates the icons from the SVG sources in `assets/`.
- The exe isn't code-signed, so Windows shows a SmartScreen warning on first start.

### Troubleshooting

- **"No lockfile found"**: the Riot Client isn't running.
- **Live table stays empty**: check `valoscope.log`. Riot sometimes changes fields after Valorant patches.
- **Rate limit (429)**: set "Match details per player" to 0 or 1 in settings, or turn off enemy scouting.
- **Reporting a bug**: Settings → "Copy diagnostics" copies version, status and the latest log lines without names, IDs and user paths. Paste it into your issue or message.

### Releasing a new version (maintainers)

1. Raise `__version__` in `valoscope/version.py` (e.g. to `0.4.0`) and write the notes for it in `RELEASE_NOTES.md` (English first, then German).
2. Push both to `main`. If no release exists for that version yet, the workflow creates the tag and the release itself. Pushes without a new version publish nothing. Creating a release with tag `v0.4.0` on GitHub by hand still works too.

GitHub Actions (`.github/workflows/release.yml`) checks that tag and version match, checks the translations, builds the exe on Windows, creates `ValoScope.exe.sha256` and attaches both to the release. The installed apps then offer the update. If the database schema changes, add an entry to `MIGRATIONS` in `valoscope/db.py`.

### License

ValoScope is free software under the **GNU GPL v3** (see `LICENSE`), partly because the replay decompressor `pyooz` is GPL-licensed.

ValoScope isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

---

## Deutsch

Ein Valorant-Statistik-Tool als Desktop-App: Live-Infos zum Match, eigene Statistiken, Todes- und Utility-Analyse aus Replays und optionales Gegner-Scouting.

### Mit KI erstellt

ValoScope ist mit KI entstanden. Die Idee, die Richtung, das Testen in echten Matches und alle Entscheidungen kommen von mir ([TeyPay-oss](https://github.com/TeyPay-oss)). Code, Dokumentation, Trailer und dessen Musik hat auf dieser Grundlage ein KI-Assistent erstellt (Claude von Anthropic); auch das Logo ist mit KI-Hilfe entstanden. Ich sage das offen, weil ich mich nicht mit fremden Federn schmücken möchte.

### Screenshots

<table>
<tr><td width="50%"><a href="docs/screenshots/de-live.jpg"><img src="docs/screenshots/de-live.jpg" alt="Live-Match mit Siegchance und Team-Scouting"></a><br><sub>Live-Match mit Siegchance und Team-Scouting</sub></td><td width="50%"><a href="docs/screenshots/de-recap.jpg"><img src="docs/screenshots/de-recap.jpg" alt="Rückblick nach dem Match"></a><br><sub>Rückblick nach dem Match</sub></td></tr>
<tr><td width="50%"><a href="docs/screenshots/de-stats.jpg"><img src="docs/screenshots/de-stats.jpg" alt="Statistik mit RR-Verlauf und Serien"></a><br><sub>Statistik mit RR-Verlauf und Serien</sub></td><td width="50%"><a href="docs/screenshots/de-coach.jpg"><img src="docs/screenshots/de-coach.jpg" alt="Coach-Tipps pro Agent"></a><br><sub>Coach-Tipps pro Agent</sub></td></tr>
<tr><td width="50%"><a href="docs/screenshots/de-play.jpg"><img src="docs/screenshots/de-play.jpg" alt="Match abspielen auf der Minimap"></a><br><sub>Match abspielen auf der Minimap</sub></td><td width="50%"><a href="docs/screenshots/de-utility.jpg"><img src="docs/screenshots/de-utility.jpg" alt="Smokes und Utility aus Replays"></a><br><sub>Smokes und Utility aus Replays</sub></td></tr>
</table>

### Was es kann

Aufbau: **Live** · **Matches** (deine Match-Liste; ein Klick öffnet ein Match mit Übersicht, Abspielen, Tode und Utility) · **Coach** (Tipps, Tode und Utility über alle Matches, dazu Fragen) · **Statistik** (Übersicht, Mitspieler, Ruhmeshalle, Siegchance) · Overlay-Knopf · Zahnrad für Einstellungen. Modus- und Match-Filter gelten überall außer in einem einzelnen geöffneten Match.

**Live-Match** (Agentenauswahl und laufendes Spiel)
- Rang, RR, Leaderboard-Platz, Peak-Rang mit Act, Winrate im aktuellen Act
- Form: RR-Änderungen der letzten 10 Competitive-Matches als Mini-Diagramm, AFK-Strafen
- Letztes Match jedes Spielers mit K/D/A, ACS, HS% und Ergebnis
- Partys farbig markiert (deine Party und Gegner-Partys)
- Level, Skin der gewählten Waffe, Ø-Rang pro Team
- Spieler, mit oder gegen die du schon gespielt hast, mit deiner Bilanz: „6:2 als Gegner“ oder „20× zusammen“; der Tooltip zeigt Siege und Niederlagen mit und gegen sie und die letzte Begegnung
- Klick auf einen Spieler: die letzten 5 Matches mit ADR und KAST sowie der Rang-Verlauf über alle Acts. „Als Bild kopieren“ legt eine Spielerkarte in die Zwischenablage.

**Rückblick nach dem Match**
- Zurück im Menü zeigt die Live-Seite dein letztes Match: Ergebnis, RR-Änderung, neuer Rang, Platz in der Lobby nach ACS und die Siegchance vor dem Match
- K/D, ACS, ADR, HS% und KAST gegen deinen Schnitt der letzten 20 Matches im selben Modus, Highlights (MVP, Aces, Multi-Kills, First Kills) und ein Tipp fürs nächste Match
- „Als Bild kopieren“ zum Teilen, z. B. in Discord

**Overlay**
- Kleines Fenster, das im Vordergrund bleibt: Map, Siegchance und beide Teams mit Rang, Party und der wichtigsten Scouting-Markierung. Öffnen über den Knopf neben dem Zahnrad oder in den Einstellungen.
- Über dem Spiel sichtbar, wenn Valorant im Modus „Vollbild im Fenster“ läuft; im exklusiven Vollbild blendet Windows es aus

**Agentenauswahl und Tagesbilanz**
- In der Agentenauswahl: deine eigene Siegquote, K/D und Spielezahl je Agent auf dieser Map; schon gewählte Agenten sind ausgegraut
- Im Menü: Siege, Niederlagen, RR, K/D und ACS von heute im Vergleich zu deinem Schnitt. Zeigen deine Daten deutlich, dass du nach zwei Niederlagen am Stück schlechter spielst, schlägt ValoScope eine Pause vor.

**Siegchance** (im laufenden Match)
- Geschätzte Siegwahrscheinlichkeit für dein Team gegen den Gegner aus Ø-Rang, Momentum (Siege in den letzten 5 Matches jedes Spielers, Niederlagenserien zählen extra), Siegquote im Act und Form aus dem Scouting (K/D im Vergleich zur eigenen Lobby)
- Jeder Faktor steht mit seinem Einfluss in Prozentpunkten daneben. Bewusst zurückhaltend (20–80 %), weil ein einzelnes Match viel Zufall hat.
- ValoScope speichert die Siegchance jedes Matches und vergleicht sie später mit dem Ergebnis (Statistik → Siegchance): wie oft der Favorit gewann, ob z. B. „60 %“ wirklich etwa 60 % Siege bedeutet und welche Faktoren richtig lagen. In den Einstellungen ausblendbar.

**Gegner- und Team-Scouting** (optional, in den Einstellungen einschalten)
- Lädt im laufenden Match die letzten Matches jedes Gegners (3–10, einstellbar) und vergleicht ihn mit allen anderen Spielern aus diesen Matches, also ungefähr auf seinem Rang
- Zeigt nur deutliche Auffälligkeiten als kleine Markierungen unter dem Namen: Schwächen (grün, z. B. „stirbt oft als Erster“, „verliert Nahkämpfe“, „selten auf diesem Agenten“), Stärken (rot, z. B. Entry, hohe Kopftreffer-Quote, Operator) und Spielweise (früh aktiv, spät/Lurker) – jeweils mit Zahlen und einem Tipp
- Team-Fazit über der Gegner-Tabelle und im Spieler-Fenster seine Kills und Tode auf der aktuellen Map
- Auch das eigene Team lässt sich scouten (eigener Schalter), schon in der Agentenauswahl: Stärken, auf die ihr setzen könnt (grün), und Schwachstellen, die ihr abdecken solltet (orange), mit Team-Fazit
- Das Gegner-Scouting startet erst im laufenden Spiel (in der Agentenauswahl sind die Gegner noch nicht bekannt) und braucht etwa eine Minute. Spieler im Streamer-Modus werden nicht analysiert.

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
- Liest die Replays (`.vrf`), die du in Valorant unter Karriere → Match herunterlädst. Standardordner: `%LOCALAPPDATA%\VALORANT\Saved\Demos`, in den Einstellungen änderbar. Neue Dateien werden von selbst erkannt, auch wenn die Seite zu ist, und im Match pausiert die Auswertung. Jede Datei wird einmal im Hintergrund ausgewertet (ein paar Sekunden) und gecacht.
- Verknüpfung mit dem Match über die Match-ID im Replay-Kopf, also auch für Replays, die du erst Tage später lädst
- Erkennt jede Fähigkeit mit Zeitpunkt, Position und Standzeit, auch Setups aus der Kaufphase. Die Zuordnung der Spielobjekte ist für über 20 Agenten an echten Replays geprüft; angezeigt werden die echten Fähigkeitsnamen aus den Spieldaten. Wo das Replay nur den Wurfort kennt (z. B. Flashes, Drohnen), steht das im Tooltip: Smokes, Wände, Flashes und Concussions, Aufklärung, Mollys, Fallen, Heilung, Ultimates. Der Werfer wird über sein Fähigkeiten-Objekt bestimmt, das funktioniert auch bei Spiegel-Picks (z. B. Miks in beiden Teams).
- Smokes werden mit den Spielerpositionen aus jedem Kill der Riot-Matchdaten bewertet: zwischen den Teams, zu nah am eigenen Team (gibt dem Gegner Raum) oder tief beim Gegner; geblockte Sichtlinien, Kills und Tode durch den Smoke, gewonnene Duelle in seiner Nähe, Timing gegenüber dem ersten Kill der Runde, Post-Plant
- Smokes in Durchgängen: ValoScope misst die Wände anhand der Minimap und prüft, ob die Smoke auf deiner Seite bündig mit den Kanten abschließt. Ragt sie heraus, kann sich der Gegner im Rauch bewegen und aus verschiedenen Winkeln kommen; die Karte zeigt dann gestrichelt die bessere Lage. Offene Flächen und unklare Fälle werden nicht bewertet.
- Wächter (Killjoy, Cypher, Chamber, Vyse): prüft, ob deine Fallen ausgelöst haben, bevor du gestorben bist, denn mit dir schalten sich deine Geräte ab, und ob im Angriff eine Falle die Flanke gesichert hat
- Weitere Hinweise: Smokes, die kurz vor dem Kampf verschwinden, Fallen oder Aufklärung jede Runde an derselben Stelle, ungenutzte Wiederaufladung und Rat passend zum Agenten. Jede Blitz-, Betäubungs- und Aufklärungsfähigkeit hat ihr eigenes Zeitfenster.
- Flash, Concuss, Aufklärung, Fallen und Schaden: Hat dein Team kurz danach in der Nähe einen Kill gemacht?
- Die Seite passt sich an den Agenten an: Smoke-Auswertung nur bei Agenten mit Smokes, sonst die Wirkung von Flashes, Aufklärung, Fallen und Schaden
- Filter pro Fähigkeitsart auf der Karte (Shift-Klick: nur diese Art). Stolperdrähte erscheinen als Linie zwischen ihren Ankern.
- Taktikkarte pro Match mit Rundenfilter: alle Smokes in echter Größe, deine farbig nach Bewertung, Kills mit Schusslinien, optional die Utility der Gegner. Dazu ein Runden-Zeitstrahl mit Standzeit jeder Smoke.
- Hinweise wie im Coach, pro Agent. Ist ein einzelnes Match gewählt, gelten Kennzahlen und Hinweise nur für dieses Match.
- Test ohne App: `python -m valoscope.utility <datei.vrf>` zeigt, was im Replay erkannt wurde

**Fragen** (Coach → Fragen)
- Tipp eine Frage ein, zum Beispiel „Warum verliere ich auf Haven?“ oder „Mit wem gewinne ich am meisten?“, und du bekommst eine Antwort, die aus deinen gespeicherten Matches berechnet ist. Ohne KI, und deine Frage verlässt deinen PC nicht.
- 22 Themen: Maps, Agenten, Aim, Tode, gegnerische Agenten, Waffen, Seiten, Clutches, Rang, Mitspieler, Entwicklung, Tipps und mehr. Eine Map, ein Agent, eine Waffe, eine Seite oder „letzte 20 Matches“ in der Frage wirkt als Filter.
- Kleine Tippfehler werden toleriert. Die Antwort zeigt immer, wie die Frage verstanden wurde, und bietet andere Deutungen an; bei unklaren Fragen wird nachgefragt statt geraten.

**Coach** (Hinweise pro Agent)
- Wähle einen deiner Agenten und sieh, was deine Daten auf ihm aussagen: Stärken, Schwächen und Auffälligkeiten als konkrete Hinweise
- Verglichen wird mit anderen Spielern desselben Agenten in deinen eigenen Lobbys, also ungefähr auf deinem Rang. Gibt es zu wenige davon, mit dir selbst auf anderen Agenten.
- Rollenspezifisch: Eröffnungsduelle bei Duellanten, frühe Tode bei Controllern und Wächtern, Assists bei Initiatoren
- Außerdem: Fähigkeiten-Nutzung, Ultimates, Trades, Todeszeitpunkt, Distanz, Operator-Tode, Angriff gegen Verteidigung, beste und schlechteste Map, Formverlauf

**Eigene Statistiken** (dauerhaft in SQLite gespeichert)
- K/D, ACS, ADR, Headshot-%, KAST, First Kills und Deaths, Multi-Kills
- RR-Verlauf als Diagramm mit Rang-Stufen, für den aktuellen Act oder insgesamt, mit hervorgehobenen Sieges- und Niederlagenserien sowie RR-Änderung, bestem Stand und längster Serie darüber
- Auswertung nach Map und nach Agent, Serie der letzten 20 Matches
- **Entwicklung & Aufgaben:** Grafiken zu HS-Quote, K/D, ACS, ADR, KAST und First-Death-Quote je Match, mit Schnitt über 5 Matches und dem Schnitt deiner Lobbys als Vergleich. Daraus leitet ValoScope bis zu drei Aufgaben für deine nächsten 5 vollen Matches ab (z. B. „Mehr Kopftreffer: deine Lobbys liegen bei 25 %, du bei 18 %, Ziel 22,5 %“) und rechnet danach ab, ob du sie geschafft hast. Die laufenden Aufgaben stehen auch im Live-Match und im Overlay. Die Ziele fordern nie mehr, als du in guten Phasen schon schaffst (bei Schwächen plus einen kleinen Schritt), werden nach einer nicht geschafften Aufgabe kleiner und enden an einer festen Grenze, z. B. 35 % Headshots. Ab da geht es darum, das Niveau zu halten.
- Angriff und Verteidigung werden getrennt bewertet: Hinweise nennen die Seite und nutzen deren Zahlen. Neu: unnötige Vorstöße als Verteidiger (Tode vor dem Plant in der Hälfte der Angreifer, berechnet aus den Laufwegen auf der Map; nicht auf Fracture) und zu viel Risiko nach dem Plant im Angriff. Tode und Utility lassen sich nach Seite filtern.
- Overrotating: Runden, in denen du zuerst am später gepflanzten Spot standest, beim Plant aber schon weg warst. Hinweise zu Vorstößen, Risiko nach dem Plant und Rotationen nennen die letzten Runden zum Nachschauen im Replay.
- Alles steht auf einer Seite: oben die Aufgaben, dann die Hinweise je Agent, darunter deine Entwicklung.
- **Match abspielen:** spielt jede Runde als 2D-Ansicht von oben auf der Minimap ab, mit Kills, Plant, Defuse und Zeitleiste. Das geht mit jedem gespeicherten Match; hast du das Replay in Valorant heruntergeladen, siehst du auch Smokes und Fähigkeiten. Positionen liefert Riot nur bei Kills, Plant und Defuse (ein heruntergeladenes Replay ergänzt die Stellen, an denen Fähigkeiten geworfen wurden), dazwischen bleiben die Punkte blass an der letzten bekannten Stelle. Die im Replay von Riot verschleierten Laufwege entschlüsselt ValoScope nicht.
- **Clutches:** Runden, in denen du als Letzter deines Teams übrig warst, erreicht und gewonnen, aufgeteilt nach 1v1 bis 1v5. Die Match-Details zeigen sie für alle Spieler, der Rückblick nennt gewonnene Clutches. Gewonnen heißt: Dein Team hat die Runde geholt, auch durch Defuse, Spike oder Zeit.
- **Ruhmeshalle:** deine besten Einzelwerte aus vollen Matches, auch Niederlagen (ein Team hat 13 Runden geholt, Overtime inklusive) – höchste K/D, meiste Kills, höchster ACS, ADR, HS-Quote und KAST, meiste First Kills, Assists, Multi-Kills und Aces, wenigste Tode – jeweils mit Datum, Map und Agent. Bei Gleichstand, z. B. gleich vielen Aces, gewinnt das Match mit weniger Runden. „Du“ zeigt nur deinen besten Wert; „Mit Mates“ bezieht Freunde aus deiner Party mit ein, Top 3 je Kategorie, jeder Account höchstens ein Platz. Der Rückblick zeigt, welche Plätze ein Match erreicht hat.
- Winrate zusammen mit Party-Mitgliedern
- Match-Liste mit komplettem Scoreboard und Runden-Verlauf je Match
- Filter nach Modus (Competitive, Unrated …) und Anzahl der Matches

### Sprachen

Deutsch, Englisch, Französisch und Russisch, umschaltbar über das Zahnrad (Einstellungen → Sprache). Übersetzt werden die Oberfläche, die Coach-Hinweise und die Todesursachen. Rangnamen, Spielmodi sowie Agenten-, Map- und Waffennamen kommen von valorant-api.com in der gewählten Sprache. Auf Deutsch bleiben die Rangnamen englisch, wie in der Community üblich. Zahlen und Datum erscheinen im passenden Format.

- Oberflächen-Texte: `web/i18n.js` (Schlüssel = deutscher Text)
- Backend-Texte: `valoscope/i18n.py`
- `python tools\check_i18n.py` prüft, ob jeder Text in allen Sprachen vorhanden ist.

### Herunterladen

Die fertige `ValoScope.exe` gibt es unter **Releases** auf der GitHub-Seite. Herunterladen, in einen eigenen Ordner legen (z. B. `Dokumente\ValoScope`, nicht `Programme`) und starten. Python ist dafür nicht nötig.

Windows zeigt beim ersten Start eventuell „Der Computer wurde durch Windows geschützt“, weil die Datei nicht signiert ist: „Weitere Informationen“ → „Trotzdem ausführen“. Siehe [Code signing policy](CODE_SIGNING_POLICY.md).

**Updates:** ValoScope fragt beim Start und im Betrieb alle 30 Minuten bei GitHub nach einer neuen Version (in den Einstellungen abschaltbar). Gibt es eine, öffnet sich ein Fenster mit den Änderungen, aber nie während Agentenauswahl oder Match. „Später“ schließt es, der Hinweis oben rechts holt es zurück, „Jetzt aktualisieren“ lädt die neue exe, prüft ihre SHA-256-Prüfsumme und tauscht sie aus. Deine Daten in `%APPDATA%\ValoScope` bleiben erhalten. Abschaltbar in den Einstellungen.

### Aus dem Quellcode starten (Windows)

1. Python 3.10 oder neuer installieren und dabei „Add to PATH“ anhaken.
2. `INSTALL.bat` doppelklicken.
3. `START.bat` startet die App. Valorant darf schon laufen oder später gestartet werden.
4. `START_DEMO.bat` startet die App mit Beispieldaten, ganz ohne Valorant.

Optional: `BUILD_EXE.bat` baut eine einzelne `dist\ValoScope.exe` mit ValoScope-Logo und prüft am Ende selbst, ob das Logo eingebettet ist ([OK]/[FEHLER]). Das Logo liegt in `assets\` und kann mit `python tools\make_icon.py` neu erzeugt werden (benötigt `pip install cairocffi pillow`).

Weitere Startoptionen:
- `python main.py --browser` öffnet die App im Browser statt in einem eigenen Fenster.
- `python main.py --port 8800` legt einen festen Port fest.

### Daten

Alles liegt unter `%APPDATA%\ValoScope\`:
- `valoscope.sqlite`: deine Matches, RR-Verlauf und Begegnungen. Die Match-Details werden komplett gespeichert, spätere Auswertungen brauchen also keine neuen Anfragen.
- `config.json`: Einstellungen (Sprache, Skin-Waffe, wie viele Daten live geladen werden)
- `valoscope.log`: Log zur Fehlersuche
- `cache\`: Agenten, Maps, Skins und Ränge von valorant-api.com (alle 3 Tage aktualisiert), `cache\img\` enthält die Rang-, Agenten- und Skin-Bilder

Nach jedem Match fragt die App sofort und dann alle paar Sekunden nach, bis Riot die Daten bereitstellt. Rückblick, Statistik und Analyse aktualisieren sich danach von selbst, das RR folgt, sobald es da ist. Riot liefert nur eine begrenzte Historie. Je länger ValoScope läuft, desto vollständiger wird deine Datenbank.

### Wie es funktioniert

ValoScope besteht aus einem Python-Backend und einer Weboberfläche. Beides läuft lokal und wird zu einer einzigen `.exe` gepackt.

**Sprachen und Bibliotheken**
- **Python 3.12** für das Backend, mit `requests` (HTTP), `pywebview` (App-Fenster) und `pyooz` (Oodle-Entpacker für Replays)
- **JavaScript, HTML und CSS** ohne Framework für die Oberfläche; Diagramme und Karten werden direkt als SVG gezeichnet
- **SQLite** als lokale Datenbank
- Oberfläche auf Deutsch, Englisch, Französisch und Russisch

**Verbindungen**

```
Riot Client (lokal) ──┐
Riot-Spielserver ─────┼──► Python-Backend ──► SQLite (%APPDATA%\ValoScope)
valorant-api.com ─────┤          │
GitHub (Updates) ─────┘          ▼
                      HTTP-Server auf 127.0.0.1
                                 │
                                 ▼
                App-Fenster (pywebview / WebView2)
```

- Aus der Lockfile des laufenden Riot Clients holt sich ValoScope eine lokale Anmeldung und fragt damit Riots Spielserver ab (Rang, Match-Historie, Live-Match, Partys).
- Ein kleiner HTTP-Server liefert die Oberfläche und eine JSON-API aus. Er lauscht nur auf `127.0.0.1`, nimmt nur Anfragen unter `127.0.0.1`/`localhost` an, und Änderungen brauchen zusätzlich den Header `X-ValoScope`.
- `pywebview` öffnet ein normales Windows-Fenster mit Microsofts WebView2 (Edge-Engine). Das Overlay ist ein zweites Fenster, das im Vordergrund bleibt.
- Kein eigener Server, keine Telemetrie.

**Backend (`valoscope/`)**

| Datei | Inhalt |
|---|---|
| `riot.py` | Lockfile, Anmeldung, Region, alle Riot-Endpunkte, Rate-Limit |
| `service.py` | Spielstatus, Live-Match, Partys, History-Sync, Statistik-Abfragen |
| `server.py` | Lokaler HTTP-Server und JSON-API |
| `db.py` | SQLite-Schema und Abfragen |
| `content.py` | Agenten, Maps, Ränge und Bilder von valorant-api.com (zwischengespeichert) |
| `analysis.py` | Kennzahlen aus den Match-Details (ADR, ACS, KAST, FK/FD, 3K+) |
| `coach.py` | Agenten-Coach mit regelbasierten Hinweisen |
| `ask.py` | Beantwortet getippte Fragen aus den eigenen Matches, ohne KI (Prüfung: `python tests/ask_cases.py`) |
| `deaths.py` | Todes-Analyse (Kopftreffer, One-Taps, Waffen, Distanz, Positionen) |
| `scout.py` | Scouting: Profil aus den letzten Matches im Vergleich zur Lobby |
| `prediction.py` | Siegchance aus Rang, Momentum, Act-Siegquote und Form |
| `insights.py` | Rückblick nach dem Match, Prüfung der Siegchance, gemeinsame Matches |
| `replay.py`, `ue_replay.py` | Valorant-Replays (`.vrf`): Unreal-Engine-5-Netzwerkstrom, Objekte mit Position |
| `passages.py` | Wände aus der Minimap lesen, Smokes in Durchgängen prüfen |
| `sides.py` | Welche Map-Hälfte wem gehört, Vorstöße als Verteidiger |
| `utility.py` | Utility erkennen, Werfer zuordnen, Smokes und Support bewerten |
| `updater.py` | Update-Prüfung auf GitHub, Prüfsumme, Austausch der Exe |
| `i18n.py` | Übersetzungen der Texte aus dem Backend |
| `mock.py` | Demo-Modus mit simulierten Daten |

**Frontend (`web/`)**: `index.html` (Grundgerüst, Startanimation), `app.js` (alle Seiten, Diagramme, Overlay), `style.css` (Design, Animationen), `i18n.js` (Übersetzungen). Die Oberfläche holt alle Daten per `fetch` von der lokalen API.

**Bau der `.exe`**
- **PyInstaller** packt Python, alle Bibliotheken, den Ordner `web/` und das Icon in eine Datei: `--onefile --noconsole --icon assets/valoscope.ico`.
- Lokal mit `BUILD_EXE.bat` (baut `dist\ValoScope.exe` und die SHA-256-Prüfsumme).
- Automatisch über GitHub Actions: Landet eine neue Versionsnummer in `valoscope/version.py` auf `main`, baut GitHub die Exe unter Windows, prüft die Übersetzungen und legt das Release mit Exe, Prüfsumme und `RELEASE_NOTES.md` an.
- Die Icons erzeugt `tools/make_icon.py` aus den SVG-Vorlagen in `assets/`.
- Die Exe ist nicht signiert, deshalb zeigt Windows beim ersten Start eine SmartScreen-Warnung.

### Neue Version veröffentlichen

1. `__version__` in `valoscope/version.py` erhöhen, z. B. auf `0.4.0`, und die Notizen dazu in `RELEASE_NOTES.md` schreiben (erst Englisch, dann Deutsch).
2. Beides auf `main` pushen. Gibt es für die Version noch kein Release, legt der Workflow Tag und Release selbst an. Ein Push ohne neue Versionsnummer veröffentlicht nichts. Ein Release mit Tag `v0.4.0` von Hand auf GitHub anzulegen geht weiterhin auch.

GitHub Actions (`.github/workflows/release.yml`) prüft, ob Tag und Version zusammenpassen, prüft die Übersetzungen, baut die exe unter Windows, erzeugt `ValoScope.exe.sha256` und veröffentlicht das Release mit automatischen Änderungsnotizen. Die Notizen lassen sich danach auf GitHub bearbeiten; die App zeigt sie im Update-Fenster an.

Versionsnummern: `0.1.1` für Fehlerbehebungen, `0.2.0` für neue Funktionen, `1.0.0` sobald alles stabil läuft. Ändert sich das Datenbank-Schema, kommt in `valoscope/db.py` ein Eintrag in `MIGRATIONS` dazu, damit vorhandene Datenbanken beim Update mitwachsen.

### Lizenz

ValoScope ist freie Software unter der **GNU GPL v3** (siehe `LICENSE`), unter anderem weil der Replay-Entpacker `pyooz` GPL-lizenziert ist. Wer die exe weitergibt, muss auch den Quellcode zugänglich machen – mit dem öffentlichen Repo ist das erfüllt.

ValoScope isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

### Fair Play und Datenschutz

- ValoScope liest **keinen Spielspeicher** und verändert nichts am Spiel. Es nutzt dieselbe lokale API wie vRY. Diese API wird von Riot aber **nicht offiziell unterstützt**. Die Nutzung erfolgt auf eigenes Risiko, und Riot kann die Endpunkte jederzeit ändern.
- Jeder sieht nur sein eigenes Konto: ValoScope nutzt den Riot Client, der auf diesem PC angemeldet ist. Es wird nichts hochgeladen.
- **Streamer-Modus wird respektiert.** Bei Spielern im Incognito-Modus werden kein Name, kein Peak und keine Historie geladen, und sie werden nicht gescoutet. Angezeigt wird nur der aktuelle Rang, wie im Spiel.
- In alten Scoreboards erscheinen Namen nur für dich, deine Party und Spieler, die ValoScope live ohne Streamer-Modus gesehen hat. Alle anderen werden mit ihrem Agenten angezeigt.
- Der Server lauscht nur auf `127.0.0.1` und ist nicht aus dem Netzwerk erreichbar. Anfragen unter einem anderen Namen lehnt er ab, damit Webseiten im Browser ihn nicht auslesen können.
- **Live-Funktionen sind standardmäßig aus und auf eigenes Risiko.** Gegner-Scouting, abgeleitete Gegner-Partys und das Overlay zeigen dir live Infos über andere Spieler. Riots Entwicklerregeln erlauben das Drittanbieter-Tools offiziell nicht; ähnliche Tools wie VRY duldet Riot bisher, eine Garantie gegen eine Sperre gibt es aber nicht. ValoScope lässt dich das einmal bestätigen, bevor du eine davon einschaltest. Statistik, Rückblick, Tode, Utility-Analyse und Coach dienen der Auswertung nach dem Match.
- ValoScope ist bei Riot Games weder registriert noch von Riot genehmigt.

### Datenschutz

- **Kein Server, kein Tracking.** ValoScope hat keinen eigenen Server und sendet keine Nutzungsdaten. Der Entwickler sieht deine Daten nie.
- **Was gespeichert wird:** deine Matches und die der Spieler darin (Riot IDs, Ränge, Statistiken), deine Einstellungen und ein Log, alles nur auf deinem PC unter `%APPDATA%\ValoScope\`.
- **Verbindungen:** der Riot Client und Riots Spielserver (mit deiner eigenen Anmeldung, wie das Spiel selbst), valorant-api.com für Namen und Bilder sowie GitHub für die Update-Prüfung. Diese Dienste sehen wie bei jeder Webseite deine IP-Adresse.
- **Alles löschen:** ValoScope schließen und den Ordner `%APPDATA%\ValoScope\` löschen. Die kopierte Diagnose enthält keine Namen, IDs oder Benutzerpfade.

### Wenn etwas nicht klappt

- **„Kein Lockfile gefunden“**: Der Riot Client läuft nicht.
- **Live-Tabelle bleibt leer**: In `valoscope.log` nachsehen. Nach Valorant-Patches ändert Riot manchmal Felder.
- **Rate-Limit (429)**: In den Einstellungen „Match-Details pro Spieler“ auf 0 oder 1 setzen oder das Gegner-Scouting ausschalten.
- **Fehler melden**: Einstellungen → „Diagnose kopieren“ kopiert Version, Status und die letzten Log-Zeilen ohne Namen, IDs und Benutzerpfade. Einfach ins Issue oder in die Nachricht einfügen.
