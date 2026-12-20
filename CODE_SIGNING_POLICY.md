# Code signing policy

**English** · [Deutsch](#deutsch)

**Status:** ValoScope is applying to the SignPath Foundation open-source program. Until the application is approved, release builds are unsigned. Once approved, Windows releases will use:

> Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

## What is signed
Only `ValoScope.exe` attached to the releases at https://github.com/TeyPay-oss/ValoScope/releases. It is built automatically by GitHub Actions ([`.github/workflows/release.yml`](.github/workflows/release.yml)) on GitHub-hosted Windows runners from the public source in this repository. Nothing built locally or by third parties is signed.

## Team roles
ValoScope is maintained by a single person.

| Role | Member |
|---|---|
| Author (commits without further review) | [TeyPay-oss](https://github.com/TeyPay-oss) |
| Reviewer (reviews contributions such as pull requests) | [TeyPay-oss](https://github.com/TeyPay-oss) |
| Approver (approves every signing request) | [TeyPay-oss](https://github.com/TeyPay-oss) |

All team members use multi-factor authentication for GitHub and SignPath.

## Privacy policy
This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.

To work, ValoScope connects – at the user's request, by starting the app – to the Riot Client running on the same PC and to Riot's game servers (with the user's own login, like the game), to valorant-api.com (names and images of game content) and to GitHub (update check, can be turned off). There is no server of its own and no telemetry. All data stays on the user's PC in `%APPDATA%\ValoScope`. Details: [Privacy in the README](README.md#privacy).

## Uninstalling
ValoScope doesn't install anything. Delete `ValoScope.exe`; to remove all data, delete `%APPDATA%\ValoScope`.

---

## Deutsch

**Status:** ValoScope bewirbt sich beim Open-Source-Programm der SignPath Foundation. Bis zur Zusage sind die Releases nicht signiert. Danach gilt für Windows-Releases:

> Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

**Was signiert wird:** nur `ValoScope.exe` aus den Releases unter https://github.com/TeyPay-oss/ValoScope/releases. Die Datei wird automatisch von GitHub Actions auf Windows-Rechnern von GitHub aus dem öffentlichen Quellcode dieses Repositorys gebaut. Lokal oder von Dritten Gebautes wird nicht signiert.

**Rollen:** ValoScope wird von einer Person gepflegt. [TeyPay-oss](https://github.com/TeyPay-oss) ist Autor, Prüfer und gibt jede Signierung frei. Alle Beteiligten nutzen die Zwei-Faktor-Anmeldung für GitHub und SignPath.

**Datenschutz:** Dieses Programm überträgt keine Informationen an andere vernetzte Systeme, außer wenn der Nutzer das ausdrücklich veranlasst. ValoScope verbindet sich nach dem Start mit dem Riot Client auf demselben PC und Riots Spielservern (mit der eigenen Anmeldung des Nutzers), mit valorant-api.com (Namen und Bilder) und mit GitHub (Update-Prüfung, abschaltbar). Es gibt keinen eigenen Server und keine Telemetrie. Alle Daten bleiben unter `%APPDATA%\ValoScope`. Details: [Datenschutz in der README](README.md#datenschutz).

**Deinstallieren:** ValoScope installiert nichts. `ValoScope.exe` löschen; für alle Daten zusätzlich `%APPDATA%\ValoScope` löschen.
