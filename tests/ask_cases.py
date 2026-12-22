"""Prüft, ob Fragen beim richtigen Thema landen, auch mit Tippfehlern:  python tests/ask_cases.py [-v]"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from valoscope.ask import parse, tokens  # noqa: E402

AGENTS = "Jett Raze Reyna Phoenix Yoru Neon Iso Waylay Sova Breach Skye KAY/O Fade Gekko Tejo Brimstone Viper Omen Astra Harbor Clove Sage Cypher Killjoy Chamber Deadlock Vyse Veto".split()
MAPS = "Ascent Bind Haven Split Icebox Breeze Fracture Pearl Lotus Sunset Abyss Corrode".split()
WEAPONS = "Classic Shorty Frenzy Ghost Sheriff Stinger Spectre Bucky Judge Bulldog Guardian Phantom Vandal Marshal Outlaw Operator Ares Odin".split()
sq = lambda names: {"".join(tokens(n)): n for n in names}  # noqa: E731
A, M, W = sq(AGENTS), sq(MAPS), sq(WEAPONS)

# (Sprache, Frage, Thema, erwartete Filter)
CASES = [
    # sauber geschrieben
    ("de", "Warum verliere ich auf Haven so oft?", "map", {"map": "Haven"}),
    ("de", "Welche Map sollte ich bannen?", "map", {}),
    ("de", "Auf welcher Map bin ich am schlechtesten?", "map", {}),
    ("en", "What is my worst map?", "map", {}),
    ("fr", "Quelle est ma pire carte ?", "map", {}),
    ("ru", "Какая у меня худшая карта?", "map", {}),
    ("de", "Was ist meine beste Karte?", "map", {}),
    ("de", "Welcher Agent läuft bei mir am besten?", "agent", {}),
    ("de", "Wie gut bin ich mit Jett?", "agent", {"agent": "Jett"}),
    ("de", "Wie ist meine Headshot Quote mit Sova?", "aim", {"agent": "Sova"}),
    ("de", "Treffe ich oft den Kopf?", "aim", {}),
    ("de", "Warum sterbe ich so oft?", "deaths", {}),
    ("de", "Wie sterbe ich in der Verteidigung auf Bind?", "deaths", {"side": "defense", "map": "Bind"}),
    ("de", "Welcher Agent tötet mich am häufigsten?", "enemy", {}),
    ("de", "Wie oft sterbe ich gegen Reyna?", "enemy", {"agent": "Reyna"}),
    ("de", "Mit welcher Waffe mache ich die meisten Kills?", "weapon", {}),
    ("de", "Wie gut bin ich mit der Vandal?", "weapon", {"weapon": "Vandal"}),
    ("de", "Bin ich im Angriff oder in der Verteidigung besser?", "sides", {}),
    ("de", "Wie viele Clutches habe ich gewonnen?", "clutch", {}),
    ("de", "Wie gut bin ich im 1v2?", "clutch", {}),
    ("de", "Wann steige ich auf?", "rank", {}),
    ("de", "Wie viele RR fehlen mir bis zum nächsten Rang?", "rank", {}),
    ("de", "Mit wem gewinne ich am meisten?", "mates", {}),
    ("de", "Wer ist mein bester Mitspieler?", "mates", {}),
    ("de", "Werde ich besser?", "trend", {}),
    ("de", "Habe ich mich verbessert?", "trend", {}),
    ("de", "Was soll ich üben?", "tips", {}),
    ("de", "Was mache ich falsch mit Omen?", "tips", {"agent": "Omen"}),
    ("de", "Was sind meine Stärken?", "strong", {}),
    ("de", "Wie lief es heute?", "today", {}),
    ("de", "Was war mein bestes Match?", "best", {}),
    ("de", "Wie war mein letztes Spiel?", "last", {}),
    ("de", "Wie oft sterbe ich als Erster?", "entry", {}),
    ("de", "Gewinne ich meine Eröffnungsduelle?", "entry", {}),
    ("de", "Sollte ich nach zwei Niederlagen eine Pause machen?", "streak", {}),
    ("de", "Wann spiele ich am besten?", "time", {}),
    ("de", "Spiele ich abends schlechter?", "time", {}),
    ("de", "Warum verliere ich so viel?", "win", {}),
    ("de", "Wie hoch ist meine Siegquote in den letzten 20 Matches?", "win", {"count": 20}),
    ("de", "Nutze ich genug Fähigkeiten?", "util", {}),
    ("de", "Wie ist meine K/D?", "value", {"metric": "kd"}),
    ("de", "Wie viel Schaden mache ich?", "value", {"metric": "adr"}),
    # mit Tippfehlern
    ("de", "wiso verlier ich auf hevn so offt", "map", {"map": "Haven"}),
    ("de", "warumm verlire ich auf acsent", "map", {"map": "Ascent"}),
    ("de", "welche mapp soll ich bannnen", "map", {}),
    ("de", "beste krate?", "map", {}),
    ("de", "welcher agnet leuft am bessten", "agent", {}),
    ("de", "wie gut bin ihc mit jet", "agent", {"agent": "Jett"}),
    ("de", "wie gut bin ich mit brimston", "agent", {"agent": "Brimstone"}),
    ("de", "wie gut bin ich mit kiljoy auf lotsu", "map", {"agent": "Killjoy", "map": "Lotus"}),
    ("de", "wie ist meine hedshot qoute", "aim", {}),
    ("de", "kopfschus quote mit sowa", "aim", {"agent": "Sova"}),
    ("de", "warum strebe ich so oft", "deaths", {}),
    ("de", "warum sterb ich so schnel", "deaths", {}),
    ("de", "wie sterbe ich in der verteidgung", "deaths", {"side": "defense"}),
    ("de", "welcher agent tötte mich am meissten", "enemy", {}),
    ("de", "gegen welchen gegnr sterbe ich", "enemy", {}),
    ("de", "mit welcher wafe mache ich die meissten kils", "weapon", {}),
    ("de", "wie gut bin ich mit der vandel", "weapon", {"weapon": "Vandal"}),
    ("de", "wie oft sterbe ich durch die opperator", "weapon", {"weapon": "Operator"}),
    ("de", "bin ich im angrif besser", "sides", {}),
    ("de", "wieviele cluches hab ich gewonen", "clutch", {}),
    ("de", "wieviel rr brauch ich bis zum nechsten rnag", "rank", {}),
    ("de", "mit wehm gewinne ich", "mates", {}),
    ("de", "bester mitspiler", "mates", {}),
    ("de", "hab ich mich verbesert", "trend", {}),
    ("de", "was soll ich trainiren", "tips", {}),
    ("de", "was sind meine schwechen", "tips", {}),
    ("de", "was sind meine sterken", "strong", {}),
    ("de", "wie liefs heuete", "today", {}),
    ("de", "mein leztes match", "last", {}),
    ("de", "wie oft sterbe ich als erstter", "entry", {}),
    ("de", "eröfnungsduele gewonnen", "entry", {}),
    ("de", "soll ich ne puase machen", "streak", {}),
    ("de", "spiel ich abens schlechter", "time", {}),
    ("de", "warum verlir ich soviel", "win", {}),
    ("de", "sigquote letzte 20 spiele", "win", {"count": 20}),
    ("de", "nutze ich genug fehigkeiten", "util", {}),
    ("de", "wiviel schadn mach ich", "value", {"metric": "adr"}),
    ("de", "Wie liegen meine smokes?", "util", {"util": "smoke"}),
    ("de", "wie ligen meine smoks auf hevn in der verteidigung", "util", {"util": "smoke", "map": "Haven", "side": "defense"}),
    ("de", "sind meine flashes gut", "util", {"util": "flash"}),
    ("de", "bringen meine fallen was", "util", {"util": "trap"}),
    ("de", "nutze ich meine ulti oft genug", "util", {"util": "ult"}),
    ("en", "are my smokes good on Bind", "util", {"util": "smoke", "map": "Bind"}),
    ("fr", "Comment sont mes fumigènes ?", "util", {"util": "smoke"}),
    ("ru", "Как стоят мои смоки?", "util", {"util": "smoke"}),
    ("de", "sind meine mates das problem?", "mates", {"blame": True}),
    ("de", "sind meine mitspiler schwecher als ich", "mates", {"blame": True}),
    ("de", "liegt es an meinen mates", "mates", {"blame": True}),
    ("de", "bin ich der beste im team", "mates", {"blame": True}),
    ("de", "bin ich besser als meine freunde", "mates", {"blame": True}),
    ("de", "mit welchem mate gewinne ich am meisten", "mates", {"blame": False}),
    ("en", "are my teammates the problem", "mates", {"blame": True}),
    ("en", "is it my team's fault", "mates", {"blame": True}),
    ("fr", "est-ce la faute de mon équipe ?", "mates", {"blame": True}),
    ("ru", "виноваты ли мои тиммейты", "mates", {"blame": True}),
    # Englisch, Französisch, Russisch
    ("en", "Why do I keep losing on Icebox?", "map", {"map": "Icebox"}),
    ("en", "what is my wrost map", "map", {}),
    ("en", "Which agent should I play?", "agent", {}),
    ("en", "how good is my hedshot rate", "aim", {}),
    ("en", "why do i die so much", "deaths", {}),
    ("en", "which weapn kills me", "weapon", {}),
    ("en", "am i better on atack or defence", "sides", {}),
    ("en", "who is my best teamate", "mates", {}),
    ("en", "Am I getting better?", "trend", {}),
    ("en", "what should i practise", "tips", {}),
    ("en", "when do i rank up", "rank", {}),
    ("en", "Who kills me the most?", "enemy", {}),
    ("en", "how did i do today", "today", {}),
    ("fr", "Pourquoi je perds sur Bind ?", "map", {"map": "Bind"}),
    ("fr", "Pourquoi je meurs si souvent ?", "deaths", {}),
    ("fr", "Avec quelle arme je fais le plus de kills ?", "weapon", {}),
    ("fr", "Avec qui je gagne le plus ?", "mates", {}),
    ("fr", "qu'est-ce que je dois travailer", "tips", {}),
    ("ru", "Почему я часто умираю?", "deaths", {}),
    ("ru", "Какая моя лучшая карта?", "map", {}),
    ("ru", "С кем я чаще выигрываю?", "mates", {}),
    ("ru", "какое оржие лучше", "weapon", {}),
    ("ru", "Сколько рейтинга до следующего ранга?", "rank", {}),
    # nichts davon: lieber nachfragen als raten
    ("de", "Wie wird das Wetter morgen?", "", {}),
    ("de", "Hallo", "", {}),
    ("de", "asdf qwertz", "", {}),
    ("en", "what is the capital of france", "", {}),
]


def check(lang, q, topic, want):
    p = parse(q, lang, A, M, W)
    ok = p["topic"] == topic and all(p[k] == v for k, v in want.items())
    extra = [k for k in ("agent", "map", "weapon") if p[k] and k not in want]
    return ok and not extra, p


def typo(word, rnd):
    i = rnd.randrange(1, len(word) - 1)
    return rnd.choice([word[:i] + word[i + 1:], word[:i] + word[i] + word[i:], word[:i] + word[i + 1] + word[i] + word[i + 2:],
                       word[:i] + rnd.choice("etaonirsd") + word[i + 1:]])


def main():
    bad = 0
    for c in CASES:
        ok, p = check(*c)
        if not ok:
            bad += 1
            print("FALSCH:", c[1], "->", p["topic"] or "(nicht verstanden)", {k: p[k] for k in ("agent", "map", "weapon", "side", "count") if p[k]}, "erwartet", c[2] or "(nicht verstanden)", c[3],
                  {k: round(v, 1) for k, v in p["score"].items() if v})
    print(f"{len(CASES) - bad} von {len(CASES)} Fragen richtig")
    # Zufällige Tippfehler: in jedem Wort ab 5 Buchstaben einer
    rnd = random.Random(1)
    n = good = wrong = 0
    for lang, q, topic, want in CASES[:38]:
        for _ in range(50):
            q2 = " ".join(typo(w, rnd) if len(w) >= 5 and w.isalpha() else w for w in q.rstrip("?").split())
            ok, p = check(lang, q2, topic, want)
            n += 1
            good += ok
            wrong += not ok and bool(p["topic"])
            if not ok and "-v" in sys.argv:
                print(q2, "->", p["topic"], p["agent"], p["map"], p["weapon"])
    print(f"Zufällige Tippfehler: {100 * good / n:.0f} % richtig, {100 * wrong / n:.0f} % falsch zugeordnet, Rest nachgefragt")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
