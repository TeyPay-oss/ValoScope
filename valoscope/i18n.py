"""Übersetzungen für alle Texte, die das Backend erzeugt (Coach, Tode, Status, Modi, Rollen).

Schlüssel ist immer der deutsche Text (mit {platzhaltern}). Fehlt eine Übersetzung,
wird der deutsche Text angezeigt. tools/check_i18n.py prüft die Vollständigkeit.
"""
from __future__ import annotations

LANGS = {"de": "de-DE", "en": "en-US", "fr": "fr-FR", "ru": "ru-RU"}  # UI-Sprache -> valorant-api.com

TR: dict[str, dict[str, str]] = {
    # ------------------------------------------------------------------ Status / Fehler
    "Starte…": {"en": "Starting…", "fr": "Démarrage…", "ru": "Запуск…"},
    "Warte auf Riot Client / Valorant…": {"en": "Waiting for Riot Client / Valorant…", "fr": "En attente du Riot Client / Valorant…",
                                          "ru": "Ожидание Riot Client / Valorant…"},
    "Verbunden": {"en": "Connected", "fr": "Connecté", "ru": "Подключено"},
    "Kein Lockfile gefunden – läuft der Riot Client?": {"en": "No lockfile found – is the Riot Client running?",
                                                        "fr": "Aucun lockfile trouvé – le Riot Client est-il lancé ?",
                                                        "ru": "Lockfile не найден – запущен ли Riot Client?"},
    "Riot Client liefert noch kein Token.": {"en": "Riot Client is not providing a token yet.", "fr": "Le Riot Client ne fournit pas encore de jeton.",
                                             "ru": "Riot Client пока не выдаёт токен."},
    "Nicht verbunden": {"en": "Not connected", "fr": "Non connecté", "ru": "Нет подключения"},
    "Riot Client nicht erreichbar": {"en": "Riot Client not reachable", "fr": "Riot Client injoignable", "ru": "Riot Client недоступен"},
    "Dieser Spieler ist im Streamer-Modus – keine Details.": {"en": "This player is in streamer mode – no details.",
                                                              "fr": "Ce joueur est en mode streamer – pas de détails.",
                                                              "ru": "Этот игрок в режиме стримера – подробностей нет."},
    "Match nicht gefunden": {"en": "Match not found", "fr": "Match introuvable", "ru": "Матч не найден"},
    "Unbekannt": {"en": "Unknown", "fr": "Inconnu", "ru": "Неизвестно"},

    # ------------------------------------------------------------------ Tode
    "Waffe": {"en": "Weapon", "fr": "Arme", "ru": "Оружие"},
    "Fähigkeit": {"en": "Ability", "fr": "Compétence", "ru": "Умение"},
    "Ulti": {"en": "Ult", "fr": "Ulti", "ru": "Ульта"},
    "Passiv": {"en": "Passive", "fr": "Passif", "ru": "Пассивка"},
    "Spike-Explosion": {"en": "Spike detonation", "fr": "Explosion du Spike", "ru": "Взрыв спайка"},
    "Messer": {"en": "Knife", "fr": "Couteau", "ru": "Нож"},
    "unter 5 m": {"en": "under 5 m", "fr": "moins de 5 m", "ru": "до 5 м"},
    "5–10 m": {"en": "5–10 m", "fr": "5–10 m", "ru": "5–10 м"},
    "10–15 m": {"en": "10–15 m", "fr": "10–15 m", "ru": "10–15 м"},
    "15–20 m": {"en": "15–20 m", "fr": "15–20 m", "ru": "15–20 м"},
    "20–30 m": {"en": "20–30 m", "fr": "20–30 m", "ru": "20–30 м"},
    "über 30 m": {"en": "over 30 m", "fr": "plus de 30 m", "ru": "более 30 м"},
    "0–15 s": {"en": "0–15 s", "fr": "0–15 s", "ru": "0–15 с"},
    "15–30 s": {"en": "15–30 s", "fr": "15–30 s", "ru": "15–30 с"},
    "30–45 s": {"en": "30–45 s", "fr": "30–45 s", "ru": "30–45 с"},
    "45–60 s": {"en": "45–60 s", "fr": "45–60 s", "ru": "45–60 с"},
    "60–90 s": {"en": "60–90 s", "fr": "60–90 s", "ru": "60–90 с"},
    "nach 90 s": {"en": "after 90 s", "fr": "après 90 s", "ru": "после 90 с"},

    # ------------------------------------------------------------------ Rollen
    "Duellant": {"en": "Duelist", "fr": "Duelliste", "ru": "Дуэлянт"},
    "Initiator": {"en": "Initiator", "fr": "Initiateur", "ru": "Инициатор"},
    "Controller": {"en": "Controller", "fr": "Contrôleur", "ru": "Контроллер"},
    "Wächter": {"en": "Sentinel", "fr": "Sentinelle", "ru": "Страж"},

    # ------------------------------------------------------------------ Coach: Vergleich
    "andere {agent}-Spieler in deinen Lobbys": {"en": "other {agent} players in your lobbies", "fr": "autres joueurs {agent} dans tes lobbies",
                                                "ru": "другие игроки на {agent} в твоих лобби"},
    "du auf anderen Agenten": {"en": "you on other agents", "fr": "toi sur d'autres agents", "ru": "ты на других агентах"},
    "Headshot-Quote": {"en": "Headshot rate", "fr": "Taux de headshots", "ru": "Доля хедшотов"},
    "Assists pro Runde": {"en": "Assists per round", "fr": "Assists par manche", "ru": "Ассисты за раунд"},
    "First Kills pro Runde": {"en": "First kills per round", "fr": "First kills par manche", "ru": "Первые убийства за раунд"},
    "First Deaths pro Runde": {"en": "First deaths per round", "fr": "First deaths par manche", "ru": "Первые смерти за раунд"},
    "Fähigkeiten pro Runde": {"en": "Abilities per round", "fr": "Compétences par manche", "ru": "Умения за раунд"},
    "Ultimates pro Match": {"en": "Ultimates per match", "fr": "Ultimes par match", "ru": "Ульты за матч"},
    "{name} über dem Vergleich": {"en": "{name} above comparison", "fr": "{name} au-dessus de la comparaison", "ru": "{name} выше сравнения"},
    "{name} unter dem Vergleich": {"en": "{name} below comparison", "fr": "{name} en dessous de la comparaison", "ru": "{name} ниже сравнения"},
    "Du: {me}, Vergleich: {ref}.": {"en": "You: {me}, comparison: {ref}.", "fr": "Toi : {me}, comparaison : {ref}.", "ru": "Ты: {me}, сравнение: {ref}."},

    # ------------------------------------------------------------------ Coach: Rollenfokus
    "Als Duellant ist dein Job, Platz zu schaffen: erste Duelle gewinnen und Lücken für dein Team öffnen.": {
        "en": "As a duelist your job is to create space: win the first duels and open gaps for your team.",
        "fr": "En tant que duelliste, ton rôle est de créer de l'espace : gagner les premiers duels et ouvrir des brèches pour ton équipe.",
        "ru": "Задача дуэлянта – создавать пространство: выигрывать первые дуэли и открывать бреши для команды."},
    "Als Initiator bereitest du Kämpfe vor: Infos sammeln, Gegner flashen oder aufdecken und Kills für dein Team ermöglichen.": {
        "en": "As an initiator you set up fights: gather info, flash or reveal enemies and enable kills for your team.",
        "fr": "En tant qu'initiateur, tu prépares les combats : récolter des infos, aveugler ou révéler les ennemis et offrir des kills à ton équipe.",
        "ru": "Инициатор готовит бои: собирает информацию, ослепляет или подсвечивает врагов и помогает команде делать убийства."},
    "Als Controller steuerst du die Runde mit Smokes: Sicht nehmen, Timings setzen und möglichst lange leben.": {
        "en": "As a controller you shape the round with smokes: cut vision, set timings and stay alive as long as possible.",
        "fr": "En tant que contrôleur, tu diriges la manche avec tes smokes : couper la vision, fixer les timings et survivre le plus longtemps possible.",
        "ru": "Контроллер управляет раундом с помощью дымов: перекрывает обзор, задаёт тайминги и старается дольше оставаться в живых."},
    "Als Wächter sicherst du Bereiche und die Flanke ab: Fallen stellen, Infos geben und nicht früh sterben.": {
        "en": "As a sentinel you lock down areas and the flank: place traps, give info and don't die early.",
        "fr": "En tant que sentinelle, tu verrouilles des zones et le flanc : poser des pièges, donner des infos et ne pas mourir tôt.",
        "ru": "Страж держит зоны и фланг: ставит ловушки, даёт информацию и не умирает рано."},

    # ------------------------------------------------------------------ Coach: Hinweise
    "Deine Eröffnungsduelle gehen eher verloren": {"en": "You tend to lose your opening duels", "fr": "Tu perds plutôt tes duels d'ouverture",
                                                  "ru": "Ты чаще проигрываешь стартовые дуэли"},
    "Du hattest {fk} First Kills, bist aber {fd}× als Erster gestorben. Als Duellant ist das der wichtigste Hebel. Geh mit deiner Movement-Fähigkeit oder einer Flash rein statt trocken zu peeken, und sorg dafür, dass ein Mitspieler nah genug zum Traden ist.": {
        "en": "You had {fk} first kills but died first {fd} times. As a duelist this is your most important lever. Go in with your movement ability or a flash instead of dry peeking, and make sure a teammate is close enough to trade.",
        "fr": "Tu as fait {fk} first kills mais tu es mort en premier {fd} fois. En duelliste, c'est ton levier principal. Entre avec ta compétence de mobilité ou une flash au lieu de peek à sec, et assure-toi qu'un coéquipier soit assez proche pour trade.",
        "ru": "У тебя {fk} первых убийств, но первым ты умирал {fd} раз. Для дуэлянта это главный рычаг. Заходи с умением на передвижение или флешкой, а не «на сухую», и следи, чтобы рядом был тиммейт для размена."},
    "Du gewinnst deine Eröffnungsduelle": {"en": "You win your opening duels", "fr": "Tu gagnes tes duels d'ouverture", "ru": "Ты выигрываешь стартовые дуэли"},
    "{fk} First Kills stehen {fd} First Deaths gegenüber. Das ist genau, was ein Duellant liefern soll. Du kannst diese Stärke nutzen, indem du öfter den ersten Kontakt suchst.": {
        "en": "{fk} first kills against {fd} first deaths. That's exactly what a duelist should deliver. Use this strength by looking for first contact more often.",
        "fr": "{fk} first kills contre {fd} first deaths. C'est exactement ce qu'on attend d'un duelliste. Profite de cette force en cherchant plus souvent le premier contact.",
        "ru": "{fk} первых убийств против {fd} первых смертей. Именно этого ждут от дуэлянта. Используй эту силу и чаще ищи первый контакт."},
    "Als Controller fehlen deinem Team dann die Smokes für den Rest der Runde. Spiel aus sicheren Positionen und lass die Duellanten zuerst rein.": {
        "en": "As a controller, your team then lacks smokes for the rest of the round. Play from safe positions and let the duelists go in first.",
        "fr": "En contrôleur, ton équipe n'a alors plus de smokes pour le reste de la manche. Joue depuis des positions sûres et laisse les duellistes entrer en premier.",
        "ru": "Тогда команде до конца раунда не хватает твоих дымов. Играй с безопасных позиций и пропускай дуэлянтов вперёд."},
    "Als Wächter bist du am wertvollsten, solange du lebst und deine Fallen Infos liefern. Vermeide frühe aggressive Peeks.": {
        "en": "As a sentinel you're most valuable while alive and your traps provide info. Avoid early aggressive peeks.",
        "fr": "En sentinelle, tu es le plus utile tant que tu es en vie et que tes pièges donnent des infos. Évite les peeks agressifs en début de manche.",
        "ru": "Страж ценнее всего, пока жив и его ловушки дают информацию. Избегай ранних агрессивных пиков."},
    "Du stirbst oft als Erster der Runde": {"en": "You often die first in the round", "fr": "Tu meurs souvent en premier dans la manche",
                                            "ru": "Ты часто умираешь первым в раунде"},
    "Mit {me} First Deaths pro Runde liegst du über dem Vergleich ({ref}).": {
        "en": "With {me} first deaths per round you're above the comparison ({ref}).",
        "fr": "Avec {me} first deaths par manche, tu es au-dessus de la comparaison ({ref}).",
        "ru": "{me} первых смертей за раунд – выше сравнения ({ref})."},
    "Wenig Assists für einen Initiator": {"en": "Few assists for an initiator", "fr": "Peu d'assists pour un initiateur", "ru": "Мало ассистов для инициатора"},
    "Du kommst auf {me} Assists pro Runde, der Vergleich auf {ref}. Initiatoren sollen Kills vorbereiten. Setz Flashes und Aufklärung kurz bevor dein Team peekt, nicht danach.": {
        "en": "You get {me} assists per round, the comparison {ref}. Initiators should set up kills. Use flashes and recon right before your team peeks, not after.",
        "fr": "Tu fais {me} assists par manche, la comparaison {ref}. Un initiateur doit préparer les kills. Utilise flashs et repérage juste avant que ton équipe peek, pas après.",
        "ru": "У тебя {me} ассистов за раунд, в сравнении – {ref}. Инициатор должен готовить убийства. Используй флешки и разведку прямо перед пиком команды, а не после."},
    "Du bereitest viele Kills vor": {"en": "You set up a lot of kills", "fr": "Tu prépares beaucoup de kills", "ru": "Ты готовишь много убийств"},
    "{me} Assists pro Runde, mehr als der Vergleich ({ref}). Deine Utility kommt beim Team an.": {
        "en": "{me} assists per round, more than the comparison ({ref}). Your utility is paying off for the team.",
        "fr": "{me} assists par manche, plus que la comparaison ({ref}). Tes utilitaires profitent à l'équipe.",
        "ru": "{me} ассистов за раунд, больше сравнения ({ref}). Твоя утилити помогает команде."},
    "Du nutzt deine Fähigkeiten seltener": {"en": "You use your abilities less often", "fr": "Tu utilises moins tes compétences", "ru": "Ты реже используешь умения"},
    "{me} Fähigkeiten pro Runde gegenüber {ref}. Ungenutzte Utility ist verschenkter Vorteil. Kauf sie jede Runde voll und überleg dir vor dem Peek, welche du einsetzt.": {
        "en": "{me} abilities per round versus {ref}. Unused utility is a wasted advantage. Buy it fully every round and decide before peeking which one you'll use.",
        "fr": "{me} compétences par manche contre {ref}. Un utilitaire inutilisé est un avantage gâché. Achète-les tous à chaque manche et décide avant de peek lequel utiliser.",
        "ru": "{me} умений за раунд против {ref}. Неиспользованная утилити – упущенное преимущество. Покупай её полностью каждый раунд и заранее решай, что применишь перед пиком."},
    "Du setzt viel Utility ein": {"en": "You use a lot of utility", "fr": "Tu utilises beaucoup d'utilitaires", "ru": "Ты активно используешь утилити"},
    "{me} Fähigkeiten pro Runde, mehr als der Vergleich ({ref}).": {
        "en": "{me} abilities per round, more than the comparison ({ref}).", "fr": "{me} compétences par manche, plus que la comparaison ({ref}).",
        "ru": "{me} умений за раунд, больше сравнения ({ref})."},
    "Niedrigere Headshot-Quote": {"en": "Lower headshot rate", "fr": "Taux de headshots plus faible", "ru": "Ниже доля хедшотов"},
    "{me} % deiner Treffer gehen an den Kopf, im Vergleich {ref} %. Achte auf Fadenkreuz-Höhe beim Laufen und darauf, nicht beim Schießen zu laufen.": {
        "en": "{me} % of your hits land on the head, compared to {ref} %. Watch your crosshair height while moving and don't move while shooting.",
        "fr": "{me} % de tes impacts touchent la tête, contre {ref} %. Surveille la hauteur de ton viseur en te déplaçant et ne bouge pas en tirant.",
        "ru": "{me} % твоих попаданий приходятся в голову, в сравнении – {ref} %. Следи за высотой прицела при движении и не двигайся во время стрельбы."},
    "Starkes Aim": {"en": "Strong aim", "fr": "Bonne visée", "ru": "Сильный аим"},
    "Deine Headshot-Quote ({me} %) liegt über dem Vergleich ({ref} %).": {
        "en": "Your headshot rate ({me} %) is above the comparison ({ref} %).", "fr": "Ton taux de headshots ({me} %) dépasse la comparaison ({ref} %).",
        "ru": "Твоя доля хедшотов ({me} %) выше сравнения ({ref} %)."},
    "Deine Tode werden selten getradet": {"en": "Your deaths are rarely traded", "fr": "Tes morts sont rarement tradées", "ru": "Твои смерти редко размениваются"},
    "Nur {p} % deiner Tode rächt ein Mitspieler innerhalb von 5 Sekunden. Du stehst oft allein. Spiel näher an deinem Team oder sag deine Position an, bevor du peekst.": {
        "en": "Only {p} % of your deaths are avenged by a teammate within 5 seconds. You're often on your own. Play closer to your team or call your position before peeking.",
        "fr": "Seulement {p} % de tes morts sont vengées par un coéquipier en moins de 5 secondes. Tu es souvent seul. Joue plus près de ton équipe ou annonce ta position avant de peek.",
        "ru": "Только {p} % твоих смертей тиммейты размениваются в течение 5 секунд. Ты часто один. Играй ближе к команде или сообщай позицию перед пиком."},
    "Viele frühe Tode": {"en": "Many early deaths", "fr": "Beaucoup de morts précoces", "ru": "Много ранних смертей"},
    "{p} % deiner Tode passieren in den ersten 20 Sekunden der Runde.": {
        "en": "{p} % of your deaths happen in the first 20 seconds of the round.", "fr": "{p} % de tes morts surviennent dans les 20 premières secondes de la manche.",
        "ru": "{p} % твоих смертей происходят в первые 20 секунд раунда."},
    "Für einen Duellanten ist das teilweise normal, aber nur mit Utility davor.": {
        "en": "That's partly normal for a duelist, but only with utility first.", "fr": "C'est en partie normal pour un duelliste, mais seulement avec des utilitaires avant.",
        "ru": "Для дуэлянта это отчасти нормально, но только если перед этим использована утилити."},
    "Das kostet dein Team früh einen Spieler. Prüf, ob du zu früh in offene Winkel läufst.": {
        "en": "That costs your team a player early. Check whether you're running into open angles too soon.",
        "fr": "Ton équipe perd ainsi un joueur tôt. Vérifie si tu ne cours pas trop tôt dans des angles ouverts.",
        "ru": "Так команда рано теряет игрока. Проверь, не выбегаешь ли ты слишком рано на открытые углы."},
    "Du verlierst viele Duelle auf Distanz": {"en": "You lose many long-range duels", "fr": "Tu perds beaucoup de duels à distance", "ru": "Ты проигрываешь много дальних дуэлей"},
    "{p} % deiner Waffen-Tode passieren über 25 m. Lange Winkel lieber mit Utility nehmen oder Engagements auf kürzere Distanz erzwingen.": {
        "en": "{p} % of your weapon deaths happen beyond 25 m. Take long angles with utility or force fights at shorter range.",
        "fr": "{p} % de tes morts par arme ont lieu au-delà de 25 m. Prends les angles longs avec des utilitaires ou force des combats à plus courte distance.",
        "ru": "{p} % смертей от оружия происходят дальше 25 м. Бери дальние углы с утилити или навязывай бой на короткой дистанции."},
    "Der Operator erwischt dich oft": {"en": "The Operator gets you often", "fr": "L'Operator t'a souvent", "ru": "Тебя часто снимает Оператор"},
    "{n} deiner {total} Tode kamen vom Operator. Peek bekannte Op-Winkel nicht trocken, sondern mit Smoke, Flash oder Jiggle-Peek.": {
        "en": "{n} of your {total} deaths came from the Operator. Don't dry peek known Op angles – use a smoke, flash or jiggle peek.",
        "fr": "{n} de tes {total} morts viennent de l'Operator. Ne peek pas à sec les angles d'Op connus : utilise smoke, flash ou jiggle peek.",
        "ru": "{n} из {total} смертей – от Оператора. Не выглядывай «на сухую» на известные углы снайпера: используй дым, флешку или джигл-пик."},
    "Deutlich stärker im Angriff": {"en": "Much stronger on attack", "fr": "Nettement plus fort en attaque", "ru": "Заметно сильнее в атаке"},
    "Deutlich stärker in der Verteidigung": {"en": "Much stronger on defense", "fr": "Nettement plus fort en défense", "ru": "Заметно сильнее в защите"},
    "K/D im Angriff {a}, in der Verteidigung {d}.": {"en": "K/D on attack {a}, on defense {d}.", "fr": "K/D en attaque {a}, en défense {d}.",
                                                     "ru": "K/D в атаке {a}, в защите {d}."},
    "Schau dir deine Verteidigungsrunden im Bereich „Tode“ an. Oft sind es dieselben Positionen, an denen es schiefgeht.": {
        "en": "Look at your defense rounds in the “Deaths” section. It's often the same positions where things go wrong.",
        "fr": "Regarde tes manches en défense dans la section « Morts ». Ce sont souvent les mêmes positions qui posent problème.",
        "ru": "Посмотри свои раунды в защите в разделе «Смерти». Часто проблемы возникают на одних и тех же позициях."},
    "Schau dir deine Angriffsrunden im Bereich „Tode“ an. Oft sind es dieselben Positionen, an denen es schiefgeht.": {
        "en": "Look at your attack rounds in the “Deaths” section. It's often the same positions where things go wrong.",
        "fr": "Regarde tes manches en attaque dans la section « Morts ». Ce sont souvent les mêmes positions qui posent problème.",
        "ru": "Посмотри свои раунды в атаке в разделе «Смерти». Часто проблемы возникают на одних и тех же позициях."},
    "{agent} läuft auf {best} viel besser als auf {worst}": {
        "en": "{agent} goes much better on {best} than on {worst}", "fr": "{agent} marche beaucoup mieux sur {best} que sur {worst}",
        "ru": "{agent} идёт на {best} гораздо лучше, чем на {worst}"},
    "{bwr} % Siege auf {best} ({bn} Spiele), {wwr} % auf {worst} ({wn} Spiele). Eventuell passt auf {worst} ein anderer Agent besser.": {
        "en": "{bwr} % wins on {best} ({bn} games), {wwr} % on {worst} ({wn} games). Another agent might suit {worst} better.",
        "fr": "{bwr} % de victoires sur {best} ({bn} parties), {wwr} % sur {worst} ({wn} parties). Un autre agent conviendrait peut-être mieux sur {worst}.",
        "ru": "{bwr} % побед на {best} ({bn} игр), {wwr} % на {worst} ({wn} игр). Возможно, на {worst} лучше подойдёт другой агент."},
    "Du wirst besser auf diesem Agenten": {"en": "You're improving on this agent", "fr": "Tu progresses sur cet agent", "ru": "Ты прогрессируешь на этом агенте"},
    "Dein ACS ist von Ø {old} in den älteren auf Ø {new} in den neueren Matches gestiegen.": {
        "en": "Your ACS went up from avg {old} in older matches to avg {new} in newer ones.",
        "fr": "Ton ACS est passé d'une moyenne de {old} dans les anciens matchs à {new} dans les plus récents.",
        "ru": "Твой ACS вырос с {old} в среднем в старых матчах до {new} в новых."},
    "Deine Form auf diesem Agenten sinkt": {"en": "Your form on this agent is dropping", "fr": "Ta forme sur cet agent baisse", "ru": "Твоя форма на этом агенте падает"},
    "Ø {old} ACS in den älteren, Ø {new} in den neueren Matches. Vielleicht hilft eine kurze Pause vom Agenten oder ein Blick auf die letzten Runden im Bereich „Tode“.": {
        "en": "Avg {old} ACS in older, avg {new} in newer matches. A short break from the agent or a look at your recent rounds in the “Deaths” section might help.",
        "fr": "{old} ACS en moyenne dans les anciens matchs, {new} dans les récents. Une petite pause sur cet agent ou un coup d'œil à tes dernières manches dans « Morts » pourrait aider.",
        "ru": "В среднем {old} ACS в старых матчах и {new} в новых. Может помочь короткий перерыв от агента или разбор последних раундов в разделе «Смерти»."},
    "Erst {n} Matches auf {agent}. Die Hinweise sind noch wenig belastbar.": {
        "en": "Only {n} matches on {agent}. The tips aren't very reliable yet.", "fr": "Seulement {n} matchs sur {agent}. Les conseils sont encore peu fiables.",
        "ru": "Пока только {n} матчей на {agent}. Советы ещё не очень надёжны."},
    "Zu wenige andere {agent}-Spieler in deinen Lobbys ({n}). Verglichen wird deshalb mit dir auf anderen Agenten.": {
        "en": "Too few other {agent} players in your lobbies ({n}). So you're compared with yourself on other agents.",
        "fr": "Trop peu d'autres joueurs {agent} dans tes lobbies ({n}). La comparaison se fait donc avec toi sur d'autres agents.",
        "ru": "Слишком мало других игроков на {agent} в твоих лобби ({n}). Поэтому сравнение идёт с тобой на других агентах."},
    # ------------------------------------------------------------------ Utility (Replays)
    'Smokes': {'en': 'Smokes', 'fr': 'Smokes', 'ru': 'Смоки'},
    'Wände': {'en': 'Walls', 'fr': 'Murs', 'ru': 'Стены'},
    'Flash / Concuss': {'en': 'Flash / concuss', 'fr': 'Flash / étourdissement', 'ru': 'Флеш / оглушение'},
    'Aufklärung': {'en': 'Recon', 'fr': 'Reconnaissance', 'ru': 'Разведка'},
    'Schaden': {'en': 'Damage', 'fr': 'Dégâts', 'ru': 'Урон'},
    'Verlangsamung': {'en': 'Slow', 'fr': 'Ralentissement', 'ru': 'Замедление'},
    'Heilung': {'en': 'Healing', 'fr': 'Soin', 'ru': 'Лечение'},
    'Fallen': {'en': 'Traps', 'fr': 'Pièges', 'ru': 'Ловушки'},
    'Bewegung': {'en': 'Movement', 'fr': 'Mobilité', 'ru': 'Перемещение'},
    'Ultimate': {'en': 'Ultimate', 'fr': 'Ultime', 'ru': 'Ульта'},
    'Sonstiges': {'en': 'Other', 'fr': 'Autre', 'ru': 'Прочее'},
    'Smokes zu nah am eigenen Team': {'en': 'Smokes too close to your own team', 'fr': 'Smokes trop près de ton équipe', 'ru': 'Смоки слишком близко к своей команде'},
    '{p} % deiner Smokes mit Gegnerkontakt lagen näher an deinem Team als am Gegner. So kann der Gegner bis an den Smoke vorrücken und bekommt Raum geschenkt – setz sie weiter in Richtung der gegnerischen Positionen.': {'en': '{p}% of your smokes with enemy contact were closer to your team than to the enemy. That lets the enemy walk right up to the smoke and hands them space – place them further toward the enemy positions.', 'fr': "{p} % de tes smokes avec contact adverse étaient plus près de ton équipe que de l'adversaire. L'adversaire peut avancer jusqu'au smoke et gagne de l'espace – place-les plus vers les positions adverses.", 'ru': '{p}% твоих смоков с контактом были ближе к твоей команде, чем к противнику. Так противник может дойти до смока и получает пространство – ставь их ближе к позициям противника.'},
    'Smokes trennen die Teams sauber': {'en': 'Smokes split the teams cleanly', 'fr': 'Les smokes séparent bien les équipes', 'ru': 'Смоки чётко разделяют команды'},
    '{p} % deiner Smokes lagen zwischen deinem Team und dem Gegner – genau dort nehmen sie Sichtlinien weg.': {'en': '{p}% of your smokes were between your team and the enemy – exactly where they cut sightlines.', 'fr': "{p} % de tes smokes étaient entre ton équipe et l'adversaire – exactement là où ils coupent les lignes de vue.", 'ru': '{p}% твоих смоков стояли между твоей командой и противником – именно там они перекрывают линии обзора.'},
    'Tode durch eigene Smokes': {'en': 'Deaths through your own smokes', 'fr': 'Morts à travers tes propres smokes', 'ru': 'Смерти сквозь свои смоки'},
    '{n}× hat der Gegner einen Mitspieler durch einen deiner aktiven Smokes hindurch getötet. Entweder wird in den Smoke gespielt oder er steht so, dass der Gegner ihn sicher durchschießen kann.': {'en': '{n}× the enemy killed a teammate through one of your active smokes. Either your team is playing into the smoke, or it sits where the enemy can safely spam through it.', 'fr': "{n}× l'adversaire a tué un coéquipier à travers un de tes smokes actifs. Soit ton équipe joue dans le smoke, soit il est placé là où l'adversaire peut tirer à travers sans risque.", 'ru': '{n}× противник убил тиммейта сквозь твой активный смок. Либо команда заходит в смок, либо он стоит так, что противник безопасно простреливает его.'},
    'Kämpfe an deinen Smokes': {'en': 'Fights at your smokes', 'fr': 'Duels près de tes smokes', 'ru': 'Бои у твоих смоков'},
    'Während deine Smokes standen, gingen {w} von {n} Duellen in ihrer Nähe an dein Team ({p} %).': {'en': 'While your smokes were up, your team won {w} of {n} duels near them ({p}%).', 'fr': 'Pendant que tes smokes étaient actifs, ton équipe a gagné {w} duels sur {n} à proximité ({p} %).', 'ru': 'Пока стояли твои смоки, твоя команда выиграла {w} из {n} дуэлей рядом с ними ({p}%).'},
    'Smokes kommen oft zu spät': {'en': 'Smokes often come too late', 'fr': 'Les smokes arrivent souvent trop tard', 'ru': 'Смоки часто ставятся слишком поздно'},
    'In {a} von {b} Runden lag dein erster Smoke erst nach dem ersten Kill der Runde. Smokes wirken am stärksten, bevor das erste Duell fällt.': {'en': "In {a} of {b} rounds your first smoke only came after the round's first kill. Smokes are strongest before the first duel happens.", 'fr': 'Dans {a} manches sur {b}, ton premier smoke est arrivé après le premier kill. Les smokes sont les plus efficaces avant le premier duel.', 'ru': 'В {a} из {b} раундов твой первый смок появился только после первого убийства. Смоки сильнее всего до первой дуэли.'},
    'Viele Smokes ohne Gefecht': {'en': 'Many smokes without a fight', 'fr': 'Beaucoup de smokes sans combat', 'ru': 'Много смоков без боя'},
    'Bei {p} % deiner Smokes gab es in ihrer Standzeit keinen Kill in der Runde. Das kann gewollt sein (Default, Zeit ziehen), oft sind sie aber zu früh weg.': {'en': '{p}% of your smokes saw no kill while they were up. That can be intentional (default, stalling), but often they fade too early.', 'fr': "Pour {p} % de tes smokes, aucun kill n'a eu lieu pendant leur durée. Ça peut être voulu (default, gagner du temps), mais souvent ils disparaissent trop tôt.", 'ru': 'У {p}% твоих смоков за время действия не было ни одного убийства. Это может быть задумано (дефолт, тянуть время), но часто они пропадают слишком рано.'},
    'Smokes im Post-Plant': {'en': 'Post-plant smokes', 'fr': 'Smokes en post-plant', 'ru': 'Смоки после установки'},
    '{n} Smokes hast du nach dem Plant gesetzt – gut, um den Defuse zu verzögern.': {'en': 'You placed {n} smokes after the plant – good for delaying the defuse.', 'fr': 'Tu as posé {n} smokes après le plant – bien pour retarder le désamorçage.', 'ru': 'Ты поставил {n} смоков после установки спайка – хорошо, чтобы задержать дефьюз.'},
    'Flash, Concuss & Aufklärung': {'en': 'Flash, concuss & recon', 'fr': 'Flash, étourdissement et reconnaissance', 'ru': 'Флеш, оглушение и разведка'},
    'Nach {p} % deiner unterstützenden Fähigkeiten hat dein Team kurz danach in der Nähe einen Kill gemacht ({u} von {n}). Spiel sie zusammen mit einem Mitspieler, der direkt nachrückt.': {'en': 'After {p}% of your support abilities your team got a kill nearby shortly after ({u} of {n}). Use them together with a teammate who swings right away.', 'fr': 'Après {p} % de tes compétences de soutien, ton équipe a fait un kill à proximité peu après ({u} sur {n}). Utilise-les avec un coéquipier qui suit immédiatement.', 'ru': 'После {p}% твоих вспомогательных способностей команда вскоре делала убийство рядом ({u} из {n}). Используй их вместе с тиммейтом, который сразу заходит.'},
    'Runden ohne Utility': {'en': 'Rounds without utility', 'fr': 'Manches sans utilitaires', 'ru': 'Раунды без утилиты'},
    'In {n} von {r} Runden ({p} %) hast du keine Fähigkeit eingesetzt.': {'en': 'In {n} of {r} rounds ({p}%) you used no ability.', 'fr': "Dans {n} manches sur {r} ({p} %), tu n'as utilisé aucune compétence.", 'ru': 'В {n} из {r} раундов ({p}%) ты не использовал ни одной способности.'},
    'Median {s} s nach Rundenbeginn': {'en': 'median {s} s into the round', 'fr': 'médiane {s} s après le début', 'ru': 'медиана {s} с от начала раунда'},
    # ------------------------------------------------------------------ Gegner-Scouting
    'Ab {f} m gewinnt er nur {b} % seiner Duelle, unter {c} m {a} %.': {'en': 'From {f} m he wins only {b}% of his duels, under {c} m {a}%.', 'fr': 'À partir de {f} m il ne gagne que {b} % de ses duels, sous {c} m {a} %.', 'ru': 'С {f} м он выигрывает лишь {b}% дуэлей, до {c} м — {a}%.'},
    'Auf Distanz halten und lange Sichtlinien spielen.': {'en': 'Keep your distance and play long sightlines.', 'fr': 'Garde tes distances et joue les longues lignes de vue.', 'ru': 'Держи дистанцию и играй на длинных линиях обзора.'},
    'Auf {a} hat er eine K/D von {x}, sonst {y}.': {'en': 'On {a} his K/D is {x}, otherwise {y}.', 'fr': 'Sur {a} son K/D est de {x}, sinon {y}.', 'ru': 'На {a} его K/D {x}, в остальном {y}.'},
    'Direkte Duelle sind gegen ihn eher fair – Sprays und lange Fights helfen ihm wenig.': {'en': "Straight duels against him are fairly even – sprays and long fights don't help him much.", 'fr': "Les duels directs contre lui sont plutôt équilibrés – les sprays et longs combats l'aident peu.", 'ru': 'Прямые дуэли с ним довольно равны – спреи и долгие перестрелки ему мало помогают.'},
    'Entry': {'en': 'Entry', 'fr': 'Entry', 'ru': 'Энтри'},
    'Flanken und den Rücken absichern, auch spät in der Runde.': {'en': 'Watch flanks and your back, even late in the round.', 'fr': 'Surveille les flancs et tes arrières, même tard dans la manche.', 'ru': 'Следи за флангами и тылом, даже в конце раунда.'},
    'Früh aktiv': {'en': 'Early fighter', 'fr': 'Actif tôt', 'ru': 'Активен рано'},
    'Gute Form': {'en': 'Good form', 'fr': 'Bonne forme', 'ru': 'Хорошая форма'},
    'HS {p} %': {'en': 'HS {p}%', 'fr': 'HS {p} %', 'ru': 'HS {p}%'},
    'Holt oft den ersten Kill': {'en': 'Often gets the first kill', 'fr': 'Fait souvent le premier kill', 'ru': 'Часто делает первое убийство'},
    'In {p} % seiner Runden ist er der erste Tote (Schnitt {b} %).': {'en': "He's the first to die in {p}% of his rounds (average {b}%).", 'fr': 'Il est le premier à mourir dans {p} % de ses manches (moyenne {b} %).', 'ru': 'В {p}% раундов он погибает первым (в среднем {b}%).'},
    'In {p} % seiner Runden macht er den ersten Kill (Schnitt {b} %).': {'en': 'He gets the first kill in {p}% of his rounds (average {b}%).', 'fr': 'Il fait le premier kill dans {p} % de ses manches (moyenne {b} %).', 'ru': 'В {p}% раундов он делает первое убийство (в среднем {b}%).'},
    'K/D {x} in den letzten {n} Matches (Lobby-Schnitt {b}).': {'en': 'K/D {x} in the last {n} matches (lobby average {b}).', 'fr': 'K/D {x} sur les {n} derniers matchs (moyenne du lobby {b}).', 'ru': 'K/D {x} за последние {n} матчей (среднее лобби {b}).'},
    'Lange Sichtlinien nur mit Smoke oder Flash nehmen, nicht trocken peeken.': {'en': 'Only take long sightlines with a smoke or flash, never dry peek.', 'fr': "Ne prends les longues lignes de vue qu'avec smoke ou flash, pas de peek à sec.", 'ru': 'Длинные линии брать только со смоком или флешкой, без сухих пиков.'},
    'Lange, gerade Duelle meiden; mit Utility oder aus unerwarteten Winkeln kommen.': {'en': 'Avoid long straight duels; come with utility or from unexpected angles.', 'fr': 'Évite les longs duels directs ; viens avec des utilitaires ou par des angles inattendus.', 'ru': 'Избегай долгих прямых дуэлей; заходи с утилитой или с неожиданных углов.'},
    'Main {a}': {'en': '{a} main', 'fr': 'Main {a}', 'ru': 'Мейн {a}'},
    'Mehrere Gegner verlieren Nahkämpfe: enge Ecken und Pushes lohnen sich.': {'en': 'Several enemies lose close fights: tight corners and pushes pay off.', 'fr': 'Plusieurs adversaires perdent les combats rapprochés : angles serrés et pushs paient.', 'ru': 'Несколько противников проигрывают ближний бой: тесные углы и пуши окупаются.'},
    'Mehrere späte Spieler/Lurker: Flanken absichern.': {'en': 'Several late players/lurkers: watch the flanks.', 'fr': 'Plusieurs joueurs tardifs/lurkers : surveille les flancs.', 'ru': 'Несколько поздних игроков/луркеров: следи за флангами.'},
    'Mit frühem Druck auf deiner Seite rechnen.': {'en': 'Expect early pressure on your side.', 'fr': 'Attends-toi à une pression tôt de ton côté.', 'ru': 'Жди раннего давления на твоей стороне.'},
    'Nah ranspielen: enge Ecken, Pushes, Duelle auf kurze Distanz.': {'en': 'Play close: tight corners, pushes, short-range duels.', 'fr': 'Joue de près : angles serrés, pushs, duels à courte distance.', 'ru': 'Играй вблизи: тесные углы, пуши, дуэли на короткой дистанции.'},
    'Neu auf {a}': {'en': 'New on {a}', 'fr': 'Nouveau sur {a}', 'ru': 'Новичок на {a}'},
    'Nicht allein trocken peeken, auf Trades spielen.': {'en': "Don't dry peek alone, play for trades.", 'fr': 'Ne peek pas seul à sec, joue les trades.', 'ru': 'Не пикай в одиночку всухую, играй на трейды.'},
    'Nur {p} % seiner Treffer sind Kopftreffer (Schnitt {b} %).': {'en': 'Only {p}% of his hits are headshots (average {b}%).', 'fr': 'Seulement {p} % de ses touches sont à la tête (moyenne {b} %).', 'ru': 'Лишь {p}% его попаданий в голову (в среднем {b}%).'},
    'Operator': {'en': 'Operator', 'fr': 'Operator', 'ru': 'Оператор'},
    'Operator im Gegnerteam: lange Sichtlinien nur mit Utility nehmen.': {'en': 'Operator on the enemy team: only take long sightlines with utility.', 'fr': "Operator chez l'adversaire : ne prends les longues lignes qu'avec des utilitaires.", 'ru': 'У противника оператор: длинные линии брать только с утилитой.'},
    'Schwach nah': {'en': 'Weak close', 'fr': 'Faible de près', 'ru': 'Слаб вблизи'},
    'Schwach weit': {'en': 'Weak at range', 'fr': 'Faible de loin', 'ru': 'Слаб на дистанции'},
    'Schwache Form': {'en': 'Poor form', 'fr': 'Mauvaise forme', 'ru': 'Плохая форма'},
    'Sehr hohe Kopftreffer-Quote': {'en': 'Very high headshot rate', 'fr': 'Taux de headshot très élevé', 'ru': 'Очень высокий процент хедшотов'},
    'Selten auf diesem Agenten': {'en': 'Rarely plays this agent', 'fr': 'Joue rarement cet agent', 'ru': 'Редко играет этого агента'},
    'Spielt spät': {'en': 'Plays late', 'fr': 'Joue tard', 'ru': 'Играет поздно'},
    'Spielt viel Operator': {'en': 'Plays a lot of Operator', 'fr': "Joue beaucoup l'Operator", 'ru': 'Часто играет с оператором'},
    'Spät / Lurk': {'en': 'Late / lurk', 'fr': 'Tardif / lurk', 'ru': 'Поздно / лурк'},
    'Stark auf diesem Agenten': {'en': 'Strong on this agent', 'fr': 'Fort sur cet agent', 'ru': 'Силён на этом агенте'},
    'Starke Form': {'en': 'Strong form', 'fr': 'Bonne forme', 'ru': 'Сильная форма'},
    'Stirbt oft als Erster': {'en': 'Often dies first', 'fr': 'Meurt souvent en premier', 'ru': 'Часто погибает первым'},
    'Stirbt zuerst': {'en': 'Dies first', 'fr': 'Meurt en premier', 'ru': 'Погибает первым'},
    'Sucht früh den Kampf': {'en': 'Looks for early fights', 'fr': 'Cherche le combat tôt', 'ru': 'Ищет ранние бои'},
    'Trifft selten den Kopf': {'en': 'Rarely hits the head', 'fr': 'Touche rarement la tête', 'ru': 'Редко попадает в голову'},
    'Unter {c} m gewinnt er {a} % seiner Duelle, ab {f} m {b} %.': {'en': 'Under {c} m he wins {a}% of his duels, from {f} m {b}%.', 'fr': 'Sous {c} m il gagne {a} % de ses duels, à partir de {f} m {b} %.', 'ru': 'До {c} м он выигрывает {a}% дуэлей, с {f} м — {b}%.'},
    'Verliert Nahkämpfe': {'en': 'Loses close fights', 'fr': 'Perd les combats rapprochés', 'ru': 'Проигрывает ближний бой'},
    'Verliert auf Distanz': {'en': 'Loses at range', 'fr': 'Perd à distance', 'ru': 'Проигрывает на дистанции'},
    'Vermutlich nicht sein sicherster Agent.': {'en': 'Probably not his most comfortable agent.', 'fr': 'Probablement pas son agent le plus sûr.', 'ru': 'Вероятно, не самый уверенный его агент.'},
    'Wenig HS': {'en': 'Low HS', 'fr': 'Peu de HS', 'ru': 'Мало HS'},
    'Winkel halten und auf seinen frühen Peek warten.': {'en': 'Hold angles and wait for his early peek.', 'fr': 'Tiens les angles et attends son peek rapide.', 'ru': 'Держи углы и жди его раннего пика.'},
    '{a} hat er in seinen letzten {n} Matches nicht gespielt.': {'en': "He hasn't played {a} in his last {n} matches.", 'fr': "Il n'a pas joué {a} lors de ses {n} derniers matchs.", 'ru': 'Он не играл на {a} в последних {n} матчах.'},
    '{n} Gegner sterben oft als Erste: früh Winkel halten, sie kommen zu dir.': {'en': "{n} enemies often die first: hold angles early, they'll come to you.", 'fr': '{n} adversaires meurent souvent en premier : tiens les angles tôt, ils viendront à toi.', 'ru': '{n} противника часто гибнут первыми: держи углы, они придут сами.'},
    '{n} starke Entry-Spieler: nicht allein peeken, auf Trades spielen.': {'en': "{n} strong entry players: don't peek alone, play for trades.", 'fr': '{n} entry fraggers forts : ne peek pas seul, joue les trades.', 'ru': '{n} сильных энтри-игрока: не пикай в одиночку, играй на трейды.'},
    '{p} % seiner Kills macht er mit dem Operator.': {'en': '{p}% of his kills are with the Operator.', 'fr': "{p} % de ses kills sont faits à l'Operator.", 'ru': '{p}% его убийств — с оператора.'},
    '{p} % seiner Kills und Tode fallen erst nach 60 Sekunden.': {'en': '{p}% of his kills and deaths happen after 60 seconds.', 'fr': '{p} % de ses kills et morts ont lieu après 60 secondes.', 'ru': '{p}% его убийств и смертей — после 60 секунд.'},
    '{p} % seiner Kills und Tode fallen in den ersten 20 Sekunden einer Runde.': {'en': '{p}% of his kills and deaths happen in the first 20 seconds of a round.', 'fr': "{p} % de ses kills et morts ont lieu dans les 20 premières secondes d'une manche.", 'ru': '{p}% его убийств и смертей — в первые 20 секунд раунда.'},
    '{p} % seiner Treffer sind Kopftreffer (Schnitt {b} %).': {'en': '{p}% of his hits are headshots (average {b}%).', 'fr': '{p} % de ses touches sont à la tête (moyenne {b} %).', 'ru': '{p}% его попаданий в голову (в среднем {b}%).'},
    'Bei {p} % deiner Fallen und Kameras fiel in ihrer Nähe ein Gegner – die Positionen passen.': {'en': 'An enemy died near {p}% of your traps and cameras – the positions work.', 'fr': 'Un adversaire est tombé près de {p} % de tes pièges et caméras – les positions fonctionnent.', 'ru': 'Рядом с {p}% твоих ловушек и камер погибал противник – позиции работают.'},
    'Fallen an guten Stellen': {'en': 'Traps in good spots', 'fr': 'Pièges bien placés', 'ru': 'Ловушки в хороших местах'},
    'Fallen bringen wenig': {'en': 'Traps achieve little', 'fr': 'Les pièges servent peu', 'ru': 'Ловушки мало дают'},
    'Flashes und Concussions': {'en': 'Flashes and concussions', 'fr': 'Flashs et étourdissements', 'ru': 'Флешки и оглушения'},
    'Nach {p} % deiner Aufklärung hat dein Team kurz danach in der Nähe einen Kill gemacht ({u} von {n}). Info wirkt am meisten, wenn dein Team sie sofort ausspielt.': {'en': 'After {p}% of your recon your team got a kill nearby shortly after ({u} of {n}). Info is worth most when your team acts on it right away.', 'fr': "Après {p} % de ta reconnaissance, ton équipe a fait un kill à proximité peu après ({u} sur {n}). L'info vaut le plus quand ton équipe l'exploite tout de suite.", 'ru': 'После {p}% твоей разведки команда вскоре делала убийство рядом ({u} из {n}). Инфо ценнее всего, когда команда сразу её использует.'},
    'Nach {p} % deiner Flashes und Concussions hat dein Team innerhalb von 4 Sekunden in der Nähe einen Kill gemacht ({u} von {n}). Wirf sie, wenn ein Mitspieler direkt nachrücken kann – oder peek selbst hinterher.': {'en': 'After {p}% of your flashes and concussions your team got a kill nearby within 4 seconds ({u} of {n}). Throw them when a teammate can swing right away – or peek yourself.', 'fr': 'Après {p} % de tes flashs et étourdissements, ton équipe a fait un kill à proximité dans les 4 secondes ({u} sur {n}). Lance-les quand un coéquipier peut suivre tout de suite – ou peek toi-même.', 'ru': 'После {p}% твоих флешек и оглушений команда в течение 4 секунд делала убийство рядом ({u} из {n}). Кидай их, когда тиммейт может сразу зайти, – или пикай сам.'},
    'Nach {p} % deiner Mollys, Granaten und Pfeile fiel kurz danach in der Nähe ein Gegner.': {'en': 'An enemy died nearby shortly after {p}% of your mollies, grenades and arrows.', 'fr': 'Un adversaire est tombé à proximité peu après {p} % de tes molotovs, grenades et flèches.', 'ru': 'После {p}% твоих молотовых, гранат и стрел рядом вскоре погибал противник.'},
    'Nur bei {p} % deiner Fallen und Kameras fiel während ihrer Standzeit in der Nähe ein Gegner. Wechsle die Positionen – Gegner kennen Standard-Spots schnell.': {'en': 'An enemy died near only {p}% of your traps and cameras while they were up. Change positions – enemies learn standard spots quickly.', 'fr': "Un adversaire n'est tombé près de tes pièges et caméras que dans {p} % des cas. Change de positions – les adversaires apprennent vite les spots classiques.", 'ru': 'Лишь рядом с {p}% твоих ловушек и камер погибал противник. Меняй позиции – стандартные точки быстро выучивают.'},
    'Schadens-Utility sitzt': {'en': 'Damage utility lands', 'fr': 'Utilitaires de dégâts efficaces', 'ru': 'Урон от утилиты работает'},
    # ------------------------------------------------------------------ Team-Scouting & Siegchance
    'Form (K/D zur Lobby)': {'en': 'Form (K/D vs. lobby)', 'fr': 'Forme (K/D vs lobby)', 'ru': 'Форма (K/D к лобби)'},
    'Mehrere Mitspieler verlieren Nahkämpfe: enge Ecken lieber mit Utility nehmen.': {'en': 'Several teammates lose close fights: take tight corners with utility.', 'fr': 'Plusieurs coéquipiers perdent les combats rapprochés : prenez les angles serrés avec des utilitaires.', 'ru': 'Несколько тиммейтов проигрывают ближний бой: тесные углы лучше брать с утилитой.'},
    'Mehrere späte Spieler im Team: einen Lurker einplanen und Infos weitergeben.': {'en': 'Several late players on your team: plan a lurker and share info.', 'fr': "Plusieurs joueurs tardifs dans l'équipe : prévoyez un lurker et partagez les infos.", 'ru': 'Несколько поздних игроков в команде: запланируйте луркера и передавайте инфо.'},
    'Momentum: Siege in den letzten 5 Matches': {'en': 'Momentum: wins in the last 5 matches', 'fr': 'Dynamique : victoires sur les 5 derniers matchs', 'ru': 'Импульс: победы в последних 5 матчах'},
    'Operator im eigenen Team: lange Winkel ihm überlassen, du sicherst nah.': {'en': 'Operator on your team: leave long angles to them, you cover close.', 'fr': 'Operator dans ton équipe : laisse-lui les angles longs, couvre de près.', 'ru': 'Оператор в команде: длинные углы оставь ему, прикрывай ближние.'},
    'Siegquote im Act': {'en': 'Act win rate', 'fr': "Taux de victoire de l'acte", 'ru': 'Винрейт в акте'},
    '{n} Mitspieler sterben oft als Erste: zusammen spielen und Trades bereithalten.': {'en': '{n} teammates often die first: play together and be ready to trade.', 'fr': '{n} coéquipiers meurent souvent en premier : jouez ensemble et soyez prêts à trader.', 'ru': '{n} тиммейта часто гибнут первыми: играйте вместе и будьте готовы к трейду.'},
    '{n} starke Entry-Spieler im Team: direkt hinterher und traden.': {'en': '{n} strong entry players on your team: follow right behind and trade.', 'fr': "{n} entry fraggers forts dans l'équipe : suis-les de près et trade.", 'ru': '{n} сильных энтри в команде: идите сразу за ними и трейдите.'},
    'Ø Rang': {'en': 'Avg. rank', 'fr': 'Rang moyen', 'ru': 'Ср. ранг'},
    'Dein Schaden pro Runde lag bei {v} (sonst {avg}). Such dir Positionen, aus denen du früher ins Gefecht kommst.': {'en': 'Your damage per round was {v} (usually {avg}). Pick positions where you get into fights earlier.', 'fr': "Tes dégâts par round étaient de {v} (d'habitude {avg}). Choisis des positions où tu entres plus tôt dans les combats.", 'ru': 'Урон за раунд был {v} (обычно {avg}). Выбирай позиции, где раньше вступаешь в бой.'},
    'Deine KAST lag bei {v} % (sonst {avg} %). In vielen Runden hast du weder getroffen noch überlebt: Bleib näher am Team, damit Tode getradet werden.': {'en': 'Your KAST was {v} % (usually {avg} %). In many rounds you neither hit anyone nor survived: stay closer to your team so deaths get traded.', 'fr': "Ton KAST était de {v} % (d'habitude {avg} %). Dans beaucoup de rounds, tu n'as ni touché ni survécu : reste plus près de l'équipe pour que tes morts soient tradées.", 'ru': 'Твой KAST был {v} % (обычно {avg} %). Во многих раундах ты не попадал и не выживал: держись ближе к команде, чтобы смерти разменивали.'},
    'Du bist {fd}× als Erster gestorben, aber hattest nur {fk} First Kills. Peeke früh in der Runde seltener allein, oder nur mit Utility oder einem Mitspieler zum Traden.': {'en': 'You died first {fd}× but only had {fk} first kills. Peek alone less often early in the round, or only with utility or a teammate to trade.', 'fr': "Tu es mort en premier {fd}× mais n'as eu que {fk} first kills. Peek moins souvent seul en début de round, ou seulement avec de l'utilitaire ou un coéquipier pour trader.", 'ru': 'Ты умирал первым {fd}× и сделал только {fk} первых убийств. Реже пикуй в одиночку в начале раунда, или только с утилитой или тиммейтом для размена.'},
    'Headshot-Quote {v} % statt sonst {avg} %': {'en': 'Headshot rate {v} % instead of the usual {avg} %', 'fr': "Taux de headshots {v} % au lieu de {avg} % d'habitude", 'ru': 'Хедшоты {v} % вместо обычных {avg} %'},
    'K/D {kd} deutlich über deinem Schnitt ({avg})': {'en': 'K/D {kd}, well above your average ({avg})', 'fr': 'K/D {kd}, nettement au-dessus de ta moyenne ({avg})', 'ru': 'K/D {kd}, заметно выше твоего среднего ({avg})'},
    'KAST {v} %: du warst in fast jeder Runde nützlich': {'en': 'KAST {v} %: you were useful in almost every round', 'fr': 'KAST {v} % : tu as été utile dans presque chaque round', 'ru': 'KAST {v} %: ты был полезен почти в каждом раунде'},
    'Match-MVP: höchster ACS der Lobby': {'en': 'Match MVP: highest ACS in the lobby', 'fr': 'MVP du match : meilleur ACS du lobby', 'ru': 'MVP матча: лучший ACS в лобби'},
    'Nur {v} % Headshots (sonst {avg} %). Achte auf die Fadenkreuzhöhe und spray weniger auf Distanz.': {'en': 'Only {v} % headshots (usually {avg} %). Watch your crosshair height and spray less at range.', 'fr': "Seulement {v} % de headshots (d'habitude {avg} %). Surveille la hauteur de ton viseur et spray moins à distance.", 'ru': 'Только {v} % хедшотов (обычно {avg} %). Следи за высотой прицела и меньше спрей на дистанции.'},
    'Solides Match ohne große Ausreißer gegenüber deinem Schnitt.': {'en': 'A solid match without big outliers compared to your average.', 'fr': 'Un match solide, sans grand écart par rapport à ta moyenne.', 'ru': 'Ровный матч без больших отклонений от твоего среднего.'},
    'Starkes Match. Nimm die Spielweise mit ins nächste.': {'en': 'Strong match. Take this playstyle into the next one.', 'fr': 'Match solide. Garde ce style de jeu pour le prochain.', 'ru': 'Сильный матч. Перенеси эту игру в следующий.'},
    'Team-MVP: höchster ACS in deinem Team': {'en': 'Team MVP: highest ACS on your team', 'fr': "MVP de l'équipe : meilleur ACS de ton équipe", 'ru': 'MVP команды: лучший ACS в твоей команде'},
    '{fk} First Kills bei {fd} First Deaths': {'en': '{fk} first kills to {fd} first deaths', 'fr': '{fk} first kills pour {fd} first deaths', 'ru': '{fk} первых убийств при {fd} первых смертях'},
    '{n} Runden mit 3+ Kills': {'en': '{n} rounds with 3+ kills', 'fr': '{n} rounds avec 3+ kills', 'ru': 'Раундов с 3+ убийствами: {n}'},
    '{n}× Ace': {'en': '{n}× ace', 'fr': '{n}× ace', 'ru': 'Эйс ×{n}'},
    'unter 45 %': {'en': 'below 45 %', 'fr': 'moins de 45 %', 'ru': 'ниже 45 %'},
    '45 bis 55 %': {'en': '45 to 55 %', 'fr': '45 à 55 %', 'ru': 'от 45 до 55 %'},
    'über 55 %': {'en': 'above 55 %', 'fr': 'plus de 55 %', 'ru': 'выше 55 %'},
    'Höchste K/D': {'en': 'Highest K/D', 'fr': 'Meilleur K/D', 'ru': 'Лучший K/D'},
    'Meiste Kills': {'en': 'Most kills', 'fr': 'Le plus de kills', 'ru': 'Больше всего убийств'},
    'Höchster ACS': {'en': 'Highest ACS', 'fr': 'Meilleur ACS', 'ru': 'Лучший ACS'},
    'Höchster ADR': {'en': 'Highest ADR', 'fr': 'Meilleur ADR', 'ru': 'Лучший ADR'},
    'Höchste HS-Quote': {'en': 'Highest headshot rate', 'fr': 'Meilleur taux de headshots', 'ru': 'Лучший процент хедшотов'},
    'Höchste KAST': {'en': 'Highest KAST', 'fr': 'Meilleur KAST', 'ru': 'Лучший KAST'},
    'Meiste First Kills': {'en': 'Most first kills', 'fr': 'Le plus de first kills', 'ru': 'Больше всего первых убийств'},
    'Meiste Assists': {'en': 'Most assists', 'fr': "Le plus d'assists", 'ru': 'Больше всего помощи'},
    'Meiste Multi-Kills': {'en': 'Most multi-kills', 'fr': 'Le plus de multi-kills', 'ru': 'Больше всего мультикиллов'},
    'Meiste Aces': {'en': 'Most aces', 'fr': "Le plus d'aces", 'ru': 'Больше всего эйсов'},
    'Wenigste Tode': {'en': 'Fewest deaths', 'fr': 'Le moins de morts', 'ru': 'Меньше всего смертей'},
    'Bleib näher am Team, damit deine Tode getradet werden, und nutz Fähigkeiten für Assists.': {'en': 'Stay closer to your team so your deaths get traded, and use abilities for assists.', 'fr': 'Reste plus près de ton équipe pour que tes morts soient tradées, et utilise tes compétences pour des assists.', 'ru': 'Держись ближе к команде, чтобы твои смерти разменивали, и используй способности для помощи.'},
    'Das ist schon eine Stärke von dir: {me}, die Lobby liegt bei {ref}. Bau sie weiter aus.': {'en': 'This is already a strength of yours: {me}, your lobbies average {ref}. Build on it.', 'fr': "C'est déjà un de tes points forts : {me}, la moyenne de tes lobbys est de {ref}. Continue sur ta lancée.", 'ru': 'Это уже твоя сильная сторона: {me}, в твоих лобби в среднем {ref}. Развивай её дальше.'},
    'First-Death-Quote': {'en': 'First death rate', 'fr': 'Taux de first deaths', 'ru': 'Доля первых смертей'},
    'HS-Quote': {'en': 'Headshot rate', 'fr': 'Taux de headshots', 'ru': 'Процент хедшотов'},
    'Halte das Fadenkreuz auf Kopfhöhe, auch beim Laufen und um Ecken, und setz die erste Kugel gezielt statt zu sprayen.': {'en': 'Keep your crosshair at head height, also while moving and around corners, and place the first bullet instead of spraying.', 'fr': 'Garde ton viseur à hauteur de tête, aussi en te déplaçant et aux angles, et place la première balle au lieu de sprayer.', 'ru': 'Держи прицел на уровне головы, в том числе на ходу и у углов, и прицельно выпускай первую пулю, а не зажимай.'},
    'In deinen letzten {n} Matches: {me}. Die anderen Spieler in deinen Lobbys kommen auf {ref}. Da ist noch Potenzial.': {'en': "Your last {n} matches: {me}. The other players in your lobbies average {ref}. There's room to improve.", 'fr': 'Tes {n} derniers matchs : {me}. Les autres joueurs de tes lobbys sont à {ref}. Il y a encore du potentiel.', 'ru': 'Твои последние {n} матчей: {me}. У остальных игроков в твоих лобби в среднем {ref}. Тут есть куда расти.'},
    'Lauf nicht ohne Infos als Erster in Sichtlinien: warte auf Utility oder lass den Duellanten vorgehen.': {'en': "Don't walk into sightlines first without info: wait for utility or let the duelist go first.", 'fr': "N'entre pas en premier dans les lignes de vue sans info : attends les utilitaires ou laisse passer le duelliste.", 'ru': 'Не выходи первым на простреливаемые линии без информации: дождись утилит или пусти дуэлянта вперёд.'},
    'Mehr Einfluss pro Runde': {'en': 'More impact per round', 'fr': "Plus d'impact par round", 'ru': 'Больше влияния в каждом раунде'},
    'Mehr Kopftreffer': {'en': 'More headshots', 'fr': 'Plus de headshots', 'ru': 'Больше хедшотов'},
    'Mehr Runden mit Wirkung': {'en': 'More rounds with impact', 'fr': 'Plus de rounds utiles', 'ru': 'Больше полезных раундов'},
    'Mehr Schaden pro Runde': {'en': 'More damage per round', 'fr': 'Plus de dégâts par round', 'ru': 'Больше урона за раунд'},
    'Nimm aktiv an Kämpfen teil, trade deine Mitspieler und nutze Fähigkeiten, die Schaden machen.': {'en': 'Take part in fights actively, trade your teammates and use damaging abilities.', 'fr': 'Participe activement aux combats, trade tes coéquipiers et utilise les compétences qui infligent des dégâts.', 'ru': 'Активно участвуй в перестрелках, разменивай союзников и используй урон от способностей.'},
    'Nimm keine offenen Duelle ohne Unterstützung und wechsle nach einem Kill die Position, statt den nächsten Peek zu wiederholen.': {'en': 'Avoid open duels without support and reposition after a kill instead of repeating the same peek.', 'fr': 'Évite les duels à découvert sans soutien et change de position après un kill au lieu de refaire le même peek.', 'ru': 'Не бери открытые дуэли без поддержки и меняй позицию после убийства, а не повторяй тот же пик.'},
    'Seltener als Erster sterben': {'en': 'Die first less often', 'fr': 'Mourir moins souvent en premier', 'ru': 'Реже умирать первым'},
    'Such Kämpfe, in denen du Schaden machst, statt passiv zu warten, und hilf bei Retakes aktiv mit.': {'en': 'Look for fights where you deal damage instead of waiting passively, and help actively in retakes.', 'fr': "Cherche des combats où tu fais des dégâts au lieu d'attendre passivement, et participe activement aux retakes.", 'ru': 'Ищи бои, где ты наносишь урон, вместо пассивного ожидания, и активно помогай на ретейках.'},
    'Weniger unnötige Tode': {'en': 'Fewer needless deaths', 'fr': 'Moins de morts inutiles', 'ru': 'Меньше лишних смертей'},
    'Ziel: im Schnitt höchstens {v} über die nächsten {n} Matches': {'en': 'Goal: average at most {v} over the next {n} matches', 'fr': 'Objectif : en moyenne au maximum {v} sur les {n} prochains matchs', 'ru': 'Цель: в среднем не больше {v} за следующие {n} матчей'},
    'Ziel: im Schnitt mindestens {v} über die nächsten {n} Matches': {'en': 'Goal: average at least {v} over the next {n} matches', 'fr': 'Objectif : en moyenne au moins {v} sur les {n} prochains matchs', 'ru': 'Цель: в среднем не меньше {v} за следующие {n} матчей'},
    'Zuletzt {me} in {n} Matches, davor {before}. Hol dir dein altes Niveau zurück.': {'en': 'Recently {me} over {n} matches, before that {before}. Get back to your old level.', 'fr': 'Récemment {me} sur {n} matchs, avant {before}. Retrouve ton ancien niveau.', 'ru': 'Недавно {me} за {n} матчей, до этого {before}. Верни свой прежний уровень.'},
    '{name} weiter ausbauen': {'en': 'Build on your {name}', 'fr': 'Améliorer encore : {name}', 'ru': 'Развивать дальше: {name}'},
    'Schon sicher: selbst mit schwachen restlichen Matches erreichst du das Ziel.': {'en': 'Already safe: even weak remaining matches will still reach the goal.', 'fr': "Déjà assuré : même avec des matchs restants faibles, tu atteins l'objectif.", 'ru': 'Уже надёжно: даже со слабыми оставшимися матчами ты достигнешь цели.'},
    'Noch {left} offen: du brauchst im Schnitt {v}.': {'en': '{left} left: you need an average of {v}.', 'fr': 'Encore {left} : il te faut en moyenne {v}.', 'ru': 'Осталось {left}: нужно в среднем {v}.'},
    'Noch {left} offen: du bräuchtest im Schnitt {v}, besser als dein bestes Match der letzten Zeit ({best}).': {'en': "{left} left: you'd need an average of {v}, better than your best recent match ({best}).", 'fr': 'Encore {left} : il te faudrait en moyenne {v}, mieux que ton meilleur match récent ({best}).', 'ru': 'Осталось {left}: нужно в среднем {v}, лучше твоего лучшего недавнего матча ({best}).'},
    'Rechnerisch nicht mehr zu schaffen, auch mit perfekten restlichen Matches.': {'en': 'Mathematically out of reach, even with perfect remaining matches.', 'fr': 'Plus atteignable mathématiquement, même avec des matchs restants parfaits.', 'ru': 'Математически уже недостижимо, даже с идеальными оставшимися матчами.'},
    'Nach zwei Niederlagen am Stück gewinnst du nur {a} % deiner Matches (sonst {b} %), und deine K/D fällt von {k} auf {l}. Eine Pause könnte sich lohnen.': {'en': 'After two losses in a row you win only {a} % of your matches (otherwise {b} %), and your K/D drops from {k} to {l}. A break could pay off.', 'fr': "Après deux défaites d'affilée, tu ne gagnes que {a} % de tes matchs (sinon {b} %), et ton K/D passe de {k} à {l}. Une pause pourrait valoir le coup.", 'ru': 'После двух поражений подряд ты выигрываешь только {a} % матчей (обычно {b} %), а K/D падает с {k} до {l}. Возможно, стоит сделать перерыв.'},
    'Smokes ragen aus dem Durchgang': {'en': 'Smokes stick out of the passage', 'fr': 'Smokes qui dépassent du passage', 'ru': 'Смоки выступают из прохода'},
    'Smokes schließen bündig ab': {'en': 'Smokes line up with the edges', 'fr': 'Smokes bien alignées sur les bords', 'ru': 'Смоки стоят вровень с краями'},
    '{n} von {d} Smokes in Durchgängen ragen auf deiner Seite heraus. Der Gegner kann sich im Rauch bewegen und aus verschiedenen Winkeln kommen. Setz sie etwas weiter zum Gegner (meist rund {m} m), sodass der Rand auf deiner Seite bündig mit den Kanten abschließt.': {'en': '{n} of {d} smokes in passages stick out on your side. The enemy can move inside the smoke and come out at different angles. Place them a bit further towards the enemy (usually about {m} m), so the edge on your side lines up with the corners.', 'fr': "{n} smokes sur {d} dans des passages dépassent de ton côté. L'ennemi peut bouger dans la fumée et sortir sous différents angles. Place-les un peu plus loin vers l'ennemi (en général environ {m} m), pour que le bord de ton côté s'aligne avec les angles.", 'ru': '{n} из {d} смоков в проходах выступают с твоей стороны. Враг может двигаться внутри дыма и выходить под разными углами. Ставь их чуть ближе к врагу (обычно примерно на {m} м), чтобы край с твоей стороны совпадал с углами.'},
    '{n} von {d} Smokes in Durchgängen schließen mit den Kanten ab. Der Gegner kommt nur durch die Öffnung, und du kannst vorzielen.': {'en': '{n} of {d} smokes in passages line up with the edges. The enemy can only come through the opening, and you can pre-aim it.', 'fr': "{n} smokes sur {d} dans des passages s'alignent avec les bords. L'ennemi ne peut sortir que par l'ouverture, et tu peux pré-viser.", 'ru': '{n} из {d} смоков в проходах стоят вровень с краями. Враг выйдет только через проём, и ты можешь заранее взять его на прицел.'},
    'Angriff': {'en': 'attack', 'fr': 'attaque', 'ru': 'атака'},
    'Bei {p} % deiner Flashes und Concussions hat dein Team in der Nähe einen Kill gemacht, solange sie wirkten ({u} von {n}).': {'en': 'With {p} % of your flashes and concussions, your team got a kill nearby while they were active ({u} of {n}).', 'fr': "Sur {p} % de tes flashes et commotions, ton équipe a fait un kill à proximité tant qu'elles agissaient ({u} sur {n}).", 'ru': 'При {p} % твоих флешек и оглушений команда делала убийство рядом, пока они действовали ({u} из {n}).'},
    'Betäube die Engstelle, während dein Team hineingeht, und heb einen M-Puls zum Heilen auf.': {'en': 'Concuss the choke while your team goes in, and keep one M-pulse for healing.', 'fr': 'Étourdis le passage pendant que ton équipe entre, et garde un M-pulse pour soigner.', 'ru': 'Оглушай проход, пока команда заходит, и оставляй один M-импульс для лечения.'},
    'Betäubung und Einstieg müssen in dieselben 2,5 Sekunden fallen.': {'en': 'The concuss and your entry have to fall into the same 2.5 seconds.', 'fr': "L'étourdissement et ton entrée doivent tomber dans les mêmes 2,5 secondes.", 'ru': 'Оглушение и заход должны уложиться в одни и те же 2,5 секунды.'},
    'Dabei warst du meist weit weg von deinen Fallen (rund {m} m).': {'en': 'You were usually far away from your traps (about {m} m).', 'fr': 'Tu étais le plus souvent loin de tes pièges (environ {m} m).', 'ru': 'При этом ты обычно был далеко от своих ловушек (около {m} м).'},
    'Deine Fallen arbeiten für dich': {'en': 'Your traps work for you', 'fr': 'Tes pièges travaillent pour toi', 'ru': 'Твои ловушки работают на тебя'},
    'Du hast nur eine Falle: Sie sichert die Flanke, den Eingang hältst du selbst.': {'en': 'You only have one trap: let it watch the flank and hold the entrance yourself.', 'fr': "Tu n'as qu'un piège : il surveille le flanc, l'entrée est pour toi.", 'ru': 'У тебя только одна ловушка: пусть она следит за флангом, а вход держи сам.'},
    'Ein Draht gehört auf den Weg, den du nicht selbst siehst.': {'en': "One wire belongs on the route you can't see yourself.", 'fr': 'Un fil doit couvrir le chemin que tu ne vois pas toi-même.', 'ru': 'Одна растяжка должна стоять на пути, который ты сам не видишь.'},
    'Flanke im Angriff offen': {'en': 'Flank open on attack', 'fr': 'Flanc ouvert en attaque', 'ru': 'Открытый фланг в атаке'},
    'Flieg die Drohne direkt vor dem Vorstoß, dann sind Fallen und Fähigkeiten unterdrückt.': {'en': 'Fly the drone right before the push, so traps and abilities are suppressed.', 'fr': "Envoie le drone juste avant l'assaut : pièges et compétences sont alors neutralisés.", 'ru': 'Запускай дрон прямо перед заходом, тогда ловушки и способности подавлены.'},
    'Für den eigenen Peek kurz werfen, das zündet schneller und ist schwerer wegzudrehen.': {'en': 'For your own peek, use the short throw: it pops faster and is harder to turn away from.', 'fr': "Pour ton propre peek, lance court : ça explose plus vite et c'est plus dur à esquiver.", 'ru': 'Для своего пика бросай коротко: вспышка срабатывает быстрее, и от неё труднее отвернуться.'},
    'Gestorben, bevor deine Utility wirkt': {'en': 'Dead before your utility does anything', 'fr': 'Mort avant que ton utilitaire agisse', 'ru': 'Смерть до того, как утилиты сработали'},
    'Immer dieselbe Stelle': {'en': 'Always the same spot', 'fr': 'Toujours au même endroit', 'ru': 'Всегда одно и то же место'},
    'In {n} von {d} Verteidigungsrunden hat mindestens eine deiner Fallen ausgelöst, während du noch gelebt hast.': {'en': 'In {n} of {d} defence rounds, at least one of your traps triggered while you were still alive.', 'fr': "Dans {n} rounds de défense sur {d}, au moins un de tes pièges s'est déclenché de ton vivant.", 'ru': 'В {n} из {d} раундов защиты хотя бы одна твоя ловушка сработала, пока ты был жив.'},
    'In {n} von {d} Verteidigungsrunden mit Fallen bist du als Erster oder Zweiter deines Teams gestorben, bevor eine davon ausgelöst hat ({p} %, im Mittel nach {s} s). Mit deinem Tod schalten sich deine Geräte ab. Lass sie zuerst arbeiten: bleib in Deckung und peek erst, wenn etwas auslöst.': {'en': 'In {n} of {d} defence rounds with traps, you were the first or second of your team to die before any of them triggered ({p} %, typically after {s} s). Your devices switch off when you die. Let them work first: stay in cover and only peek once something triggers.', 'fr': "Dans {n} rounds de défense avec pièges sur {d}, tu es mort en premier ou deuxième de ton équipe avant qu'un seul se déclenche ({p} %, en général après {s} s). Tes gadgets s'éteignent à ta mort. Laisse-les agir d'abord : reste à couvert et ne peek que lorsque quelque chose se déclenche.", 'ru': 'В {n} из {d} раундов защиты с ловушками ты погибал первым или вторым в команде, прежде чем хоть одна сработала ({p} %, обычно через {s} с). С твоей смертью устройства отключаются. Дай им сработать: оставайся в укрытии и выглядывай, только когда что-то сработает.'},
    'Lass den Pfeil 2 bis 3 Sekunden vor dem Vorstoß landen und wechsle die Stellen.': {'en': 'Land the bolt 2 to 3 seconds before the push and vary the spots.', 'fr': "Fais atterrir la flèche 2 à 3 secondes avant l'assaut et varie les endroits.", 'ru': 'Пусть стрела прилетает за 2–3 секунды до захода, и меняй точки.'},
    'Leg die Dornen hinter die Wandfalle, dann steckt der abgetrennte Gegner fest.': {'en': 'Put the vines behind the wall trap, so the isolated enemy is stuck.', 'fr': "Place les ronces derrière le mur-piège : l'ennemi isolé reste bloqué.", 'ru': 'Клади шипы за ловушкой-стеной, тогда отрезанный враг застрянет.'},
    'Lös den Blitz erst aus, wenn ein Mitspieler zum Peek bereit steht.': {'en': 'Only pop the flash when a teammate is ready to peek.', 'fr': "Ne déclenche le flash que lorsqu'un coéquipier est prêt à peek.", 'ru': 'Взрывай вспышку, только когда союзник готов пикать.'},
    'Nur in {n} von {d} Angriffsrunden stand eine deiner Fallen hinter dem Team. Setz früh eine auf den Weg, über den Gegner in euren Rücken kommen.': {'en': 'Only in {n} of {d} attack rounds was one of your traps behind the team. Place one early on the route enemies use to get behind you.', 'fr': "Dans seulement {n} rounds d'attaque sur {d}, un de tes pièges était derrière l'équipe. Places-en un tôt sur le chemin par lequel l'ennemi vous prend à revers.", 'ru': 'Только в {n} из {d} раундов атаки одна из твоих ловушек стояла за командой. Ставь её рано на пути, по которому враги заходят вам в спину.'},
    'Sammle die Kugeln wieder ein, dann hast du die Fähigkeiten ein zweites Mal.': {'en': 'Pick the globules back up and you get the abilities a second time.', 'fr': 'Récupère les globules pour utiliser tes compétences une deuxième fois.', 'ru': 'Подбирай глобулы, и способности будут у тебя во второй раз.'},
    'Schick Paranoia durch die Wand, direkt bevor ein Mitspieler hineingeht.': {'en': 'Send Paranoia through the wall right before a teammate goes in.', 'fr': "Envoie Paranoïa à travers le mur juste avant qu'un coéquipier entre.", 'ru': 'Пускай «Паранойю» сквозь стену прямо перед заходом союзника.'},
    'Schick Prowler direkt auf die Spuren, die Haunt hinterlässt.': {'en': 'Send Prowlers straight onto the trails left by Haunt.', 'fr': 'Envoie les Prowlers directement sur les traces laissées par Haunt.', 'ru': 'Отправляй Prowler прямо по следам, которые оставляет Haunt.'},
    'Sein Blitz blendet nur 1,5 Sekunden: sofort selbst peeken.': {'en': 'His flash only blinds for 1.5 seconds: peek yourself right away.', 'fr': "Son flash n'aveugle que 1,5 seconde : peek toi-même aussitôt.", 'ru': 'Его вспышка слепит всего 1,5 секунды: сразу пикай сам.'},
    'Sein Blitz blendet nur 1,5 Sekunden: über die Wand spielen und sofort nachsetzen.': {'en': 'His flash only blinds for 1.5 seconds: bounce it off a wall and follow up right away.', 'fr': "Son flash n'aveugle que 1,5 seconde : fais-le rebondir sur un mur et enchaîne aussitôt.", 'ru': 'Его вспышка слепит всего 1,5 секунды: бросай от стены и сразу заходи.'},
    'Setz Leer für den ersten Kampf ein, ohne Kill bringen deine anderen Fähigkeiten nichts.': {'en': 'Use Leer for the first fight: without a kill your other abilities do nothing.', 'fr': 'Utilise Leer pour le premier combat : sans kill, tes autres compétences ne servent à rien.', 'ru': 'Используй Leer для первого боя: без убийства остальные способности бесполезны.'},
    'Smokes zu früh weg': {'en': 'Smokes gone too early', 'fr': 'Smokes dissipées trop tôt', 'ru': 'Смоки пропадают слишком рано'},
    'Versteck Turm und Alarmbot so, dass Gegner sie nicht schon beim Reinkommen zerstören.': {'en': "Hide the turret and Alarmbot so enemies can't destroy them as they come in.", 'fr': "Cache la tourelle et l'Alarmbot pour que l'ennemi ne les détruise pas dès l'entrée.", 'ru': 'Прячь турель и алармбота так, чтобы враги не уничтожали их сразу на входе.'},
    'Verteidigung': {'en': 'defence', 'fr': 'défense', 'ru': 'защита'},
    'Wiederaufladung ungenutzt': {'en': 'Recharge not used', 'fr': 'Recharge inutilisée', 'ru': 'Перезарядка не используется'},
    'Wirf sie, wenn ein Mitspieler direkt nachrücken kann.': {'en': 'Throw them when a teammate can follow up right away.', 'fr': 'Lance-les quand un coéquipier peut enchaîner aussitôt.', 'ru': 'Бросай их, когда союзник может сразу зайти следом.'},
    'Zähl die Zündung herunter: Seine Blitze treffen auch Mitspieler, und jemand anderes muss direkt nachgehen.': {'en': 'Count down the flash: it also hits teammates, and someone else has to follow up right away.', 'fr': "Annonce le flash avec un compte à rebours : il touche aussi tes coéquipiers, et quelqu'un doit enchaîner aussitôt.", 'ru': 'Отсчитывай вспышку вслух: она слепит и союзников, а зайти следом должен кто-то другой.'},
    '{a} lag in {n} von {r} Runden an derselben Stelle ({m}, {side}). Gegner rechnen damit: wechsle ab und zu.': {'en': '{a} was in the same spot in {n} of {r} rounds ({m}, {side}). Enemies expect that: switch it up now and then.', 'fr': "{a} était au même endroit dans {n} rounds sur {r} ({m}, {side}). L'ennemi s'y attend : change de temps en temps.", 'ru': '{a}: одно и то же место в {n} из {r} раундов ({m}, {side}). Враги этого ждут: иногда меняй позицию.'},
    '{a} lädt nach {c} s nach. In {n} von {d} langen Runden hast du sie kein zweites Mal eingesetzt. Nutz sie früh, dann hast du sie später noch einmal.': {'en': "{a} recharges after {c} s. In {n} of {d} long rounds you didn't use it a second time. Use it early and you'll have it again later.", 'fr': "{a} se recharge après {c} s. Dans {n} longs rounds sur {d}, tu ne l'as pas utilisée une deuxième fois. Utilise-la tôt pour l'avoir à nouveau plus tard.", 'ru': '{a} перезаряжается за {c} с. В {n} из {d} долгих раундов ты не использовал её второй раз. Применяй её рано, и позже она будет снова.'},
    '{n} von {d} Smokes waren schon verschwunden, als kurz danach an derselben Stelle gekämpft wurde. Setz sie erst, wenn dein Team losgeht oder der Gegner anrückt.': {'en': '{n} of {d} smokes had already faded when a fight broke out in the same place shortly after. Place them only when your team moves or the enemy pushes.', 'fr': "{n} smokes sur {d} avaient déjà disparu quand un combat a éclaté au même endroit juste après. Place-les seulement quand ton équipe part ou que l'ennemi avance.", 'ru': '{n} из {d} смоков уже исчезли, когда вскоре на том же месте начался бой. Ставь их, только когда команда выдвигается или враг наступает.'},
    'Momentum': {'en': 'Momentum', 'fr': 'Dynamique', 'ru': 'Моментум'},
    'Ein starker Entry-Spieler im Team: direkt hinterher und traden.': {'en': 'A strong entry player on your team: follow right behind and trade.', 'fr': 'Un entry fragger fort dans l\'équipe : suis-le de près et trade.', 'ru': 'В команде сильный энтри: идите сразу за ним и трейдите.'},
}

QUEUES = {
    "competitive": {"de": "Competitive", "en": "Competitive", "fr": "Compétition", "ru": "Рейтинговая"},
    "unrated": {"de": "Unrated", "en": "Unrated", "fr": "Non classé", "ru": "Обычная"},
    "swiftplay": {"de": "Swiftplay", "en": "Swiftplay", "fr": "Partie rapide", "ru": "Быстрая игра"},
    "spikerush": {"de": "Spike Rush", "en": "Spike Rush", "fr": "Spike Rush", "ru": "Spike Rush"},
    "deathmatch": {"de": "Deathmatch", "en": "Deathmatch", "fr": "Deathmatch", "ru": "Бой насмерть"},
    "ggteam": {"de": "Escalation", "en": "Escalation", "fr": "Escalade", "ru": "Эскалация"},
    "onefa": {"de": "Replication", "en": "Replication", "fr": "Réplication", "ru": "Репликация"},
    "hurm": {"de": "Team Deathmatch", "en": "Team Deathmatch", "fr": "Deathmatch par équipe", "ru": "Командный бой насмерть"},
    "premier": {"de": "Premier", "en": "Premier", "fr": "Premier", "ru": "Premier"},
    "newmap": {"de": "Neue Map", "en": "New Map", "fr": "Nouvelle carte", "ru": "Новая карта"},
    "snowball": {"de": "Snowball Fight", "en": "Snowball Fight", "fr": "Bataille de boules de neige", "ru": "Снежная битва"},
    "valaram": {"de": "All Random One Site", "en": "All Random One Site", "fr": "All Random One Site", "ru": "All Random One Site"},
    "skirmish": {"de": "Skirmish", "en": "Skirmish", "fr": "Escarmouche", "ru": "Стычка"},
    "": {"de": "Custom", "en": "Custom", "fr": "Personnalisée", "ru": "Пользовательская"},
}
# Rang-Basisnamen (Deutsch bleibt bei den in der Community üblichen englischen Namen)
RANKS = {
    "Unranked": {"en": "Unranked", "fr": "Non classé", "ru": "Без ранга"},
    "Iron": {"en": "Iron", "fr": "Fer", "ru": "Железо"},
    "Bronze": {"en": "Bronze", "fr": "Bronze", "ru": "Бронза"},
    "Silver": {"en": "Silver", "fr": "Argent", "ru": "Серебро"},
    "Gold": {"en": "Gold", "fr": "Or", "ru": "Золото"},
    "Platinum": {"en": "Platinum", "fr": "Platine", "ru": "Платина"},
    "Diamond": {"en": "Diamond", "fr": "Diamant", "ru": "Алмаз"},
    "Ascendant": {"en": "Ascendant", "fr": "Ascendant", "ru": "Восхождение"},
    "Immortal": {"en": "Immortal", "fr": "Immortel", "ru": "Бессмертие"},
    "Radiant": {"en": "Radiant", "fr": "Radiant", "ru": "Радиант"},
}


def rank_name(lang: str, name: str) -> str:
    base, _, num = name.partition(" ")
    loc = RANKS.get(base, {}).get(lang, base) if lang != "de" else base
    return f"{loc} {num}".strip()


ROLES = {"duelist": "Duellant", "initiator": "Initiator", "controller": "Controller", "sentinel": "Wächter"}


class _Safe(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def tr(lang: str, key: str, **kw) -> str:
    text = key if lang == "de" else TR.get(key, {}).get(lang, key)
    return text.format_map(_Safe(kw)) if kw else text


def nf(lang: str, x, dec: int = 0) -> str:
    """Zahl im Format der Sprache (Englisch: Punkt, sonst Komma)."""
    if x is None:
        return "–"
    s = f"{x:.{dec}f}"
    return s if lang == "en" else s.replace(".", ",")


def queue_name(lang: str, queue_id: str | None) -> str:
    q = QUEUES.get(queue_id or "")
    return q.get(lang, q["de"]) if q else (queue_id or "Custom").title()


def role_name(lang: str, role: str) -> str:
    return tr(lang, ROLES[role]) if role in ROLES else ""
