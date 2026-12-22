"""Fragen an die eigenen Daten, komplett ohne KI.

Eine Frage wird in drei Schritten beantwortet:
1. Wörter vereinheitlichen und mit Stichwörtern je Thema vergleichen. Kleine Tippfehler werden toleriert
   (Abstand nach Länge des Wortes), Agenten, Maps und Waffen sind eine feste Liste.
2. Das Thema mit den meisten Treffern gewinnt; Map, Agent, Seite und Anzahl der Matches werden zu Filtern.
3. Eine feste Auswertung rechnet die Antwort aus den gespeicherten Matches.
Die Oberfläche zeigt immer mit an, wie die Frage verstanden wurde.
"""
from __future__ import annotations

import functools
import re
import time
import unicodedata
from collections import Counter, defaultdict

from .analysis import derived
from .deaths import attacking_team, extract_events, weapon_label
from .i18n import nf, tr

SUMS = ("kills", "deaths", "assists", "score", "rounds", "damage", "hs", "bs", "ls", "fk", "fd", "kast", "won")
MAX_RAW = 100       # so viele Matches werden höchstens Runde für Runde ausgewertet
FEW = 5             # darunter kommt der Hinweis auf Zufall
MIN_SCORE = 1.2     # darunter gilt die Frage als nicht verstanden

# Stichwörter je Thema: Wortstamm:Gewicht. Verglichen wird der Wortanfang, "sterb" trifft also auch "sterbe".
# Englische Stichwörter gelten in jeder Sprache, weil im Spiel viel Englisch benutzt wird.
WORDS = {
    "en": {
        "map": "map:2 haven:0 ban:1.5 dodge:1.5",
        "agent": "agent:2 character:2 pick:1.5 main:1.5",
        "aim": "aim:3 headshot:3 hs:3 crosshair:3 accuracy:3 bodyshot:2.5",
        "deaths": "death:2.5 die:2.5 dying:2.5 dead:2 trade:3 traded:3",
        "enemy": "enemy:2.5 enemies:2.5 against:2.5 counter:2.5 kills:.5 agent:1 die:1 death:1 killed:2.5 kills me:3.5 kill me:3.5",
        "weapon": "weapon:4.2 gun:4.2 rifle:3 pistol:2.5",
        "sides": "attack:2 attacker:2 defense:2 defence:2 defend:2 side:2",
        "clutch": "clutch:4 1vx:4 lastalive:3",
        "rank": "rank:3 rr:3 elo:3 rankup:3 radiant:2 immortal:2 ascendant:2 diamond:2 promote:2",
        "mates": "teammate:3 mate:3 duo:3 friend:3 party:3 premade:3 stack:2 solo:3 queue:1 fault:3 blame:3 carry:3 my team:2.5 team:1.5",
        "trend": "better:1 improve:1.5 improving:2.5 improved:2.5 progress:3 trend:3 worse:1 form:2 development:3 lately:1.5 getting:1.5",
        "tips": "tip:3 practice:3 practise:3 train:3 improve:2 weakness:3 mistake:3 wrong:2.5 advice:3 learn:2 work:1.5 should:.5 coach:2 focus:2",
        "strong": "strength:3 strong:2.5 good:1 good at:2 strongest:3",
        "today": "today:4 tonight:4 session:2.5",
        "best": "record:3 highscore:3 most kills:2.5 best match:4 best game:4 ace:2.5 aces:3 greatest:1.5",
        "last": "last match:4 last game:4 recent game:3 previous match:3.5",
        "entry": "first kill:3.5 first blood:3.5 firstblood:3.5 first death:3.5 entry:3 opening:3 fk:3 fd:3 duel:2.5 duels:2.5",
        "streak": "streak:3.5 tilt:3.5 row:2 break:2 pause:2 stop:1.5",
        "time": "when:1.5 time:2 evening:3 morning:3 night:3 weekend:3 weekday:3 hour:2.5 daytime:3",
        "win": "win:1.5 winrate:2.5 lose:1.5 losing:1.5 lost:1.5 loss:1.5 defeat:1.5 victory:1.5 games:.3",
        "util": "utility:3 util:3 ability:3 abilities:3 smoke:3.5 flash:3.5 ult:2.5 ultimate:2.5 lineup:2 trap:3.5 molly:3.5 recon:3 drone:3 wall:2.5 tripwire:3 turret:3 camera:2.5",
        "value": "kd:3 kda:3 acs:3 adr:3 kast:3 kills:1 damage:2.5 stats:2 average:1 assist:2",
    },
    "de": {
        "map": "map:2 karte:2 bannen:1.5 meiden:1.5",
        "agent": "agent:2 charakter:2 held:1.5 picken:1.5 spiele ich:.3",
        "aim": "kopfschuss:3 kopftreffer:3 kopf:2.5 treffer:2.5 zielen:3 fadenkreuz:3 schieß:1.5 schuss:2 genau:1",
        "deaths": "sterb:2.5 stirb:2.5 tod:2.5 tode:2.5 gestorben:2.5 getradet:3 traden:3 sterbe:2.5",
        "enemy": "gegner:2.5 gegen:2.5 feind:2.5 töte mich:2.5 tötet mich:3 killt mich:3 umbringt:2.5 agent:1 sterb:1 erzfeind:3",
        "weapon": "waffe:4.2 gewehr:3 pistole:2.5 knarre:3",
        "sides": "angriff:2 angreif:2 verteidig:2 seite:2 deff:2.5 defensiv:2.5 offensiv:2.5",
        "clutch": "letzter:2 alleine übrig:3 allein:1",
        "rank": "rang:3 aufsteig:3 steig:2.5 aufstieg:3 absteig:3 abstieg:3 punkte:1.5 diamant:2 unsterblich:2 elo:3 liga:2",
        "mates": "mitspieler:3 freund:3 kumpel:3 zusammen:2.5 mit wem:3.5 gruppe:2.5 allein:2 alleine:2 kollege:3 team:1.5 im team:2.5 mein team:2.5 schuld:3 randoms:3 liegt es an:2",
        "trend": "besser:1 verbessert:2.5 entwickl:3 entwicklung:3 fortschritt:3 verlauf:2.5 schlechter:1.5 geworden:2 werde ich:2 form:2 zuletzt:1.5",
        "tips": "tipp:3 üben:3 trainier:3 verbessern:3 schwäche:3 schwach:2 fehler:3 falsch:2.5 lernen:2.5 arbeiten:2.5 ändern:2 sollte:.5 achten:2 rat:2",
        "strong": "stärke:3 stärken:3 stark:2.5 gut:1 gut kann:2",
        "today": "heute:4 heut:4 abend heute:4",
        "best": "rekord:3 höchst:2.5 meiste kills:2.5 bestes match:4 bestes spiel:4 bestes game:4 beste runde:3 asse:2.5",
        "last": "letztes match:4 letzte match:4 letztes spiel:4 letzte spiel:4 letztes game:4 letzte game:4 letzte runde:3 eben:2 gerade:1",
        "entry": "erster kill:3.5 ersten kill:3.5 erste kills:3.5 als erster:3.5 zuerst:3 eröffnung:3 duell:2.5 anfang:1.5",
        "streak": "serie:3.5 folge:2 hintereinander:3.5 stück:2 aufhören:2.5 pause:3",
        "time": "wann:2 uhrzeit:3 tageszeit:3 abends:3 abend:2.5 morgens:3 nachts:3 nacht:2.5 nachmittag:3 wochenende:3 wochentag:3 mittag:3",
        "win": "gewinn:1.5 gewonnen:1.5 verlier:1.5 verloren:1.5 sieg:1.5 siegquote:2.5 niederlage:1.5 winrate:2.5",
        "util": "fähigkeit:3 fähigkeiten:3 rauch:3 blend:3 ulti:2.5 granate:3 falle:3.5 fallen:3.5 drohne:3 aufklärung:3 pfeil:2.5 kamera:2.5 draht:2.5",
        "value": "schaden:2.5 statistik:2 schnitt:1 durchschnitt:1.5 wert:1 punktzahl:2 vorlage:2",
    },
    "fr": {
        "map": "carte:2 map:2 bannir:1.5",
        "agent": "agent:2 personnage:2",
        "aim": "visée:3 viser:3 tête:2.5 précision:3 tir:2 viseur:3",
        "deaths": "mort:2.5 meurs:2.5 mourir:2.5 meurt:2.5",
        "enemy": "ennemi:2.5 contre:2.5 adversaire:2.5 me tue:3 tue:2 agent:1",
        "weapon": "arme:4.2 fusil:3 pistolet:2.5",
        "sides": "attaque:2 défense:2 défend:2 côté:2",
        "clutch": "dernier vivant:3 seul:1",
        "rank": "rang:3 monter:2.5 classement:2.5 rank:3",
        "mates": "coéquipier:3 ami:2.5 avec qui:3.5 groupe:2.5 seul:2 solo:3 ensemble:2.5 équipe:2.5 faute:2.5",
        "trend": "progress:3 mieux:1 amélior:1.5 évolution:3 forme:2 pire:1.5 derni:.5",
        "tips": "conseil:3 entraîn:3 travailler:3 améliorer:3 faiblesse:3 erreur:3 apprendre:2.5",
        "strong": "force:3 fort:2.5 bon:1",
        "today": "aujourd:4 aujourdhui:4 ce soir:4",
        "best": "record:3 meilleur match:4 meilleure partie:4 plus de kills:3",
        "last": "dernier match:4 dernière partie:4",
        "entry": "premier kill:3.5 premier sang:3.5 premier mort:3.5 en premier:3.5 ouverture:3 duel:2.5",
        "streak": "série:3.5 suite:2.5 pause:3 arrêter:2.5",
        "time": "quand:2 heure:3 soir:2.5 matin:3 nuit:3 weekend:3 après-midi:3",
        "win": "gagne:1.5 gagner:1.5 perd:1.5 perdre:1.5 victoire:1.5 défaite:1.5",
        "util": "compétence:3 capacité:3 fumée:3 fumigène:3.5 piège:3.5 drone:3 ulti:2.5",
        "value": "dégât:2.5 statistique:2 moyenne:1.5",
    },
    "ru": {
        "map": "карт:2 мап:2 банить:1.5",
        "agent": "агент:2 персонаж:2",
        "aim": "аим:3 голов:2.5 хедшот:3 хэдшот:3 прицел:3 точност:3 меткост:3",
        "deaths": "умира:2.5 смерт:2.5 умер:2.5 погиба:2.5 трейд:3",
        "enemy": "враг:2.5 против:2.5 противник:2.5 соперник:2.5 меня убива:3 убивает меня:3 агент:1",
        "weapon": "оружи:4.2 пушк:3 винтовк:3 пистолет:2.5",
        "sides": "атак:2 защит:2 оборон:2 сторон:2",
        "clutch": "клатч:4 последним:2",
        "rank": "ранг:3 звани:2.5 рейтинг:2.5 апнуть:3 поднять:2 рр:3",
        "mates": "тиммейт:3 друг:2.5 друз:3 с кем:3.5 вместе:2.5 пати:3 соло:3 один:1 команд:2.5 виноват:3 вина:3",
        "trend": "прогресс:3 лучше:1 улучша:1.5 динамик:3 форм:2 хуже:1.5 развити:3 становлюсь:2",
        "tips": "совет:3 трениров:3 улучшить:3 слабост:3 слаб:2 ошибк:3 учить:2.5 работать:2.5",
        "strong": "сильн:3 хорош:1",
        "today": "сегодня:4",
        "best": "рекорд:3 лучший матч:4 лучшая игра:4 больше всего убийств:4 эйс:3",
        "last": "последний матч:4 последняя игра:4 прошлый матч:4",
        "entry": "первое убийство:3.5 первым:3 первый килл:3.5 дуэл:2.5",
        "streak": "сери:3.5 подряд:3.5 перерыв:3 тильт:3.5",
        "time": "когда:2 время:2.5 вечер:3 утр:3 ноч:3 выходны:3 днем:2.5",
        "win": "выигр:1.5 проигр:1.5 побед:1.5 пораж:1.5 винрейт:2.5",
        "util": "умени:3 способност:3 смок:3.5 флеш:3.5 ловушк:3.5 дрон:3 молик:3 ульт:2.5",
        "value": "урон:2.5 статистик:2 средн:1.5 убийств:1",
    },
}
TOPICS = list(WORDS["en"])
# Häufige kurze Wörter, die sonst als Tippfehler eines Agenten, einer Map oder Waffe durchgehen würden
STOP = set("""jetzt nein bin sind wind bald oben frage sage rate wort runde runden welche welcher welches warum wieso weshalb wie was wer wo
ist im in am an auf mit der die das den dem ein eine einen mein meine meiner meinen ich du mir mich am oft viel viele so sehr denn aber und oder
habe hab hat war werde wird kann soll muss spiel spiele spielen match matches game games gerade eigentlich insgesamt immer nie mehr weniger schon noch
are the what which when where why how does my with and for most often much many play good best worst time split second have has been from than that this
est les des une mon mes avec pour quel quelle quelles pourquoi comment plus moins sur dans suis joue jouer
как что где почему какой какая какие мой моя мои чаще больше меньше играю играть лучше хуже один одна
beste bester bestes besten schlechteste schlechtester meisten meiste macht machen mache guter gute gutes tag gibt lauft lauf rote vers viper's race made face sofa
bald bild wild kind find grind rage page same some women men opfer order bully morgen morgan gestern wetter capital
nach vor viele vieles brauch brauche brauchen fehlen fehlt nachsten bis zum zur wieviel wieviele haben mehr weniger noch nicht nur auch dann wenn ob man mal
sollte solltest konnte wurde waren sind euch uns unser dein deine ihr ihre sein seine etwas nichts alles allen ganz sehr hier dort dass weil
should could would there their they these those will some than then just really still about into over have doing does did going go
faire fais dois peut avoir quand meme tres bien tout tous cette cet entre""".replace("\n", " ").split())
ALIAS = {"wehm": "wem", "op": "operator", "awp": "operator", "kj": "killjoy", "brim": "brimstone", "phx": "phoenix", "vyper": "viper", "sova's": "sova",
         "chember": "chamber", "vandel": "vandal", "sherif": "sheriff", "kayo": "kayo", "ghost": "ghost"}


# ================================================================== Sprache → Wörter
def fold(text: str) -> str:
    """Kleinbuchstaben, ohne Akzente; ä, ae und a werden gleich (ebenso ö/oe/o, ü/ue/u, ß/ss)."""
    text = text.lower().replace("ß", "ss").replace("ё", "е")
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return text.replace("ae", "a").replace("oe", "o").replace("ue", "u")


def tokens(text: str) -> list[str]:
    s = fold(text)
    s = re.sub(r"\bk\s*/\s*d(\s*/\s*a)?\b", lambda m: "kda" if m.group(1) else "kd", s)
    s = re.sub(r"\b1\s*(?:v|vs|gegen)\.?\s*[1-5x]\b", " 1vx ", s)
    s = re.sub(r"\bkay\s*/?\s*o\b", "kayo", s)
    s = s.replace("'", " ").replace("’", " ")
    return [ALIAS.get(t, t) for t in re.findall(r"\w+", s)]


VOWELS = set("aeiouyаеиоуыэюя")
ALIKE = {frozenset(p) for p in ("dt", "bp", "gk", "ck", "sz", "cz", "sc", "vf", "vw", "mn", "ij", "qk")}


def _swap(x: str, y: str) -> float:
    """Kosten für einen falschen Buchstaben: Vokale und ähnlich klingende Laute zählen halb."""
    return 0.0 if x == y else 0.5 if (x in VOWELS and y in VOWELS) or frozenset((x, y)) in ALIKE else 1.0


def distance(a: str, b: str, limit: float) -> float:
    """Tippfehler-Abstand (Buchstabe falsch, fehlt, zu viel oder zwei vertauscht), Abbruch über limit.
    Doppelte Buchstaben, stummes h und Vokale zählen halb."""
    if abs(len(a) - len(b)) > 2 * limit:
        return limit + 1

    def gap(w, i):
        return 0.5 if w[i] in VOWELS or w[i] == "h" or (i and w[i] == w[i - 1]) else 1.0

    prev2, prev = [], [0.0]
    for j in range(len(b)):
        prev.append(prev[-1] + gap(b, j))
    for i, x in enumerate(a, 1):
        cur = [prev[0] + gap(a, i - 1)]
        for j, y in enumerate(b, 1):
            v = min(prev[j] + gap(a, i - 1), cur[-1] + gap(b, j - 1), prev[j - 1] + _swap(x, y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                v = min(v, prev2[j - 2] + 1)
            cur.append(v)
        if min(cur) > limit and (not prev or min(prev) > limit):
            return limit + 1
        prev2, prev = prev, cur
    return prev[-1]


def allowed(n: int) -> float:
    return 0 if n < 4 else 1 if n < 7 else 2 if n < 11 else 3


@functools.lru_cache(maxsize=20000)
def similar(tok: str, stem: str) -> float:
    """1 = passt, 0 = passt nicht. Stamm am Wortanfang oder in einem zusammengesetzten Wort, sonst Tippfehler."""
    if tok == stem:
        return 1.0
    if len(stem) < 4:
        return 0.95 if len(stem) == 3 and tok.startswith(stem) and len(tok) <= 5 and tok not in STOP else 0.0
    if tok.startswith(stem):
        return 0.97
    if len(stem) >= 5 and stem in tok:
        return 0.93
    if tok in STOP or len(tok) < 4:
        return 0.0
    k = allowed(len(stem)) if len(stem) > 4 else 0.5
    ends = {len(tok)} if len(stem) < 5 else {len(tok), *range(len(stem) - 1, min(len(stem) + 2, len(tok)))}
    best = min(distance(tok[:n], stem, k) for n in ends)
    if best > k or (tok[0] != stem[0] and (best > 1 or len(stem) < 6)):
        return 0.0
    return 0.9 - 0.1 * best


_vocab_cache: dict = {}


def vocab(lang: str) -> dict:
    if lang not in _vocab_cache:
        out = {t: {} for t in TOPICS}
        for lg in dict.fromkeys(("en", lang)):
            skip = {("die",)} if lg == "en" and lang == "de" else set()     # "die" ist im Deutschen nur ein Artikel
            for topic, spec in WORDS.get(lg, {}).items():
                for phrase, weight in re.findall(r"\s*([^:]+):([\d.]+)", spec):
                    key = tuple(tokens(phrase))
                    if key in skip:
                        continue
                    out[topic][key] = max(float(weight), out[topic].get(key, 0))
        _vocab_cache[lang] = out
    return _vocab_cache[lang]


def find_entity(toks: list[str], names: dict[str, str], known) -> tuple[str, int] | tuple[None, int]:
    """names: gefalteter Name → id. Gibt (id, Position) des besten Treffers zurück."""
    grams = [(t, i) for i, t in enumerate(toks)] + [(toks[i] + toks[i + 1], i) for i in range(len(toks) - 1) if not {toks[i], toks[i + 1]} & STOP]
    for g, i in grams:
        g = ALIAS.get(g, g)
        if g in names and not (g == "sage" and toks[i + 1:i + 2] == ["mir"]):
            return names[g], i
    best = (None, -1, 9.0)
    for g, i in grams:
        if len(g) < 3 or g in STOP or known(g):
            continue
        for name, key in names.items():
            if len(name) < 4:
                continue
            k = allowed(max(len(name), len(g)))
            for cand in {g, g[:-1] if g.endswith("s") else g}:
                d = distance(cand, name, k)
                if d <= k and not (cand[0] != name[0] and (d > 1 or len(name) < 5)) and d / len(name) < best[2] and 0.9 - 0.1 * d >= known(cand, True):
                    best = (key, i, d / len(name))
    return best[0], best[1]


def parse(question: str, lang: str, agents: dict, maps: dict, weapons: dict) -> dict:
    toks = tokens(question)[:40]
    voc = vocab(lang)
    stems = {w for words in voc.values() for key in words for w in key if len(w) >= 3}

    def known(tok, near=False):
        """Ist das Wort ein Stichwort? near: wie ähnlich ist es dem ähnlichsten Stichwort?"""
        if near:
            return max(similar(tok, s) for s in stems)
        return any(tok == s or (len(s) >= 4 and tok.startswith(s)) for s in stems)

    agent, ai = find_entity(toks, agents, known)
    mp, mi = find_entity(toks, maps, known)
    weapon, wi = find_entity(toks, weapons, known)
    used = {i for i in (ai, mi, wi) if i >= 0}
    # Ein Wort kann nur eines sein: bei gleicher Stelle gilt Map vor Agent vor Waffe
    if agent and ai == mi:
        agent = None
    if weapon and wi in (ai, mi):
        weapon = None
    rest = [("" if i in used else t) for i, t in enumerate(toks)]

    # Je Wort zählen nur die ähnlichsten Stichwörter. Ein richtig geschriebenes Wort gilt also nie als Tippfehler eines anderen.
    closest = {t: max((similar(t, s) for s in stems), default=0) for t in rest if t}

    def sim(t, w):
        x = similar(t, w)
        return x if x >= min(closest.get(t, 0), 0.93) - 0.04 else 0.0

    score = {}
    for topic, words in voc.items():
        total, taken = 0.0, set()
        for key, weight in sorted(words.items(), key=lambda x: (-len(x[0]), -x[1])):
            for i in range(len(rest) - len(key) + 1):
                span = set(range(i, i + len(key)))
                if span & taken or not all(rest[i + j] for j in range(len(key))):
                    continue
                sims = [sim(rest[i + j], w) for j, w in enumerate(key)]
                if min(sims) > 0:
                    total += weight * min(sims)
                    taken |= span
                    break
        score[topic] = total

    if mp:
        score["map"] += 1.6
    if agent:
        score["agent"] += 1.6
        if score["enemy"] >= 2:
            score["enemy"] += 1
    if weapon:
        score["weapon"] += 3.5
    side = ""
    for name, words in (("attack", ("attack", "angriff", "angreif", "attaqu", "атак")), ("defense", ("defens", "defenc", "defend", "verteidig", "deff", "защит", "оборон"))):
        if any(similar(t, fold(w)) for t in rest if t for w in words):
            side = "" if side else name          # beide genannt = Vergleich
    count = 0
    m = re.search(r"\b(?:letzt|last|dernier|dernier|последн)\w*\s+(\d{1,3})\b", " ".join(toks)) or \
        re.search(r"\b(\d{1,3})\s+(?:letzt|last|dernier|последн)\w*", " ".join(toks))
    if m and int(m.group(1)) >= 1:
        count = min(int(m.group(1)), 500)
        score["last"] = 0
    ranked = sorted(TOPICS, key=lambda t: -score[t])
    top = ranked[0] if score[ranked[0]] >= MIN_SCORE else ""
    also = [t for t in ranked[1:4] if top and score[t] >= MIN_SCORE and score[t] >= 0.5 * score[top]]
    if top == "rank":       # "Wann steige ich auf?" fragt nicht nach der Tageszeit
        also = [t for t in also if t != "time"]
    metric = next((k for k in ("kast", "adr", "acs", "kda", "kd") if any(similar(t, k) for t in rest if t)), "")
    if not metric and any(similar(t, w) for t in rest if t for w in ("damage", "schaden", "degat", "урон")):
        metric = "adr"
    lose = any(similar(t, fold(w)) for t in rest if t for w in ("schlecht", "verlier", "worst", "bad", "lose", "losing", "pire", "perd", "худш", "проигр", "bannen", "meiden"))
    def says(*words):
        return any(sim(t, fold(w)) for t in rest if t for w in words)

    kinds = {"smoke": ("smoke", "rauch", "fumée", "fumigène", "смок"), "flash": ("flash", "blend", "флеш"), "trap": ("trap", "falle", "fallen", "draht", "tripwire", "turret", "kamera", "camera", "piège", "ловушк"),
             "recon": ("recon", "drone", "drohne", "aufklärung", "pfeil", "дрон"), "damage": ("molly", "granate", "молик"), "ult": ("ulti", "ultimate", "ult", "ульт")}
    blame = says("problem", "schuld", "fault", "blame", "carry", "schwächer", "schwach", "stärker", "stärkst", "faute", "problème", "weaker", "stronger", "виноват", "вина", "проблем", "слабе", "сильне") \
        or bool({fold(w) for w in ("besser", "schlechter", "better", "worse", "liegt", "im", "meilleur", "лучше", "хуже")} & set(rest))
    return {"topic": top, "blame": blame, "util": next((k for k, w in kinds.items() if says(*w)), ""), "pause": says("pause", "break", "aufhören", "stop", "перерыв", "arrêter", "tilt", "тильт"),
            "when": says("wann", "when", "quand", "когда", "steig", "aufstieg", "aufsteig", "rankup", "monter", "апнуть", "promote") or "wann" in rest or "when" in rest,
            "dying": score["deaths"] > 0 or score["enemy"] >= 2, "score": score, "agent": agent, "map": mp, "weapon": weapon, "side": side, "count": count,
            "also": also, "metric": metric, "negative": lose}


# ================================================================== Auswertungen
def block(rows: list[dict]) -> dict:
    s = {k: sum(r[k] or 0 for r in rows) for k in SUMS}
    n = len(rows)
    return dict(derived(s), n=n, wins=s["won"], wr=100 * s["won"] / n if n else 0, fk=s["fk"], fd=s["fd"],
                kills=s["kills"], deaths=s["deaths"], rounds=s["rounds"])


class Answer:
    """Baut die Antwort. rows: eigene Matches (neu → alt) nach Filter; raw(match_id) liefert die Rohdaten."""

    def __init__(self, svc, p: dict, rows: list[dict], base: list[dict], raw, queue: str, limit: int = 50):
        self.svc, self.p, self.rows, self.base, self.raw, self.queue = svc, p, rows, base, raw, queue
        self.limit = limit
        self.lang, self.content, self.me = svc.lang, svc.content, svc.client.puuid
        self.title, self.lines, self.table, self.link, self.used = "", [], None, None, len(rows)
        self.replays = False
        self._ev = None

    def T(self, key, **kw):
        return tr(self.lang, key, **kw)

    def N(self, x, d=0):
        return nf(self.lang, x, d)

    def pct(self, a, b):
        return self.N(100 * a / b) + " %" if b else "–"

    def mapname(self, k):
        return self.content.map(k)["name"]

    def agentname(self, k):
        return self.content.agent(k)["name"]

    def score_of(self, r):
        a, b = (r["score_red"], r["score_blue"]) if r["team"] == "Red" else (r["score_blue"], r["score_red"])
        return f"{a}:{b}"

    def groups(self, key, rows=None):
        g = defaultdict(list)
        for r in (self.rows if rows is None else rows):
            g[r[key]].append(r)
        return {k: block(v) for k, v in g.items()}

    def events(self) -> dict:
        if self._ev is None:
            out = {"deaths": [], "kills": [], "rounds": {"attack": [0, 0], "defense": [0, 0]}}
            rows = self.rows[:MAX_RAW]
            n = 0
            for r in rows:
                md = self.raw(r["match_id"])
                if not md:
                    continue
                n += 1
                ev = extract_events(md, self.me, None, self.p["side"] if self.p["topic"] != "sides" else "")
                out["deaths"] += ev["deaths"]
                out["kills"] += ev["kills"]
                for i, rnd in enumerate(md.get("roundResults") or []):
                    s = out["rounds"]["attack" if attacking_team(rnd.get("roundNum", i)) == r["team"] else "defense"]
                    s[1] += 1
                    s[0] += rnd.get("winningTeam") == r["team"]
            self.used = n
            self._ev = out
        return self._ev

    def look(self, items) -> str:
        """Links auf die neuesten passenden Runden."""
        T = self.T
        return T("Zum Nachschauen: {list}.", list=", ".join(
            f"[[{i['match_id']}:{i['round']}|" + T("{map} Runde {r}", map=self.mapname(i["map_id"]), r=i["round"]) + "]]" for i in items[:3]))

    def stat_table(self, first: str, items: list) -> None:
        T, N = self.T, self.N
        self.table = {"cols": [first, T("Spiele"), T("Siege"), "ACS", "K/D"],
                      "rows": [{"c": [name, str(b["n"]), N(b["wr"]) + " %", N(b["acs"]), N(b["kd"], 2)]} for name, b in items]}

    # ------------------------------------------------------------------ Themen
    def rank_groups(self, key, name, first, best_title, worst_title, none):
        g = self.groups(key)
        items = sorted(g.items(), key=lambda x: -x[1]["n"])
        ok = [x for x in items if x[1]["n"] >= 3]
        T, N = self.T, self.N
        if len(ok) >= 2:
            best = max(ok, key=lambda x: (x[1]["wr"], x[1]["acs"]))
            worst = min(ok, key=lambda x: (x[1]["wr"], x[1]["acs"]))
            order = (worst, best) if self.p["negative"] else (best, worst)
            self.title = T(worst_title if self.p["negative"] else best_title, name=name(order[0][0]))
            self.lines = [T("{name}: {wr} % gewonnen in {n} Matches, K/D {kd}, ACS {acs}.", name=name(k), wr=N(b["wr"]), n=b["n"], kd=N(b["kd"], 2), acs=N(b["acs"]))
                          for k, b in order]
            few = [name(k) for k, b in items if b["n"] < 3]
            if few:
                self.lines.append(T("Mit weniger als 3 Matches nicht gewertet: {list}.", list=", ".join(few[:6])))
        else:
            self.title = none
        self.stat_table(first, [(name(k), b) for k, b in items[:10]])

    def t_map(self):
        T, N, p = self.T, self.N, self.p
        if not p["map"]:
            return self.rank_groups("map_id", self.mapname, T("Map"), T("Am besten läuft es auf {name}"), T("Am schwächsten läuft es auf {name}"),
                                    T("Für einen Vergleich brauchst du mindestens zwei Maps mit je 3 Matches"))
        name = self.mapname(p["map"])
        me = block(self.rows)
        other = [r for r in self.base if r["map_id"].lower() != p["map"] and p["agent"] in (None, r["agent"])]
        self.title = T("{name}: {w} von {n} Matches gewonnen ({wr} %)", name=name, w=me["wins"], n=me["n"], wr=N(me["wr"]))
        if len(other) >= 3:
            o = block(other)
            self.lines.append(T("Auf den anderen Maps gewinnst du {wr} %. K/D {a} gegenüber {b}, ACS {c} gegenüber {d}.",
                                wr=N(o["wr"]), a=N(me["kd"], 2), b=N(o["kd"], 2), c=N(me["acs"]), d=N(o["acs"])))
        self.side_lines()
        self.death_lines(2)
        g = self.groups("agent")
        self.stat_table(T("Agent"), [(self.agentname(k), b) for k, b in sorted(g.items(), key=lambda x: -x[1]["n"])[:6]])
        self.link = ["analysis", "deaths"]

    def t_agent(self):
        T, N, p = self.T, self.N, self.p
        if not p["agent"]:
            self.rank_groups("agent", self.agentname, T("Agent"), T("Am besten läuft {name}"), T("Am schwächsten läuft {name}"),
                             T("Für einen Vergleich brauchst du mindestens zwei Agenten mit je 3 Matches"))
            self.link = ["analysis", "coach"]
            return
        name, me = self.agentname(p["agent"]), block(self.rows)
        self.title = T("{name}: {w} von {n} Matches gewonnen ({wr} %)", name=name, w=me["wins"], n=me["n"], wr=N(me["wr"]))
        other = [r for r in self.base if r["agent"] != p["agent"] and p["map"] in (None, r["map_id"].lower())]
        if len(other) >= 3:
            o = block(other)
            self.lines.append(T("Mit deinen anderen Agenten gewinnst du {wr} %. K/D {a} gegenüber {b}, ACS {c} gegenüber {d}.",
                                wr=N(o["wr"]), a=N(me["kd"], 2), b=N(o["kd"], 2), c=N(me["acs"]), d=N(o["acs"])))
        self.coach_lines("weaknesses", 2)
        self.stat_table(T("Map"), [(self.mapname(k), b) for k, b in sorted(self.groups("map_id").items(), key=lambda x: -x[1]["n"])[:8]])
        self.link = ["analysis", "coach"]

    def coach_lines(self, kind, n):
        d = self.svc.coach(self.p["agent"] or "", self.queue, 100)
        if d.get("empty"):
            return None
        for i in d[kind][:n]:
            self.lines.append(f"{i['title']}: {i['text']}")
        return d

    def t_tips(self, kind="weaknesses"):
        T = self.T
        d = self.coach_lines(kind, 3)
        name = (d or {}).get("agent", {}).get("name", "")
        self.used = (d or {}).get("me", {}).get("matches", 0)
        if not self.lines:
            self.title = T("Mit {name} sticht gerade keine Schwäche heraus", name=name) if kind == "weaknesses" else T("Mit {name} sticht noch keine Stärke heraus", name=name)
        else:
            self.title = T("Daran kannst du mit {name} arbeiten", name=name) if kind == "weaknesses" else T("Das kannst du mit {name} gut", name=name)
        if not self.p["agent"] and name:
            self.lines.append(T("Das gilt für deinen meistgespielten Agenten. Nenn einen anderen Agenten in der Frage, um ihn zu prüfen."))
        self.link = ["analysis", "coach"]

    def t_strong(self):
        self.t_tips("strengths")

    def halves(self):
        n = min(10, len(self.rows) // 2)
        return self.rows[:n], self.rows[n:n + 20]

    def t_aim(self):
        T, N = self.T, self.N
        me = block(self.rows)
        if me["hs_pct"] is None:
            self.title = T("Für die Headshot-Quote fehlen noch Treffer-Daten")
            return
        self.title = T("{p} % deiner Treffer gehen an den Kopf", p=N(me["hs_pct"], 1))
        new, old = self.halves()
        if len(new) >= 5:
            a, b = block(new)["hs_pct"], block(old)["hs_pct"]
            if a is not None and b is not None:
                self.lines.append((T("Zuletzt {a} % in {n} Matches, davor {b} %. Das wird besser.", a=N(a, 1), n=len(new), b=N(b, 1)) if a - b >= 2 else
                                   T("Zuletzt {a} % in {n} Matches, davor {b} %. Das ist gesunken.", a=N(a, 1), n=len(new), b=N(b, 1)) if b - a >= 2 else
                                   T("Zuletzt {a} % in {n} Matches, davor {b} %. Das ist etwa gleich.", a=N(a, 1), n=len(new), b=N(b, 1))))
        ref = self.lobby("hs")
        if ref is not None:
            self.lines.append(T("Die anderen Spieler in deinen Lobbys kommen auf {b}.", b=N(ref, 1) + " %"))
        g = [(self.agentname(k), b) for k, b in sorted(self.groups("agent").items(), key=lambda x: -x[1]["n"]) if b["hs_pct"] is not None]
        self.table = {"cols": [T("Agent"), T("Spiele"), "HS %"], "rows": [{"c": [k, str(b["n"]), N(b["hs_pct"], 1) + " %"]} for k, b in g[:8]]}
        self.link = ["analysis", "coach"]

    def lobby(self, metric):
        """Schnitt aller anderen Spieler in denselben Matches."""
        ids = [r["match_id"] for r in self.rows[:MAX_RAW]]
        if not ids:
            return None
        s = self.svc.db.one(f"SELECT {', '.join(f'SUM({k}) AS {k}' for k in SUMS)} FROM match_players WHERE puuid <> ? AND match_id IN"
                            f" ({','.join('?' * len(ids))})", [self.me] + ids)
        if not s or not s["rounds"]:
            return None
        return derived({k: v or 0 for k, v in s.items()})[{"hs": "hs_pct", "kd": "kd", "kda": "kd", "acs": "acs", "adr": "adr", "kast": "kast_pct"}[metric]]

    def side_lines(self):
        """Gewonnene Runden je Seite. Gibt die schwächere Seite zurück, wenn der Unterschied deutlich ist."""
        T = self.T
        r = self.events()["rounds"]
        a, d = r["attack"], r["defense"]
        if min(a[1], d[1]) < 12:
            return ""
        self.lines.append(T("Runden gewonnen: {a} im Angriff, {d} in der Verteidigung.", a=self.pct(*a), d=self.pct(*d)))
        diff = a[0] / a[1] - d[0] / d[1]
        return "" if abs(diff) < 0.08 else "defense" if diff > 0 else "attack"

    def death_lines(self, limit):
        """Die auffälligsten Muster bei den Toden, stärkstes zuerst."""
        T, N = self.T, self.N
        dd = self.events()["deaths"]
        n = len(dd)
        if n < 8:
            return
        gun = [d for d in dd if d["dtype"] == "Weapon"]
        alone = [d for d in dd if not d.get("traded")]
        early = [d for d in dd if d["time_s"] < 20]
        first = [d for d in dd if d["first"]]
        far = [d for d in gun if d["dist"] is not None and d["dist"] > 25]
        late = [d for d in dd if d["planted"] and d["side"] == "attack"]
        found = [
            (len(alone) / n / 0.8, T("{p} deiner Tode wurden nicht getradet. Spiel näher an einem Mitspieler.", p=self.pct(len(alone), n)), alone),
            (len(early) / n / 0.3, T("{p} deiner Tode fallen in die ersten 20 Sekunden der Runde.", p=self.pct(len(early), n)), early),
            (len(first) / n / 0.17, T("Bei {p} deiner Tode warst du der Erste, der in der Runde stirbt.", p=self.pct(len(first), n)), first),
            (len(far) / max(len(gun), 1) / 0.28, T("{p} deiner Waffen-Tode passieren auf über 25 Meter.", p=self.pct(len(far), len(gun))), far),
            (len(late) / n / 0.2, T("{p} deiner Tode passieren im Angriff nach dem Plant.", p=self.pct(len(late), n)), late),
        ]
        found = sorted((f for f in found if f[0] >= 1), key=lambda f: -f[0])[:limit]
        for _, text, items in found:
            self.lines.append(text + (" " + self.look(items) if items and items[0]["match_id"] else ""))
        return found

    def t_deaths(self):
        T, N = self.T, self.N
        dd = self.events()["deaths"]
        if not dd:
            self.title = T("Dazu sind keine Tode gespeichert")
            return
        rounds = sum(self.events()["rounds"][s][1] for s in (("attack", "defense") if not self.p["side"] else (self.p["side"],)))
        self.title = T("Du stirbst in {p} der Runden, im Schnitt nach {s} Sekunden", p=self.pct(len(dd), rounds), s=N(sum(d["time_s"] for d in dd) / len(dd)))
        if not self.death_lines(3):
            self.lines.append(T("Kein Muster sticht deutlich heraus: Trades, Zeitpunkt und Entfernung liegen im üblichen Bereich."))
        c = Counter(weapon_label(d, self.content, self.lang)[1] for d in dd)
        self.table = {"cols": [T("Todesursache"), T("Tode"), T("Anteil")], "rows": [{"c": [k, str(v), self.pct(v, len(dd))]} for k, v in c.most_common(6)]}
        self.link = ["analysis", "deaths"]

    def t_enemy(self):
        T, N, p = self.T, self.N, self.p
        ev = self.events()
        d, k = Counter(x["other_agent"] for x in ev["deaths"]), Counter(x["other_agent"] for x in ev["kills"])
        if not d:
            self.title = T("Dazu sind keine Tode gespeichert")
            return
        if p["enemy"]:
            a, n, m = p["enemy"], d.get(p["enemy"], 0), k.get(p["enemy"], 0)
            self.title = T("Gegen {name}: {k} Kills, {d} Tode", name=self.agentname(a), k=m, d=n)
            mine = [x for x in ev["deaths"] if x["other_agent"] == a]
            c = Counter(weapon_label(x, self.content, self.lang)[1] for x in mine)
            if mine:
                self.lines.append(T("Meistens stirbst du dabei durch: {list}.", list=", ".join(f"{x} ({y})" for x, y in c.most_common(3))))
                self.lines.append(self.look(mine))
        else:
            top = d.most_common(1)[0]
            self.title = T("Am häufigsten tötet dich {name}: {n}-mal", name=self.agentname(top[0]), n=top[1])
            hard = [(a, k.get(a, 0) / n) for a, n in d.items() if n >= 8]
            if hard:
                w = min(hard, key=lambda x: x[1])
                self.lines.append(T("Das schlechteste Verhältnis hast du gegen {name}: {kd} Kills pro Tod.", name=self.agentname(w[0]), kd=N(w[1], 2)))
            self.lines.append(T("Beliebte Agenten stehen oben, weil sie dir öfter begegnen. Aussagekräftiger ist die Spalte K/D."))
        self.table = {"cols": [T("Agent"), T("Tode"), "Kills", "K/D"],
                      "rows": [{"c": [self.agentname(a), str(n), str(k.get(a, 0)), N(k.get(a, 0) / n, 2)]} for a, n in d.most_common(8)]}
        self.link = ["analysis", "deaths"]

    def t_weapon(self):
        T, N, p = self.T, self.N, self.p
        ev = self.events()
        gk, gd = ([x for x in ev[s] if x["dtype"] == "Weapon"] for s in ("kills", "deaths"))
        k, d = Counter(x["item"] for x in gk), Counter(x["item"] for x in gd)
        name = lambda i: self.content.weapons.get(i, T("Waffe"))   # noqa: E731
        hs = lambda i, xs: self.pct(sum(1 for x in xs if x["item"] == i and x["hs"]), sum(1 for x in xs if x["item"] == i))   # noqa: E731
        if not k and not d:
            self.title = T("Dazu sind keine Kills gespeichert")
            return
        if p["weapon"]:
            i = p["weapon"]
            self.title = T("{name}: {k} Kills, {d}-mal daran gestorben", name=name(i), k=k.get(i, 0), d=d.get(i, 0))
            if k.get(i):
                self.lines.append(T("Das sind {p} deiner Waffen-Kills. Bei {h} davon war ein Kopftreffer dabei.", p=self.pct(k[i], len(gk)), h=hs(i, gk)))
                ds = [x["dist"] for x in gk if x["item"] == i and x["dist"] is not None]
                if ds:
                    self.lines.append(T("Deine Kills damit fallen im Schnitt auf {m} Meter.", m=N(sum(ds) / len(ds))))
        else:
            if k and not (p["dying"] and d):
                self.title = T("Die meisten Kills machst du mit: {name} ({n})", name=name(k.most_common(1)[0][0]), n=k.most_common(1)[0][1])
            if d:
                w = d.most_common(1)[0]
                self.lines.append(T("Am häufigsten stirbst du durch: {name} ({n}).", name=name(w[0]), n=w[1]))
                if not self.title:
                    self.title = self.lines.pop().rstrip(".")
                    self.lines.append(T("Das sind {p} deiner Tode durch Waffen.", p=self.pct(w[1], len(gd))))
            if not p["dying"]:
                self.lines.append(T("Die Zahlen zeigen nicht, wie oft du eine Waffe benutzt hast. Viele Kills heißen also nicht automatisch, dass sie dir am besten liegt."))
        both = Counter(k) + Counter(d)
        self.table = {"cols": [T("Waffe"), "Kills", T("mit Kopftreffer"), T("Tode dadurch")],
                      "rows": [{"c": [name(i), str(k.get(i, 0)), hs(i, gk), str(d.get(i, 0))]} for i, _ in both.most_common(8)]}
        self.link = ["analysis", "deaths"]

    def t_sides(self):
        T, N = self.T, self.N
        ev = self.events()
        weak = self.side_lines()
        self.title = T("Im Angriff läuft es deutlich besser") if weak == "defense" else T("In der Verteidigung läuft es deutlich besser") if weak == "attack" \
            else T("Beide Seiten laufen bei dir etwa gleich gut") if self.lines else T("Für einen Vergleich der Seiten fehlen noch Runden")
        rows = []
        for s, label in (("attack", T("Angriff")), ("defense", T("Verteidigung"))):
            k, d = (sum(1 for x in ev[z] if x["side"] == s) for z in ("kills", "deaths"))
            f = sum(1 for x in ev["deaths"] if x["side"] == s and x["first"])
            rows.append({"c": [label, self.pct(*ev["rounds"][s]), N(k / d, 2) if d else "–", str(f)]})
        self.lines = self.lines[1:] if self.lines else self.lines
        want = self.p["side"] or weak
        dd = [x for x in ev["deaths"] if x["side"] == want] if want else []
        if len(dd) >= 8:
            alone, early = [x for x in dd if not x.get("traded")], [x for x in dd if x["time_s"] < 20]
            label = T("In der Verteidigung") if want == "defense" else T("Im Angriff")
            self.lines.append(T("{side}: {a} deiner Tode ohne Trade, {b} in den ersten 20 Sekunden.", side=label, a=self.pct(len(alone), len(dd)), b=self.pct(len(early), len(dd))))
            self.lines.append(self.look(early or alone))
        self.table = {"cols": [T("Seite"), T("Runden gewonnen"), "K/D", "First Deaths"], "rows": rows}
        self.link = ["analysis", "deaths"]

    def t_clutch(self):
        import json
        T = self.T
        from .clutch import summary
        found = {c["match_id"]: json.loads(c["data"]) for c in self.svc.db.q("SELECT match_id, data FROM clutches WHERE puuid = ?", (self.me,))}
        rows = [{"match_id": r["match_id"], "map": self.mapname(r["map_id"]), "start_ms": r["start_ms"], "list": found[r["match_id"]]} for r in self.rows if r["match_id"] in found]
        c = summary(rows)
        self.used = len(rows)
        if not c["n"]:
            self.title = T("In diesen Matches warst du nie der Letzte deines Teams")
            return
        self.title = T("{w} von {n} Clutches gewonnen ({p} %)", w=c["won"], n=c["n"], p=c["rate"])
        if c["recent"]:
            self.lines.append(T("Zuletzt gewonnen: {list}.", list=", ".join(f"[[{x['match_id']}:{x['round']}|{x['map']} 1v{x['vs']}]]" for x in c["recent"])))
        self.table = {"cols": [T("Situation"), T("erreicht"), T("gewonnen")], "rows": [{"c": [f"1v{b['vs']}", str(b["n"]), str(b["won"])]} for b in c["by"] if b["n"]]}
        self.link = ["profile", "overview"]

    def t_rank(self):
        T, N = self.T, self.N
        self.used = 0
        rr = self.svc.db.q("SELECT * FROM rr_updates WHERE puuid = ? ORDER BY start_ms DESC LIMIT 60", (self.me,))
        if not rr:
            self.title = T("Es sind noch keine RR-Daten gespeichert")
            return
        now = rr[0]
        tier = self.content.tier(now["tier_after"])["name"]
        self.title = T("Du stehst auf {rank} mit {rr} RR", rank=tier, rr=now["rr_after"])
        last = rr[:30]
        win, loss = [u["rr_earned"] for u in last if u["rr_earned"] > 0], [u["rr_earned"] for u in last if u["rr_earned"] < 0]
        avg = sum(u["rr_earned"] for u in last) / len(last)
        if win and loss:
            self.lines.append(T("In den letzten {n} Ranglisten-Matches gab es im Schnitt {a} RR pro Sieg und {b} RR pro Niederlage.", n=len(last), a="+" + N(sum(win) / len(win)), b="−" + N(-sum(loss) / len(loss))))
        if 2 < now["tier_after"] < 24 and win:
            need = max(100 - now["rr_after"], 1)
            gain = sum(win) / len(win)
            self.lines.append(T("Bis zum nächsten Rang fehlen {x} RR, das sind etwa {n} Siege mehr als Niederlagen.", x=need, n=max(1, round(need / gain + .49))))
            if avg >= 1:
                verdict = T("Wenn es so weiterläuft, steigst du in etwa {n} Matches auf", n=max(1, round(need / avg + .49)))
            elif avg <= -1:
                verdict = T("So wie es gerade läuft, steigst du nicht auf: Im Schnitt verlierst du RR")
            else:
                verdict = T("Gerade kommst du kaum voran: Siege und Niederlagen gleichen sich bei den RR aus")
            if self.p["when"]:      # gefragt war nach dem Aufstieg, also steht das oben
                self.lines.insert(0, self.title + ".")
                self.title = verdict
            else:
                self.lines.append(verdict + ".")
        self.link = ["profile", "overview"]

    def t_mates(self):
        T, N = self.T, self.N
        if self.p["blame"]:
            return self.t_blame()
        d = self.svc.teammates(self.queue, self.p["count"] or 200)
        party = [c for c in d.get("party", []) if c["name"]] if not d.get("empty") else []
        self.used = d.get("matches", 0)
        if not party:
            self.title = T("Es sind noch keine festen Mitspieler gespeichert")
            return
        ok = [c for c in party if c["party_games"] >= 3]
        if ok:
            best = max(ok, key=lambda c: (c["wr_with"], c["together"]))
            worst = min(ok, key=lambda c: (c["wr_with"], -c["together"]))
            x = worst if self.p["negative"] else best
            self.title = (T("Am seltensten gewinnst du mit {name}: {wr} %", name=x["name"], wr=x["wr_with"]) if self.p["negative"] else
                          T("Am häufigsten gewinnst du mit {name}: {wr} %", name=x["name"], wr=x["wr_with"]))
        else:
            self.title = T("Am meisten spielst du mit {name}", name=party[0]["name"])
        if d.get("solo"):
            self.lines.append(T("Allein gewinnst du {wr} % ({n} Matches), insgesamt {all} %.", wr=d["solo"]["wr"], n=d["solo"]["n"], all=d["overall"]["wr"]))
        self.mate_table(party)
        self.link = ["profile", "mates"]

    def mate_table(self, party):
        """Beide Seiten in denselben Matches, sonst wäre der Vergleich unfair."""
        T, N = self.T, self.N
        self.table = {"cols": [T("Mitspieler"), T("Spiele"), T("Siege"), T("ACS Mitspieler"), T("dein ACS"), T("K/D Mitspieler"), T("deine K/D")],
                      "rows": [{"c": [c["name"], str(c["together"]), f"{c['wr_with']} %", N(c["their_stats"]["acs"]), N(c["my_stats"]["acs"]),
                                      N(c["their_stats"]["kd"], 2), N(c["my_stats"]["kd"], 2)]} for c in party[:8]]}

    def t_blame(self):
        """Liegt es an den Mitspielern? Ich, meine Mitspieler und die Gegner im Vergleich, dazu mein Platz im Team."""
        T, N = self.T, self.N
        self.link = ["profile", "mates"]
        mine = {r["match_id"]: r for r in self.rows}
        ids, by = list(mine), defaultdict(list)
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for o in self.svc.db.q(f"SELECT * FROM match_players WHERE match_id IN ({','.join('?' * len(part))})", part):
                by[o["match_id"]].append(o)
        acs = lambda o: o["score"] / max(o["rounds"], 1)   # noqa: E731
        groups = {k: [] for k in ("me", "mates", "foes", "party", "random", "me_l", "mates_l", "foes_l")}
        places, places_l = [], []
        for mid, r in mine.items():
            team = [o for o in by[mid] if o["team"] == r["team"] and o["puuid"] != self.me]
            foes = [o for o in by[mid] if o["team"] != r["team"]]
            if not team or not foes or len(foes) > 5:       # Deathmatch und Ähnliches hat keine Teams
                continue
            lost = not r["won"] and r["score_red"] != r["score_blue"]
            place = 1 + sum(1 for o in team if acs(o) > acs(r))
            places.append(place)
            groups["me"].append(r)
            groups["mates"] += team
            groups["foes"] += foes
            for o in team:
                groups["party" if r["party"] and o["party"] == r["party"] else "random"].append(o)
            if lost:
                places_l.append(place)
                groups["me_l"].append(r)
                groups["mates_l"] += team
                groups["foes_l"] += foes
        self.used = len(places)
        if len(places) < 3:
            self.title = T("Dafür sind noch zu wenige Team-Matches gespeichert")
            return
        b = {k: block(v) for k, v in groups.items() if v}
        me, mates, foes = b["me"]["acs"], b["mates"]["acs"], max(b["foes"]["acs"], 1)
        weak_mates, weak_me = mates / foes < 0.95, me / foes < 0.95
        self.title = T("Teilweise ja: Du hältst mit den Gegnern mit, deine Mitspieler im Schnitt nicht") if weak_mates and not weak_me else \
            T("Nicht nur: Du und deine Mitspieler liegt beide unter den Gegnern") if weak_mates else \
            T("Eher nicht: Deine Mitspieler halten mit den Gegnern mit, du liegst darunter") if weak_me else \
            T("Nein: Deine Mitspieler halten mit den Gegnern mit, du bist aber deutlich stärker") if mates < 0.85 * me else \
            T("Nein: Du und deine Mitspieler haltet beide mit den Gegnern mit")
        self.lines.append(T("ACS im Schnitt: du {a}, deine Mitspieler {b}, die Gegner {c}.", a=N(me), b=N(mates), c=N(foes)))
        n = len(places)
        self.lines.append(T("Du warst in {k} von {n} Matches der Beste deines Teams, im Schnitt auf Platz {p} von 5.", k=places.count(1), n=n, p=N(sum(places) / n, 1)))
        if len(places_l) >= 3:
            self.lines.append(T("In deinen {n} Niederlagen: du {a}, Mitspieler {b}, Gegner {c}. Dabei warst du {k}-mal der Beste deines Teams.",
                                n=len(places_l), a=N(b["me_l"]["acs"]), b=N(b["mates_l"]["acs"]), c=N(b["foes_l"]["acs"]), k=places_l.count(1)))
        if len(groups["party"]) >= 5 and len(groups["random"]) >= 5:
            self.lines.append(T("Deine festen Mitspieler kommen auf {a} ACS, zugeloste auf {b}.", a=N(b["party"]["acs"]), b=N(b["random"]["acs"])))
        d = self.svc.teammates(self.queue, self.p["count"] or self.limit)
        party = [c for c in d.get("party", []) if c["name"] and c["their_stats"]] if not d.get("empty") else []
        ok = [(c, c["their_stats"]["acs"] / max(c["my_stats"]["acs"], 1)) for c in party if c["together"] >= FEW]
        fmt = lambda xs: ", ".join(T("{name} ({a}, du {b})", name=c["name"], a=N(c["their_stats"]["acs"]), b=N(c["my_stats"]["acs"])) for c, _ in xs)   # noqa: E731
        low, high = sorted((x for x in ok if x[1] < 0.85), key=lambda x: x[1]), sorted((x for x in ok if x[1] > 1.05), key=lambda x: -x[1])
        if low:
            self.lines.append(T("Deutlich weniger ACS als du in denselben Matches: {list}.", list=fmt(low)))
        if high:
            self.lines.append(T("Mehr ACS als du in denselben Matches: {list}.", list=fmt(high)))
        self.lines.append(T("ACS misst vor allem Kills und Schaden. Wer Smokes, Heilung oder Infos liefert, steht hier schlechter da, als er dem Team hilft."))
        if party:
            self.mate_table(party)

    def t_trend(self):
        T, N = self.T, self.N
        new, old = self.halves()
        if len(new) < 5:
            self.title = T("Für einen Vergleich brauchst du mindestens 10 Matches")
            return
        a, b = block(new), block(old)
        self.used = len(new) + len(old)
        up = (a["acs"] > b["acs"] * 1.08) + (a["kd"] > b["kd"] * 1.08)
        down = (a["acs"] < b["acs"] * 0.92) + (a["kd"] < b["kd"] * 0.92)
        self.title = T("Ja, du spielst zuletzt besser") if up and not down else T("Zuletzt spielst du schwächer als vorher") if down and not up else T("Du spielst etwa auf dem gleichen Niveau wie vorher")
        self.lines.append(T("Verglichen sind deine letzten {n} Matches mit den {m} davor.", n=len(new), m=len(old)))
        row = lambda name, k, d, u="": {"c": [name, N(b[k], d) + u if b[k] is not None else "–", N(a[k], d) + u if a[k] is not None else "–"]}   # noqa: E731
        self.table = {"cols": [T("Kennzahl"), T("davor"), T("zuletzt")],
                      "rows": [row("ACS", "acs", 0), row("K/D", "kd", 2), row("ADR", "adr", 0), row("HS %", "hs_pct", 1, " %"), row("KAST", "kast_pct", 0, " %"), row(T("Siege"), "wr", 0, " %")]}
        self.link = ["analysis", "coach"]

    def t_today(self):
        T, N = self.T, self.N
        d = self.svc.today()
        if d.get("empty"):
            self.used, self.title = 0, T("Heute ist noch kein Match gespeichert")
            return
        self.used = d["n"]
        self.title = T("Heute: {w} Siege, {l} Niederlagen", w=d["wins"], l=d["losses"])
        if d["rr"] is not None:
            self.lines.append(T("RR heute: {rr}.", rr=("+" if d["rr"] > 0 else "−" if d["rr"] < 0 else "±") + str(abs(d["rr"]))))
        self.lines.append(T("K/D {a}, ACS {b}.", a=N(d["kd"], 2), b=N(d["acs"])) + (" " + T("Davor waren es K/D {a} und ACS {b}.", a=N(d["kd_avg"], 2), b=N(d["acs_avg"])) if d["kd_avg"] else ""))
        if d["hint"]:
            self.lines.append(d["hint"])

    def match_table(self, rows):
        T, N = self.T, self.N
        self.table = {"cols": [T("Map"), T("Agent"), T("Ergebnis"), "K/D/A", "ACS"],
                      "rows": [{"match_id": r["match_id"], "c": [self.mapname(r["map_id"]), self.agentname(r["agent"]), self.score_of(r), f"{r['kills']}/{r['deaths']}/{r['assists']}", N(derived(r)["acs"])]} for r in rows]}

    def t_best(self):
        T = self.T
        full = [r for r in self.rows if r["rounds"] >= 13]
        if not full:
            self.title = T("Dazu gibt es noch kein volles Match")
            return
        top = max(full, key=lambda r: (derived(r)["acs"], r["kills"]))
        k = max(full, key=lambda r: (r["kills"], -r["rounds"]))
        self.title = T("Dein bestes Match: {map} mit {name}, ACS {acs}", map=self.mapname(top["map_id"]), name=self.agentname(top["agent"]), acs=derived(top)["acs"])
        self.lines.append(T("Die meisten Kills waren {k} auf {map}.", k=k["kills"], map=self.mapname(k["map_id"])))
        aces = sum(r["aces"] for r in full)
        self.lines.append(T("Aces in diesen Matches: {n}.", n=aces))
        self.match_table(sorted(full, key=lambda r: -derived(r)["acs"])[:5])
        self.link = ["profile", "fame"]

    def t_last(self):
        T, N = self.T, self.N
        r = self.rows[0]
        d, rest = derived(r), self.rows[1:31]
        self.used = 1
        a, b = (int(x) for x in self.score_of(r).split(":"))
        self.title = T("Zuletzt auf {map}: {score}, gewonnen", map=self.mapname(r["map_id"]), score=f"{a}:{b}") if a > b else \
            T("Zuletzt auf {map}: {score}, verloren", map=self.mapname(r["map_id"]), score=f"{a}:{b}") if a < b else \
            T("Zuletzt auf {map}: {score}, unentschieden", map=self.mapname(r["map_id"]), score=f"{a}:{b}")
        if len(rest) >= 5:
            o = block(rest)
            self.lines.append(T("K/D {a} (sonst {b}), ACS {c} (sonst {d}).", a=N(d["kd"], 2), b=N(o["kd"], 2), c=N(d["acs"]), d=N(o["acs"])))
        self.match_table([r])

    def t_entry(self):
        T, N = self.T, self.N
        b = block(self.rows)
        n = b["fk"] + b["fd"]
        if not n:
            self.title = T("Dazu sind noch keine Eröffnungsduelle gespeichert")
            return
        self.title = T("{p} deiner Eröffnungsduelle gewonnen", p=self.pct(b["fk"], n))
        self.lines.append(T("{fk}-mal hast du den ersten Kill der Runde gemacht, {fd}-mal bist du als Erster gestorben. Das sind {x} Duelle pro Match.", fk=b["fk"], fd=b["fd"], x=N(n / b["n"], 1)))
        first = [d for d in self.events()["deaths"] if d["first"]]
        if first:
            self.lines.append(self.look(first))
        g = sorted(self.groups("agent").items(), key=lambda x: -x[1]["n"])[:8]
        self.table = {"cols": [T("Agent"), "First Kills", "First Deaths", T("gewonnen")],
                      "rows": [{"c": [self.agentname(k), str(x["fk"]), str(x["fd"]), self.pct(x["fk"], x["fk"] + x["fd"])]} for k, x in g]}
        self.link = ["analysis", "deaths"]

    @staticmethod
    def after_losses(rows, k):
        """rows alt → neu. Matches direkt nach k Niederlagen am Stück (ohne lange Pause dazwischen) und alle übrigen."""
        from .insights import TILT_GAP
        lost = lambda r: not r["won"] and r["score_red"] != r["score_blue"]   # noqa: E731
        after, rest = [], []
        for i, r in enumerate(rows):
            chain = rows[i - k:i + 1] if i >= k else []
            hit = chain and all(lost(x) for x in chain[:-1]) and all(b["start_ms"] - a["start_ms"] < TILT_GAP for a, b in zip(chain, chain[1:]))
            (after if hit else rest).append(r)
        return after, rest

    def t_streak(self):
        T, N = self.T, self.N
        rows = self.rows[::-1]
        best = worst = cur = 0
        for r in rows:
            draw = r["score_red"] == r["score_blue"]
            cur = 0 if draw else (cur + 1 if cur > 0 else 1) if r["won"] else (cur - 1 if cur < 0 else -1)
            best, worst = max(best, cur), min(worst, cur)
        now = T("Aktuell: {n} Siege in Folge", n=cur) if cur > 1 else T("Aktuell: {n} Niederlagen in Folge", n=-cur) if cur < -1 else T("Aktuell keine Serie")
        verdict, note = "", []
        two, one = self.after_losses(rows, 2), self.after_losses(rows, 1)
        if len(two[0]) < 5:
            note.append(T("Direkt nach zwei Niederlagen am Stück hast du erst {n}-mal weitergespielt. Das ist zu wenig für eine Aussage.", n=len(two[0])) if two[0] else
                        T("Direkt nach zwei Niederlagen am Stück hast du in diesen Matches nie ohne längere Pause weitergespielt."))
        for (after, rest), key in ((two, "two"), (one, "one")):
            if len(after) < 5 or len(rest) < 5:
                continue
            a, b = block(after), block(rest)
            kw = dict(a=N(a["wr"]), n=a["n"], b=N(b["wr"]), k=N(a["kd"], 2), l=N(b["kd"], 2))
            note.append(T("Direkt nach zwei Niederlagen gewinnst du {a} % ({n} Matches), sonst {b} %. Deine K/D liegt dann bei {k}, sonst bei {l}.", **kw) if key == "two" else
                        T("Direkt nach einer Niederlage gewinnst du {a} % ({n} Matches), sonst {b} %. Deine K/D liegt dann bei {k}, sonst bei {l}.", **kw))
            loses, weaker = b["wr"] - a["wr"] >= 12, b["kd"] - a["kd"] >= 0.05
            verdict = T("Ja, eine Pause könnte sich lohnen") if loses and weaker else \
                T("Unklar: Du gewinnst dann seltener, spielst selbst aber etwa gleich gut") if loses else T("Eher nicht nötig: Nach Niederlagen spielst du nicht deutlich schlechter")
            if a["n"] < 15:
                note.append(T("Das sind noch wenige Matches, sieh es als Hinweis."))
            break
        runs = T("Längste Siegesserie: {a}, längste Pechsträhne: {b}.", a=best, b=-worst)
        if self.p["pause"]:
            self.title = verdict or T("Das lässt sich aus deinen Matches noch nicht sagen")
            self.lines = note
        else:
            self.title, self.lines = now, [runs] + note

    def t_time(self):
        T = self.T
        parts = [(5, 12, T("morgens (5–12 Uhr)")), (12, 17, T("nachmittags (12–17 Uhr)")), (17, 21, T("abends (17–21 Uhr)")), (21, 29, T("nachts (21–5 Uhr)"))]
        g = defaultdict(list)
        for r in self.rows:
            h = time.localtime(r["start_ms"] / 1000).tm_hour
            h += 24 if h < 5 else 0
            g[next(p[2] for p in parts if p[0] <= h < p[1])].append(r)
        items = [(p[2], block(g[p[2]])) for p in parts if g[p[2]]]
        ok = [x for x in items if x[1]["n"] >= 5]
        if len(ok) >= 2:
            best = max(ok, key=lambda x: (x[1]["wr"], x[1]["acs"]))
            self.title = T("Am besten spielst du {when}", when=best[0])
            self.lines.append(T("Dahinter kann auch etwas anderes stecken, zum Beispiel andere Mitspieler zu dieser Zeit."))
        else:
            self.title = T("Für einen Vergleich brauchst du zwei Tageszeiten mit je 5 Matches")
        self.stat_table(T("Tageszeit"), items)

    def t_win(self):
        T, N = self.T, self.N
        b = block(self.rows)
        self.title = T("{w} von {n} Matches gewonnen ({wr} %)", w=b["wins"], n=b["n"], wr=N(b["wr"]))
        won, lost = [r for r in self.rows if r["won"]], [r for r in self.rows if not r["won"]]
        if len(won) >= 3 and len(lost) >= 3:
            a, c = block(won), block(lost)
            self.lines.append(T("In Siegen hast du K/D {a} und ACS {b}, in Niederlagen K/D {c} und ACS {d}.", a=N(a["kd"], 2), b=N(a["acs"]), c=N(c["kd"], 2), d=N(c["acs"])))
        self.side_lines()
        maps = [(k, x) for k, x in self.groups("map_id").items() if x["n"] >= 3]
        if len(maps) >= 2:
            k, x = min(maps, key=lambda m: (m[1]["wr"], m[1]["acs"]))
            self.lines.append(T("Deine schwächste Map ist {name} mit {wr} % aus {n} Matches.", name=self.mapname(k), wr=N(x["wr"]), n=x["n"]))
        if self.p["negative"]:
            self.death_lines(2)
        self.stat_table(T("Map"), [(self.mapname(k), x) for k, x in sorted(self.groups("map_id").items(), key=lambda m: -m[1]["n"])[:8]])
        self.link = ["profile", "overview"]

    def replay_util(self):
        """Auswertung der Utility-Seite, passend zur Frage. Ohne genannten Agenten zählt der, der die gefragte Fähigkeit am häufigsten hat."""
        p, svc = self.p, self.svc
        page = type(svc).utility.__wrapped__        # ohne Seiten-Cache, der ist für die Utility-Seite selbst
        limit = p["count"] or max(self.limit, 100)
        get = lambda a: page(svc, self.queue, limit, a, "", p["side"], p["map"] or "")   # noqa: E731
        first = get(p["agent"] or "")
        if first.get("empty") or not p["util"] or p["agent"]:
            return first
        for a in first["agents"][:5]:
            d = first if a["id"] == first["agent_id"] else get(a["id"])
            if not d.get("empty") and d["summary"]["by_cat"].get(p["util"]):
                return d
        return first

    def tip_lines(self, d, titles, limit):
        """Hinweise der Utility-Seite: erst was schlecht läuft, dann was gut läuft."""
        T = self.T
        tips = [t for t in d["summary"]["tips"] if titles is None or t["title"] in titles]
        tips.sort(key=lambda t: ("bad", "neutral", "good").index(t["tone"]))
        for t in tips[:limit]:
            where = "" if self.p["side"] or not t.get("side") else (T("Im Angriff") if t["side"] == "attack" else T("In der Verteidigung")) + ": "
            self.lines.append(f"{where}{t['title']}. {t['text']}")
        return tips

    def t_util(self):
        T, N, p = self.T, self.N, self.p
        self.link = ["analysis", "utility"]
        kind = p["util"]
        d = self.replay_util() if kind != "ult" else {"empty": True}
        self.replays = bool(kind and kind != "ult")
        if d.get("empty") and kind and kind != "ult":
            self.used = 0
            self.title = T("Die Replays werden gerade noch ausgewertet") if d.get("reason") == "pending" else T("Das kann ich nur mit Replays beantworten")
            if d.get("reason") != "pending":
                self.lines.append(T("Zu dieser Frage gibt es noch kein ausgewertetes Replay. Unter „Utility“ steht, wie du Replays herunterlädst."))
            return
        if kind == "smoke":
            return self.smokes(d)
        if kind and kind != "ult":
            return self.util_kind(d, kind)
        c = self.svc.coach(p["agent"] or "", self.queue, 100)
        by = {x["key"]: x for x in c.get("comparison", [])} if not c.get("empty") else {}
        u, o = by.get("util_pr"), by.get("ult_pm")
        if not u or u["me"] is None:
            self.title = T("Dazu sind keine Fähigkeiten-Daten gespeichert")
            return
        self.used = c["me"]["matches"]
        name = c["agent"]["name"]
        if kind == "ult":
            self.title = T("{name}: {n} Ultimates pro Match", name=name, n=N(o["me"], 1))
            if o["ref"] is not None:
                self.lines.append(T("Vergleich ({who}): {n} pro Match.", who=c["ref_label"], n=N(o["ref"], 1)))
            return
        if u["ref"]:
            q = u["me"] / u["ref"]
            self.title = T("Mit {name} nutzt du weniger Fähigkeiten als andere", name=name) if q < 0.88 else T("Mit {name} nutzt du mehr Fähigkeiten als andere", name=name) if q > 1.12 else \
                T("Mit {name} nutzt du etwa so viele Fähigkeiten wie andere", name=name)
            self.lines.append(T("Du: {a} pro Runde, Vergleich ({who}): {b}.", a=N(u["me"], 2), b=N(u["ref"], 2), who=c["ref_label"]))
        else:
            self.title = T("{name}: {n} Fähigkeiten pro Runde", name=name, n=N(u["me"], 2))
        if not d.get("empty") and d["agent_id"] == c["agent_id"]:
            self.tip_lines(d, None, 3)

    def smokes(self, d):
        T, N = self.T, self.N
        sm, name = d["summary"]["smoke"], d["agent"]["name"]
        self.used = d["summary"]["matches"]
        if not sm:
            self.title = T("Mit {name} hast du in deinen Replays keine Smokes gesetzt", name=name)
            return
        place = {T("Smokes zu nah am eigenen Team"), T("Smokes ragen aus dem Durchgang")}
        other = {T("Smokes schließen bündig ab"), T("Tode durch eigene Smokes"), T("Kämpfe an deinen Smokes"),
                 T("Smokes kommen oft zu spät"), T("Smokes zu früh weg")}
        tips = self.tip_lines(d, place, 3)
        bad = any(t["tone"] == "bad" for t in tips)
        self.title = T("Mit {name} liegen deine Smokes oft zu nah an deinem Team", name=name) if any(t["title"] == T("Smokes zu nah am eigenen Team") for t in tips) else \
            T("Mit {name} trennen deine Smokes die Teams gut, ragen aber oft aus dem Durchgang", name=name) if bad and sm["between"] >= 55 else \
            T("Mit {name} ragen deine Smokes oft aus dem Durchgang", name=name) if bad else T("Mit {name} liegen deine Smokes meist gut", name=name) if sm["between"] >= 55 else \
            T("Mit {name} liegen deine Smokes gemischt", name=name)
        self.lines.insert(0, T("Von {n} Smokes mit Gefecht in der Runde lagen {a} % zwischen den Teams, {b} % zu nah an deinem Team und {c} % tief beim Gegner.",
                               n=round(sm["n"] * (1 - sm["nocontact"] / 100)), a=sm["between"], b=sm["own"], c=sm["deep"]))
        rows, look = [], []
        for m in d.get("overview", {}).get("maps", []):
            its = [i for i in m["items"] if i["cat"] == "smoke"]
            met = [i for i in its if i.get("verdict") != "nocontact"]
            door = [i for i in its if i.get("edge")]
            if its:
                rows.append({"c": [m["name"], str(len(its)), self.pct(sum(1 for i in met if i.get("verdict") == "between"), len(met)),
                                   f"{sum(1 for i in door if i['edge'] == 'bulge')} / {len(door)}" if door else "–"]})
            look += [{"match_id": m["ids"][i["match"]], "map_id": m["id"], "round": i["round"] + 1} for i in its if (i.get("edge") == "bulge" or i.get("verdict") == "own")
                     and (not self.p["side"] or i["side"] == self.p["side"])]
        self.tip_lines(d, other, 2)
        if bad and look:
            seen, first = set(), []
            for x in look:      # je Runde nur ein Link
                if (x["match_id"], x["round"]) not in seen:
                    seen.add((x["match_id"], x["round"]))
                    first.append(x)
            self.lines.append(self.look(first))
        if rows and not self.p["side"]:
            self.table = {"cols": [T("Map"), "Smokes", T("zwischen den Teams"), T("ragen heraus")], "rows": rows[:8]}

    def util_kind(self, d, kind):
        T, N = self.T, self.N
        name, im = d["agent"]["name"], d["summary"]["impact"].get(kind)
        self.used = d["summary"]["matches"]
        label = d["cat_names"][kind]
        if not im:
            self.title = T("Mit {name} gibt es dazu nichts in deinen Replays: {cat}", name=name, cat=label)
            return
        self.title = T("{cat} mit {name}: Bei {p} % folgt ein Kill deines Teams in der Nähe", cat=label, name=name, p=im["rate"])
        self.lines.append(T("Du setzt {r} pro Runde ein, insgesamt {n}.", r=N(im["per_round"], 2), n=im["n"]) + (
            " " + T("Meistens etwa {s} s nach Rundenbeginn.", s=N(im["median_rt"])) if im["median_rt"] > 0 else ""))
        titles = {"flash": {T("Flashes und Concussions")}, "recon": {T("Aufklärung"), T("Immer dieselbe Stelle")}, "damage": {T("Schadens-Utility sitzt")},
                  "trap": {T("Fallen bringen wenig"), T("Fallen an guten Stellen"), T("Immer dieselbe Stelle"), T("Gestorben, bevor deine Utility wirkt"), T("Deine Fallen arbeiten für dich"), T("Flanke im Angriff offen")}}
        self.tip_lines(d, titles.get(kind, set()), 3)

    def t_value(self):
        T, N, p = self.T, self.N, self.p
        b = block(self.rows)
        m = p["metric"]
        key, dec, unit, name = {"kd": ("kd", 2, "", "K/D"), "kda": ("kd", 2, "", "K/D"), "acs": ("acs", 0, "", "ACS"), "adr": ("adr", 0, "", "ADR"), "kast": ("kast_pct", 0, " %", "KAST")}.get(m, ("acs", 0, "", "ACS"))
        if m:
            self.title = T("Deine {name} liegt bei {v}", name=name, v=N(b[key], dec) + unit) if m in ("kd", "kda", "kast") else T("Dein {name} liegt bei {v}", name=name, v=N(b[key], dec) + unit)
            ref = self.lobby(m)
            if ref is not None:
                self.lines.append(T("Die anderen Spieler in deinen Lobbys kommen auf {b}.", b=N(ref, dec) + unit))
            new, old = self.halves()
            if len(new) >= 5:
                self.lines.append(T("Zuletzt {a} in {n} Matches, davor {b}.", a=N(block(new)[key], dec) + unit, n=len(new), b=N(block(old)[key], dec) + unit))
        else:
            self.title = T("Deine Werte im Schnitt")
        self.gloss = name if m else ""
        self.table = {"cols": ["K/D", "ACS", "ADR", "HS %", "KAST"], "rows": [{"c": [N(b["kd"], 2), N(b["acs"]), N(b["adr"]), (N(b["hs_pct"], 1) + " %") if b["hs_pct"] is not None else "–", N(b["kast_pct"]) + " %"]}]}
        self.link = ["profile", "overview"]

    def run(self) -> dict:
        self.gloss = ""
        getattr(self, "t_" + self.p["topic"])()
        return {"title": self.title, "lines": self.lines, "table": self.table, "link": self.link, "used": self.used, "replays": self.replays, "gloss": self.gloss}


def topic_name(lang: str, topic: str) -> str:
    T = lambda key: tr(lang, key)   # noqa: E731
    return {"map": T("Maps"), "agent": T("Agenten"), "aim": T("Headshot-Quote"), "deaths": T("Tode"), "enemy": T("Gegnerische Agenten"), "weapon": T("Waffen"),
            "sides": T("Angriff und Verteidigung"), "clutch": T("Clutches"), "rank": T("Rang und RR"), "mates": T("Mitspieler"), "trend": T("Entwicklung"),
            "tips": T("Was du üben kannst"), "strong": T("Deine Stärken"), "today": T("Heute"), "best": T("Beste Matches"), "last": T("Letztes Match"),
            "entry": T("Eröffnungsduelle"), "streak": T("Serien und Pausen"), "time": T("Tageszeit"), "win": T("Siege und Niederlagen"), "util": T("Fähigkeiten"),
            "value": T("Kennzahlen")}[topic]


# Themen, bei denen eine genannte Map oder ein Agent, eine Seite oder eine Anzahl wirklich filtert
NO_MAP = {"streak", "tips", "strong", "rank", "mates", "today"}
NO_AGENT = {"streak", "rank", "mates", "today"}
NO_COUNT = {"tips", "strong", "rank", "today"}
WITH_SIDE = {"deaths", "enemy", "weapon", "entry", "sides", "util"}


def ask(svc, question: str, queue: str = "all", limit: int = 50, topic: str = "") -> dict:
    """topic: erzwingt ein Thema (Knopf "Meintest du …"), der Rest der Frage gilt weiter."""
    lang, content = svc.lang, svc.content
    T = lambda key, **kw: tr(lang, key, **kw)   # noqa: E731
    me = svc.client.puuid
    if not me:
        return {"state": "empty"}
    where, args = "mp.puuid = ? AND m.completed = 1", [me]
    if queue != "all":
        where += " AND m.queue = ?"
        args.append(queue)
    rows = svc.db.q("SELECT mp.*, m.map_id, m.queue, m.start_ms, m.score_red, m.score_blue FROM match_players mp JOIN matches m USING(match_id)"
                    f" WHERE {where} ORDER BY m.start_ms DESC LIMIT 1000", args)
    if not rows:
        return {"state": "empty"}
    played = {r["map_id"].lower() for r in rows}
    squash = lambda s: "".join(tokens(s))   # noqa: E731
    agents = {squash(a["name"]): k for k, a in content.agents.items()}
    maps = {squash(m["name"]): k for k, m in content.maps.items() if m.get("sites") or k in played}
    weapons = {squash(n): k for k, n in content.weapons.items()}
    p = parse(question, lang, agents, maps, weapons)
    if topic in TOPICS:
        p["also"] = [t for t in ([p["topic"]] if p["topic"] else []) + p["also"] if t != topic]
        p["topic"] = topic
    if not p["topic"]:
        near = [t for t in sorted(TOPICS, key=lambda t: -p["score"][t]) if p["score"][t] > 0][:3]
        return {"state": "unknown", "suggest": [{"topic": t, "name": topic_name(lang, t)} for t in near]}
    top = p["topic"]
    p["enemy"] = None
    if top == "enemy":
        p["enemy"], p["agent"] = p["agent"], None
    if top in NO_MAP:
        p["map"] = None
    if top in NO_AGENT:
        p["agent"] = None
    if top in NO_COUNT:
        p["count"] = 0
    if top not in WITH_SIDE:
        p["side"] = ""
    if top != "weapon":
        p["weapon"] = None

    match = lambda r: (not p["map"] or r["map_id"].lower() == p["map"]) and (not p["agent"] or r["agent"] == p["agent"])   # noqa: E731
    n = p["count"] or limit
    base = rows[:n]
    sel, wider = [r for r in base if match(r)], False
    if len(sel) < FEW and (p["map"] or p["agent"]) and not p["count"] and len(rows) > n:
        more = [r for r in rows if match(r)]
        if len(more) > len(sel):
            sel, base, wider = more, rows, True
    if top == "streak" and not p["count"] and len(rows) > len(sel):     # Serien sind selten: ganzer Verlauf
        sel, base, wider = rows, rows, True
    seen = [topic_name(lang, top)]
    if top == "util" and p["util"]:
        from .utility import CAT_LABEL
        seen[0] = tr(lang, CAT_LABEL[p["util"]])
    if p["map"]:
        seen.append(content.map(p["map"])["name"])
    if p["agent"] or p["enemy"]:
        seen.append(content.agent(p["agent"] or p["enemy"])["name"])
    if p["weapon"]:
        seen.append(content.weapons[p["weapon"]])
    if p["side"]:
        seen.append(T("Angriff") if p["side"] == "attack" else T("Verteidigung"))
    if p["count"]:
        seen.append(T("letzte {n} Matches", n=p["count"]))
    out = {"state": "ok", "topic": top, "seen": seen, "also": [{"topic": t, "name": topic_name(lang, t)} for t in p["also"][:3]]}
    if not sel:
        return dict(out, title=T("Dazu ist noch kein Match gespeichert"), lines=[T("Prüf oben den Modus oder wähl mehr Matches aus.")],
                    table=None, link=None, basis="", few=False, gloss="")
    res = Answer(svc, p, sel, base, lambda i: svc.raw_match(i), queue, limit).run()
    used, replays = res.pop("used"), res.pop("replays")
    mode = T("alle Modi") if queue == "all" else svc.qn(queue)
    show = used > 1 or used == 1 and top != "last"
    basis = "" if not show else T("Grundlage: {n} Matches mit Replay, {mode}.", n=used, mode=mode) if replays and used > 1 else T("Grundlage: 1 Match, {mode}.", mode=mode) if used == 1 else \
        T("Grundlage: {n} Matches aus deinem ganzen Verlauf, {mode}.", n=used, mode=mode) if wider else T("Grundlage: {n} Matches, {mode}.", n=used, mode=mode)
    return dict(out, **res, basis=basis, few=show and used < FEW)
