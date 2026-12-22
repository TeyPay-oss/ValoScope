"""Entwicklung und Aufgaben.

Verlauf: pro Match ein Wert, dazu ein gleitender Schnitt über 5 Matches (aus den Summen, nicht aus Mittelwerten
von Mittelwerten). Vergleichsmaßstab ist der Schnitt aller anderen Spieler in deinen eigenen Lobbys, also ungefähr
dein Rang, und dein eigener früherer Stand.

Aufgaben: Aus den letzten Matches wird abgeleitet, wo am meisten Potenzial liegt (deutlich unter dem Lobby-Schnitt
oder deutlich schlechter als vorher). Daraus wird ein erreichbares Ziel für die nächsten 5 Matches. Danach wird
abgerechnet: geschafft oder nicht, und es kommt eine neue Aufgabe.
"""
from __future__ import annotations

from .i18n import nf, tr

MIN_ROUNDS = 10      # Deathmatch, Spike Rush und Swiftplay fallen raus
WINDOW = 5           # gleitender Schnitt
RECENT = 10          # "zuletzt"
BEFORE = 20          # "vorher" (die Matches davor)
TASK_MATCHES = 5
MAX_TASKS = 3
MIN_DATA = 10


def _shots(r):
    return (r.get("hs") or 0) + (r.get("bs") or 0) + (r.get("ls") or 0)


# key: (Name, Summen → Wert, Nachkommastellen, Einheit, höher besser, Schwelle "deutlich", min. Schritt, max. Schritt)
METRICS = {
    "hs": ("HS-Quote", lambda s: 100 * s["hs"] / s["shots"] if s["shots"] >= 10 else None, 1, " %", True, 2.0, 2.0, 5.0),
    "kd": ("K/D", lambda s: s["kills"] / max(s["deaths"], 1), 2, "", True, 0.1, 0.08, 0.3),
    "acs": ("ACS", lambda s: s["score"] / s["rounds"], 0, "", True, 15, 12, 40),
    "adr": ("ADR", lambda s: s["damage"] / s["rounds"], 0, "", True, 10, 6, 20),
    "kast": ("KAST", lambda s: 100 * s["kast"] / s["rounds"], 0, " %", True, 4.0, 3.0, 8.0),
    "fd": ("First-Death-Quote", lambda s: 100 * s["fd"] / s["rounds"], 1, " %", False, 2.0, 1.5, 4.0),
}
# Ab hier fordert keine Aufgabe mehr eine Steigerung: Das sind schon sehr hohe Werte, mehr wäre kein sinnvolles Ziel.
LIMIT = {"hs": 35, "kd": 1.6, "acs": 290, "adr": 180, "kast": 82, "fd": 6}
GOOD_PHASE = 0.75    # "gute Phase": dieses Viertel deiner eigenen 5-Match-Schnitte war mindestens so gut
ORDER = ["hs", "kd", "acs", "adr", "kast", "fd"]

TEXT = {
    "hs": ("Mehr Kopftreffer",
           "Halte das Fadenkreuz auf Kopfhöhe, auch beim Laufen und um Ecken, und setz die erste Kugel gezielt statt zu sprayen."),
    "kd": ("Weniger unnötige Tode",
           "Nimm keine offenen Duelle ohne Unterstützung und wechsle nach einem Kill die Position, statt den nächsten Peek zu wiederholen."),
    "acs": ("Mehr Einfluss pro Runde",
            "Such Kämpfe, in denen du Schaden machst, statt passiv zu warten, und hilf bei Retakes aktiv mit."),
    "adr": ("Mehr Schaden pro Runde",
            "Nimm aktiv an Kämpfen teil, trade deine Mitspieler und nutze Fähigkeiten, die Schaden machen."),
    "kast": ("Mehr Runden mit Wirkung",
             "Bleib näher am Team, damit deine Tode getradet werden, und nutz Fähigkeiten für Assists."),
    "fd": ("Seltener als Erster sterben",
           "Lauf nicht ohne Infos als Erster in Sichtlinien: warte auf Utility oder lass den Duellanten vorgehen."),
}
REASON = {
    "weak": "In deinen letzten {n} Matches: {me}. Die anderen Spieler in deinen Lobbys kommen auf {ref}. Da ist noch Potenzial.",
    "drop": "Zuletzt {me} in {n} Matches, davor {before}. Hol dir dein altes Niveau zurück.",
    "hold": "Hier spielst du gerade stark: {me} in deinen letzten {n} Matches. Halt dieses Niveau, mehr muss es nicht sein.",
    "strength": "Das ist schon eine Stärke von dir: {me}, die Lobby liegt bei {ref}. Bau sie weiter aus.",
}


def empty_sums():
    return {k: 0 for k in ("kills", "deaths", "score", "rounds", "damage", "hs", "shots", "kast", "fd", "fk", "n")}


def add(s, r):
    for k in ("kills", "deaths", "score", "rounds", "damage", "hs", "kast", "fd", "fk"):
        s[k] += r.get(k) or 0
    s["shots"] += _shots(r)
    s["n"] += 1
    return s


def pool(rows):
    s = empty_sums()
    for r in rows:
        add(s, r)
    return s


def value(key, s):
    if not s["n"] or not s["rounds"]:
        return None
    return METRICS[key][1](s)


def fmt(lang, key, v):
    if v is None:
        return "–"
    _, _, dec, unit, *_ = METRICS[key]
    return nf(lang, v, dec) + unit


def name(lang, key):
    return tr(lang, METRICS[key][0])


def series(rows: list[dict], lobby: dict) -> dict:
    """rows: meine Matches, alt → neu. lobby: match_id → Summen der anderen Spieler."""
    out = {}
    for key in ORDER:
        pts = []
        for i, r in enumerate(rows):
            win = pool(rows[max(0, i - WINDOW + 1):i + 1])
            pts.append({"v": value(key, pool([r])), "avg": value(key, win)})
        out[key] = pts
    return out


def summary(rows: list[dict], lobby_sums: dict) -> dict:
    recent, before = rows[-RECENT:], rows[-RECENT - BEFORE:-RECENT]
    lob = empty_sums()
    for r in recent:
        s = lobby_sums.get(r["match_id"])
        if s:
            for k in lob:
                lob[k] += s[k]
    out = {}
    for key in ORDER:
        out[key] = {"recent": value(key, pool(recent)), "before": value(key, pool(before)) if len(before) >= 5 else None,
                    "lobby": value(key, lob) if lob["n"] else None, "all": value(key, pool(rows))}
    return out


def _gap(key, a, b):
    """Wie weit ist a besser als b, gemessen in "deutlichen" Abständen (positiv = a besser)."""
    if a is None or b is None:
        return None
    *_, higher, thr, _, _ = METRICS[key]
    return ((a - b) if higher else (b - a)) / thr


def good_phase(key: str, rows: list[dict]) -> float | None:
    """Was du in guten Phasen wirklich schaffst: oberes Viertel deiner eigenen 5-Match-Schnitte."""
    vals = [value(key, pool(rows[i:i + TASK_MATCHES])) for i in range(len(rows) - TASK_MATCHES + 1)]
    vals = sorted((v for v in vals if v is not None), reverse=not METRICS[key][4])
    return vals[min(int(GOOD_PHASE * len(vals)), len(vals) - 1)] if vals else None


def candidates(summ: dict, skip: set, rows: list[dict] = (), failed: set = frozenset()) -> list[dict]:
    """Aufgaben-Vorschläge, das größte Potenzial zuerst. failed: Kennzahlen, deren letzte Aufgabe nicht geklappt hat."""
    out = []
    for key in ORDER:
        if key in skip:
            continue
        s = summ[key]
        me, ref, before = s["recent"], s["lobby"], s["before"]
        if me is None:
            continue
        weak = -(_gap(key, me, ref) or 0)
        drop = -(_gap(key, me, before) or 0)
        reason, score, aim = None, 0, None
        if weak >= 1 and weak >= drop:
            reason, score, aim = "weak", weak, ref
        elif drop >= 1.5:   # gegen sich selbst schwankt es mehr, daher strenger
            reason, score, aim = "drop", drop, before
        if reason and (me >= LIMIT[key] if METRICS[key][4] else me <= LIMIT[key]):
            reason = None
        if reason:
            out.append({"metric": key, "reason": reason, "score": score, "baseline": me, "ref": ref,
                        "before": before, "target": _target(key, me, aim, good_phase(key, rows), key in failed)})
    out.sort(key=lambda c: -c["score"])
    return out


def strength(summ: dict, skip: set, rows: list[dict] = ()) -> dict | None:
    """Keine Schwäche da: die größte Stärke etwas ausbauen – aber nur, wenn du das Ziel schon einmal erreicht hast.
    Sonst geht es darum, das Niveau zu halten. So wächst die Forderung nicht mit jedem Erfolg weiter."""
    best = None
    for key in ORDER:
        s = summ[key]
        if key in skip or s["recent"] is None or s["lobby"] is None:
            continue
        g = _gap(key, s["recent"], s["lobby"])
        if g is not None and (best is None or g > best[0]):
            best = (g, key)
    if not best:
        return None
    key = best[1]
    me, usual = summ[key]["recent"], value(key, pool(rows)) if rows else None
    *_, higher, _, lo, _ = METRICS[key]
    sign = 1 if higher else -1
    goal, cap = me + sign * lo, good_phase(key, rows)
    top = LIMIT[key] if cap is None else (min if higher else max)(cap, LIMIT[key])
    reason = "strength"
    if (goal - top) * sign > 0:
        goal = top
        if (goal - me) * sign < lo / 2:
            reason, base = "hold", me if usual is None else (min if higher else max)(usual, me)
            goal = (min if higher else max)(base, LIMIT[key])
    return {"metric": key, "reason": reason, "score": 0, "baseline": me, "ref": summ[key]["lobby"],
            "before": summ[key]["before"], "target": _round(key, goal)}


def _round(key, v):
    dec = METRICS[key][2]
    return round(v, dec if dec else 0) if key != "fd" else round(max(v, 0), 1)


def _target(key, me, aim, cap=None, failed=False):
    """Erreichbar: ein guter Teil der Lücke, höchstens ein großer Schritt und nicht mehr, als du in guten Phasen schaffst.
    Hat die letzte Aufgabe nicht geklappt, wird der Schritt halbiert."""
    *_, higher, _, lo, hi = METRICS[key]
    gap = abs(aim - me)
    step = min(max(gap * 0.6, lo), hi)
    if failed:
        step /= 2
    if cap is not None:
        step = min(step, max((cap - me) * (1 if higher else -1), lo / 2))
    step = min(step, gap)
    v = me + step if higher else me - step
    return _round(key, min(v, LIMIT[key]) if higher else max(v, LIMIT[key]))


def met(key, v, target):
    if v is None:
        return False
    return v >= target - 1e-9 if METRICS[key][4] else v <= target + 1e-9


def describe(task: dict, lang: str) -> dict:
    key = task["metric"]
    title, tip = TEXT[key]
    if task["reason"] == "strength":
        title = "{name} weiter ausbauen"
    elif task["reason"] == "hold":
        title = "{name} halten"
    higher = METRICS[key][4]
    reason = tr(lang, REASON[task["reason"]], n=RECENT, me=fmt(lang, key, task["baseline"]),
                ref=fmt(lang, key, task.get("ref")), before=fmt(lang, key, task.get("before")))
    goal = tr(lang, "Ziel: im Schnitt mindestens {v} über die nächsten {n} Matches" if higher
              else "Ziel: im Schnitt höchstens {v} über die nächsten {n} Matches",
              v=f"{name(lang, key)} {fmt(lang, key, task['target'])}", n=task["need"])
    return {"title": tr(lang, title, name=name(lang, key)), "tip": tr(lang, tip), "reason": reason, "goal": goal,
            "metric_name": name(lang, key), "target_fmt": fmt(lang, key, task["target"]),
            "baseline_fmt": fmt(lang, key, task["baseline"])}


# ---------------------------------------------------------------- Was brauchst du noch?
# Wert = Faktor · Zähler / Nenner (über alle Matches der Aufgabe zusammengerechnet)
RATIO = {"hs": ("hs", "shots", 100), "kd": ("kills", "deaths", 1), "acs": ("score", "rounds", 1),
         "adr": ("damage", "rounds", 1), "kast": ("kast", "rounds", 100), "fd": ("fd", "rounds", 100)}


def requirement(key: str, counted: list[dict], need: int, target: float, history: list[dict]) -> dict | None:
    """Welchen Schnitt brauchst du in den restlichen Matches, damit die Aufgabe noch klappt?

    Für den Nenner der restlichen Matches (Schüsse, Tode, Runden) nehmen wir deinen üblichen Wert pro Match.
    state: "safe" (schon sicher), "ok" (machbar), "hard" (über deinem Bestwert der letzten Matches),
           "lost" (rechnerisch nicht mehr möglich).
    """
    left = need - len(counted)
    if left <= 0:
        return None
    num_k, den_k, f = RATIO[key]
    s = pool(counted)
    ref = history[-30:] or counted
    if not ref:
        return None
    den_avg = pool(ref)[den_k] / len(ref)
    if den_avg <= 0:
        return None
    req = f * (target / f * (s[den_k] + left * den_avg) - s[num_k]) / (left * den_avg)
    higher = METRICS[key][4]
    singles = [value(key, pool([r])) for r in ref]
    singles = [v for v in singles if v is not None]
    best = (max(singles) if higher else min(singles)) if singles else None
    if higher:
        if req <= 0:
            state = "safe"
        elif f == 100 and req > 100:
            state = "lost"
        else:
            state = "hard" if best is not None and req > best else "ok"
    else:
        if req < 0:
            state = "lost"
        elif req >= 100:
            state = "safe"
        else:
            state = "hard" if best is not None and req < best else "ok"
    return {"state": state, "left": left, "value": req, "best": best}


NEED_TEXT = {
    "safe": "Schon sicher: selbst mit schwachen restlichen Matches erreichst du das Ziel.",
    "ok": "Noch {left} offen: du brauchst im Schnitt {v}.",
    "hard": "Noch {left} offen: du bräuchtest im Schnitt {v}, besser als dein bestes Match der letzten Zeit ({best}).",
    "lost": "Rechnerisch nicht mehr zu schaffen, auch mit perfekten restlichen Matches.",
}


def requirement_text(lang: str, key: str, r: dict) -> str:
    return tr(lang, NEED_TEXT[r["state"]], left=r["left"], v=f"{name(lang, key)} {fmt(lang, key, r['value'])}",
              best=fmt(lang, key, r["best"]))
