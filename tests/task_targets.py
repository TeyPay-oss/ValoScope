"""Bleiben die Ziele der Aufgaben realistisch?  python tests/task_targets.py
Spielt lange Verläufe durch, auch einen Spieler, der jedes Ziel immer erreicht."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from valoscope import progress as P  # noqa: E402


def match(rnd, skill, i, spread=1.0):
    n = rnd.randint(16, 25)
    g = lambda m, sd: max(rnd.gauss(m, sd * spread), 0)   # noqa: E731
    shots = max(int(g(60, 12)), 20)
    kd, deaths = g(skill["kd"], .35), max(int(g(14, 3)), 3)
    return {"match_id": str(i), "start_ms": i, "rounds": n, "deaths": deaths, "kills": round(kd * deaths), "score": round(g(skill["acs"], 45) * n),
            "damage": round(g(skill["adr"], 28) * n), "kast": min(round(g(skill["kast"], 8) / 100 * n), n), "fk": 2, "fd": round(g(skill["fd"], 5) / 100 * n),
            "hs": min(round(g(skill["hs"], 6) / 100 * shots), shots), "bs": 0, "ls": 0, "_shots": shots}


def fix(r):
    r["bs"] = r.pop("_shots") - r["hs"]
    return r


AVG = {"hs": 22, "kd": 1.0, "acs": 200, "adr": 130, "kast": 70, "fd": 10}


def run(skill, seed, chase=False, cycles=60):
    """chase: der Spieler wird bei jeder Aufgabe genau so gut wie gefordert (Härtefall fürs Hochschaukeln)."""
    rnd, skill = random.Random(seed), dict(skill)
    rows = [fix(match(rnd, skill, i)) for i in range(40)]
    lob = lambda rs: {r["match_id"]: P.pool([fix(match(rnd, AVG, 0)) for _ in range(9)]) for r in rs}   # noqa: E731
    out, failed = [], set()
    for _ in range(cycles):
        rec = rows[-30:]
        summ = P.summary(rec, lob(rec[-10:]))
        pick = P.candidates(summ, set(), rows[-60:], failed)[:3] or [P.strength(summ, set(), rows[-60:])]
        if chase:
            for t in pick:
                skill[t["metric"]] = t["target"] * (1.03 if P.METRICS[t["metric"]][4] else 0.97)
        new = [fix(match(rnd, skill, len(rows) + i)) for i in range(5)]
        rows += new
        for t in pick:
            ok = P.met(t["metric"], P.value(t["metric"], P.pool(new)), t["target"])
            (failed.discard if ok else failed.add)(t["metric"])
            out.append((t, ok))
    return out


def main():
    bad = 0
    print("Spieler, der jede Aufgabe erfüllt (höchstes / bei FD niedrigstes gefordertes Ziel):")
    peak = {}
    for seed in range(20):
        for t, _ in run({"hs": 27, "kd": 1.2, "acs": 230, "adr": 150, "kast": 74, "fd": 8}, seed, chase=True):
            k = t["metric"]
            peak[k] = (max if P.METRICS[k][4] else min)(peak.get(k, t["target"]), t["target"])
    for k, v in peak.items():
        ok = v <= P.LIMIT[k] if P.METRICS[k][4] else v >= P.LIMIT[k]
        bad += not ok
        print(f"  {k}: {v} (Grenze {P.LIMIT[k]}) {'ok' if ok else 'ZU HOCH'}")
    for label, skill in (("schwach", {"hs": 15, "kd": .8, "acs": 165, "adr": 108, "kast": 64, "fd": 14}), ("durchschnittlich", AVG),
                         ("stark", {"hs": 29, "kd": 1.3, "acs": 245, "adr": 158, "kast": 76, "fd": 7})):
        res = [x for seed in range(20) for x in run(skill, seed)]
        by = {}
        for t, ok in res:
            by.setdefault(t["reason"], []).append(ok)
        hs = [t["target"] for t, _ in res if t["metric"] == "hs"]
        print(f"{label}, gleichbleibend gut: {100 * sum(ok for _, ok in res) / len(res):.0f} % geschafft", {k: f"{100 * sum(v) / len(v):.0f} % von {len(v)}" for k, v in by.items()},
              f"HS-Ziele {min(hs)}–{max(hs)}" if hs else "")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
