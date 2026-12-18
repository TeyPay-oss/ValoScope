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
