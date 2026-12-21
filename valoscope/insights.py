"""Auswertungen über mehrere Matches: Trefferquote der Siegchance, Rückblick nach dem Match,
gemeinsame Matches mit einem Spieler. Alle Texte laufen über i18n.tr()."""
from __future__ import annotations

import json

from .analysis import derived
from .i18n import nf, tr

BUCKETS = [(0, 45, "unter 45 %"), (45, 55, "45 bis 55 %"), (55, 101, "über 55 %")]


# ---------------------------------------------------------------- Siegchance prüfen
def prediction_report(rows: list[dict], lang: str = "de") -> dict:
    """rows: ally (vorhergesagte Siegchance in %), won (0/1), draw, factors (JSON), start_ms, map …"""
    rows = [r for r in rows if not r.get("draw")]
    n = len(rows)
    out = {"n": n, "buckets": [], "factors": [], "recent": []}
    if not n:
        return out
    brier = sum((r["ally"] / 100 - r["won"]) ** 2 for r in rows) / n
    decided = [r for r in rows if r["ally"] != 50]
    hits = sum(1 for r in decided if (r["ally"] > 50) == bool(r["won"]))
    wins = sum(r["won"] for r in rows)
    out.update(brier=round(brier, 3), hit_rate=round(100 * hits / len(decided)) if decided else None,
               decided=len(decided), avg_pred=round(sum(r["ally"] for r in rows) / n),
               win_rate=round(100 * wins / n),
               # Brier-Score einer Münze (immer 50 %) ist 0,25: darunter ist die Schätzung besser als Raten
               better_than_coin=brier < 0.25)
    for lo, hi, label in BUCKETS:
        b = [r for r in rows if lo <= r["ally"] < hi]
        if b:
            out["buckets"].append({"label": tr(lang, label), "n": len(b),
                                   "pred": round(sum(r["ally"] for r in b) / len(b)),
                                   "wr": round(100 * sum(r["won"] for r in b) / len(b))})
    # Je Faktor: Wenn er deutlich für eine Seite sprach (mind. 2 Prozentpunkte), wie oft gewann diese Seite?
    names = {"rank": "Ø Rang", "momentum": "Momentum", "act": "Siegquote im Act", "perf": "Form (K/D zur Lobby)"}
    for key, label in names.items():
        right = total = 0
        for r in rows:
            f = next((f for f in r["factors"] if f["key"] == key), None)
            if f and abs(f["pp"]) >= 2:
                total += 1
                right += (f["pp"] > 0) == bool(r["won"])
        if total:
            out["factors"].append({"key": key, "label": tr(lang, label), "n": total,
                                   "right": round(100 * right / total)})
    out["recent"] = [{"match_id": r["match_id"], "ally": r["ally"], "won": bool(r["won"]),
                      "start_ms": r["start_ms"], "map": r.get("map", ""), "score": r.get("score", "")}
                     for r in sorted(rows, key=lambda r: -r["start_ms"])[:12]]
    return out


def parse_factors(raw: str | None) -> list[dict]:
    try:
        return json.loads(raw or "[]")
    except ValueError:
        return []


# ---------------------------------------------------------------- Rückblick nach dem Match
def _avg(rows: list[dict]) -> dict | None:
    if not rows:
        return None
    keys = ["kills", "deaths", "assists", "score", "rounds", "damage", "hs", "bs", "ls", "fk", "fd", "kast"]
    tot = {k: sum((r.get(k) or 0) for r in rows) for k in keys}
    d = derived(tot)
    d.update(fk=round(tot["fk"] / len(rows), 1), fd=round(tot["fd"] / len(rows), 1))
    return d


def recap(row: dict, history: list[dict], lobby: list[dict], lang: str = "de", clutches=()) -> dict:
    """row: meine Zeile im Match (match_players + matches), history: frühere eigene Zeilen
    (gleicher Modus, neueste zuerst), lobby: alle Spielerzeilen dieses Matches."""
    T = lambda k, **kw: tr(lang, k, **kw)  # noqa: E731
    me = dict(derived(row), kills=row["kills"], deaths=row["deaths"], assists=row["assists"],
              fk=row["fk"], fd=row["fd"], multi3=row["multi3"], aces=row["aces"], rounds=row["rounds"])
    base = _avg(history[:20])
    ranked = sorted(lobby, key=lambda p: -(p["score"] / max(p["rounds"], 1)))
    place = next((i + 1 for i, p in enumerate(ranked) if p["puuid"] == row["puuid"]), None)
    team = [p for p in ranked if p["team"] == row["team"]]
    team_place = next((i + 1 for i, p in enumerate(team) if p["puuid"] == row["puuid"]), None)

    highlights = []
    if place == 1:
        highlights.append(T("Match-MVP: höchster ACS der Lobby"))
    elif team_place == 1:
        highlights.append(T("Team-MVP: höchster ACS in deinem Team"))
    if row["aces"]:
        highlights.append(T("{n}× Ace", n=row["aces"]))
    won = [c for c in clutches if c["won"]]
    if won:
        best = max(won, key=lambda c: c["vs"])
        highlights.append(T("Clutch gewonnen: 1v{v} in Runde {r}", v=best["vs"], r=best["round"]) if len(won) == 1 else
                          T("{n} Clutches gewonnen, der größte 1v{v} in Runde {r}", n=len(won), v=best["vs"], r=best["round"]))
    if row["multi3"] >= 2:
        highlights.append(T("{n} Runden mit 3+ Kills", n=row["multi3"]))
    if row["fk"] >= 4 and row["fk"] > row["fd"]:
        highlights.append(T("{fk} First Kills bei {fd} First Deaths", fk=row["fk"], fd=row["fd"]))
    if base:
        if me["kd"] >= base["kd"] * 1.3 and me["kd"] >= 1.2:
            highlights.append(T("K/D {kd} deutlich über deinem Schnitt ({avg})", kd=f"{me['kd']:.2f}", avg=f"{base['kd']:.2f}"))
        if me["hs_pct"] is not None and base["hs_pct"] is not None and me["hs_pct"] >= base["hs_pct"] + 6:
            highlights.append(T("Headshot-Quote {v} % statt sonst {avg} %", v=round(me["hs_pct"]), avg=round(base["hs_pct"])))
        if me["kast_pct"] is not None and base["kast_pct"] is not None and me["kast_pct"] >= max(80, base["kast_pct"] + 8):
            highlights.append(T("KAST {v} %: du warst in fast jeder Runde nützlich", v=me["kast_pct"]))

    # Ein Tipp: die deutlichste Schwäche dieses Matches gegenüber deinem eigenen Schnitt
    tips = []
    if row["fd"] >= row["fk"] + 3:
        tips.append((row["fd"] - row["fk"], T("Du bist {fd}× als Erster gestorben, aber hattest nur {fk} First Kills. Peeke früh in der Runde seltener allein, oder nur mit Utility oder einem Mitspieler zum Traden.", fd=row["fd"], fk=row["fk"])))
    if base:
        if me["kast_pct"] is not None and base["kast_pct"] and me["kast_pct"] <= base["kast_pct"] - 12:
            tips.append(((base["kast_pct"] - me["kast_pct"]) / 4, T("Deine KAST lag bei {v} % (sonst {avg} %). In vielen Runden hast du weder getroffen noch überlebt: Bleib näher am Team, damit Tode getradet werden.", v=me["kast_pct"], avg=base["kast_pct"])))
        if me["hs_pct"] is not None and base["hs_pct"] and me["hs_pct"] <= base["hs_pct"] - 7:
            tips.append(((base["hs_pct"] - me["hs_pct"]) / 2, T("Nur {v} % Headshots (sonst {avg} %). Achte auf die Fadenkreuzhöhe und spray weniger auf Distanz.", v=round(me["hs_pct"]), avg=round(base["hs_pct"]))))
        if me["adr"] <= base["adr"] * 0.7:
            tips.append(((base["adr"] - me["adr"]) / 15, T("Dein Schaden pro Runde lag bei {v} (sonst {avg}). Such dir Positionen, aus denen du früher ins Gefecht kommst.", v=round(me["adr"]), avg=round(base["adr"]))))
    tips.sort(key=lambda x: -x[0])
    tip = tips[0][1] if tips else (T("Starkes Match. Nimm die Spielweise mit ins nächste.") if highlights
                                   else T("Solides Match ohne große Ausreißer gegenüber deinem Schnitt."))

    compare = []
    if base:
        for key, label, digits, higher in [("kd", "K/D", 2, True), ("acs", "ACS", 0, True), ("adr", "ADR", 0, True),
                                           ("hs_pct", "HS %", 0, True), ("kast_pct", "KAST", 0, True)]:
            if me.get(key) is not None and base.get(key) is not None:
                compare.append({"key": key, "label": label, "value": round(me[key], digits),
                                "avg": round(base[key], digits), "higher_better": higher})
    return {"me": me, "place": place, "team_place": team_place, "lobby_size": len(lobby),
            "highlights": highlights[:4], "tip": tip, "compare": compare, "history_n": min(len(history), 20)}


# ---------------------------------------------------------------- gemeinsame Matches
def shared_history(rows: list[dict]) -> dict | None:
    """rows: je gemeinsames Match same_team (0/1), won (mein Ergebnis), start_ms, their_k/d."""
    if not rows:
        return None
    w = [r for r in rows if r["same_team"]]
    v = [r for r in rows if not r["same_team"]]
    last = max(rows, key=lambda r: r["start_ms"])
    return {"with_w": sum(r["won"] for r in w), "with_l": sum(1 - r["won"] for r in w),
            "vs_w": sum(r["won"] for r in v), "vs_l": sum(1 - r["won"] for r in v),
            "last_ms": last["start_ms"], "last_same": bool(last["same_team"]), "last_won": bool(last["won"]),
            "last_kd": f"{last['their_k']}/{last['their_d']}"}


# ---------------------------------------------------------------- Ruhmeshalle
# Nur gewonnene, volle Matches (ab 13 Runden). Jede Kategorie: (Schlüssel, Bezeichnung, Wertfunktion, Format, Mindestbedingung)
def _shots(r):
    return (r.get("hs") or 0) + (r.get("bs") or 0) + (r.get("ls") or 0)


FAME_CATS = [
    ("kd", "Höchste K/D", lambda r: r["kills"] / max(r["deaths"], 1), "kd", lambda r: r["kills"] >= 10),
    ("kills", "Meiste Kills", lambda r: r["kills"], "int", None),
    ("acs", "Höchster ACS", lambda r: r["score"] / max(r["rounds"], 1), "int", None),
    ("adr", "Höchster ADR", lambda r: (r["damage"] or 0) / max(r["rounds"], 1), "int", None),
    ("hs", "Höchste HS-Quote", lambda r: 100 * (r["hs"] or 0) / max(_shots(r), 1), "pct", lambda r: _shots(r) >= 30),
    ("kast", "Höchste KAST", lambda r: 100 * (r["kast"] or 0) / max(r["rounds"], 1), "pct", None),
    ("fk", "Meiste First Kills", lambda r: r["fk"] or 0, "int", lambda r: (r["fk"] or 0) > 0),
    ("assists", "Meiste Assists", lambda r: r["assists"], "int", None),
    ("multi", "Meiste Multi-Kills", lambda r: r["multi3"] or 0, "int", lambda r: (r["multi3"] or 0) > 0),
    ("aces", "Meiste Aces", lambda r: r["aces"] or 0, "int", lambda r: (r["aces"] or 0) > 0),
    ("clutch", "Meiste gewonnene Clutches", lambda r: r.get("clutch_won") or 0, "int", lambda r: (r.get("clutch_won") or 0) > 0),
    ("deaths", "Wenigste Tode", lambda r: -r["deaths"], "neg", None),
]
FAME_MIN_ROUNDS = 13
FAME_COUNTS = {"kills", "fk", "assists", "multi", "aces", "clutch"}


def fame_key(key: str, fn, r) -> tuple:
    """Größer ist besser. Gleichstand bei Anzahlen: weniger gespielte Runden zählen mehr, weil es schwerer ist.
    Bei "Wenigste Tode" umgekehrt."""
    rounds = r.get("rounds") or 0
    return fn(r), -rounds if key in FAME_COUNTS else rounds if key == "deaths" else 0


def fame_value(fmt, v):
    if fmt == "kd":
        return f"{v:.2f}"
    if fmt == "pct":
        return f"{round(v)} %"
    if fmt == "neg":
        return str(int(-v))
    return str(int(round(v)))


def fame_eligible(r) -> bool:
    """Volle Matches, egal ob Sieg, Niederlage oder Unentschieden: Ein Team hat 13 Runden geholt (auch Overtime).
    Gespielte Runden zählen zusätzlich, weil Riot dem Sieger nach einer Aufgabe die fehlenden Runden gutschreibt."""
    return (r.get("rounds") or 0) >= FAME_MIN_ROUNDS and max(r.get("score_red") or 0, r.get("score_blue") or 0) >= FAME_MIN_ROUNDS


def hall_of_fame(rows: list[dict], top: int = 3, lang: str = "de", unique: bool = False) -> list[dict]:
    """rows: Spielerzeilen voller Matches (mit start_ms, match_id, Ergebnis). Ergebnis: je Kategorie die besten Einträge.
    unique: jeder Account belegt je Kategorie höchstens einen Platz, mit seinem besten Wert."""
    out = []
    for key, label, fn, fmt, cond in FAME_CATS:
        cand = [r for r in rows if fame_eligible(r) and (cond is None or cond(r))]
        # danach zählt das frühere Match (wer den Rekord zuerst aufgestellt hat)
        cand.sort(key=lambda r: r["start_ms"])
        cand.sort(key=lambda r: fame_key(key, fn, r), reverse=True)
        if unique:
            best = {}
            for r in cand:
                best.setdefault(r["puuid"], r)
            cand = list(best.values())
        out.append({"key": key, "label": tr(lang, label),
                    "entries": [dict(r, value=fame_value(fmt, fn(r)), raw=round(fn(r), 3)) for r in cand[:top]]})
    return out


def fame_for_match(row: dict, history: list[dict], lang: str = "de") -> dict:
    """Ruhmeswerte eines Matches im Vergleich zu allen eigenen vollen Matches.
    history: eigene Zeilen (alle Matches, auch dieses). Ergebnis: Platzierungen und neue Rekorde."""
    if not fame_eligible(row):
        return {"counts": False}
    items = []
    for key, label, fn, fmt, cond in FAME_CATS:
        if cond is not None and not cond(row):
            continue
        others = [r for r in history if fame_eligible(r) and r["match_id"] != row["match_id"] and (cond is None or cond(r))]
        v = fn(row)
        mine = fame_key(key, fn, row)
        better = sum(1 for r in others if fame_key(key, fn, r) > mine)
        top = max(others, key=lambda r: fame_key(key, fn, r), default=None)
        best_before = fn(top) if top else None
        items.append({"key": key, "label": tr(lang, label), "value": fame_value(fmt, v), "rank": better + 1,
                      "of": len(others) + 1, "record": top is None or mine > fame_key(key, fn, top),
                      "prev_rounds": top["rounds"] if top and best_before == v else None,
                      "prev": fame_value(fmt, best_before) if best_before is not None else None})
    items.sort(key=lambda i: (i["rank"], -i["of"]))
    return {"counts": True, "rounds": row.get("rounds"), "items": items, "games": sum(1 for r in history if fame_eligible(r))}


# ================================================================ Agentenauswahl
def agent_help(rows: list[dict], map_id: str) -> dict:
    """Deine Agenten auf dieser Map, dazu ihre Werte auf allen Maps. rows: volle Matches."""
    by = {}
    for r in rows:
        a = by.setdefault((r["agent"] or "").lower(), {"here": [], "all": []})
        a["all"].append(r)
        if (r["map_id"] or "").lower() == map_id.lower():
            a["here"].append(r)

    def block(rs):
        rounds = sum(r["rounds"] for r in rs) or 1
        return {"n": len(rs), "wr": round(100 * sum(r["won"] for r in rs) / len(rs)),
                "kd": round(sum(r["kills"] for r in rs) / max(sum(r["deaths"] for r in rs), 1), 2),
                "acs": round(sum(r["score"] for r in rs) / rounds)} if rs else None

    out = [{"id": k, "here": block(v["here"]), "all": block(v["all"])} for k, v in by.items() if k]
    # Zuerst Agenten mit Matches auf der Map: Siegquote zur Mitte gezogen, damit 1 von 1 nicht vor 6 von 9 steht
    def key(a):
        b = a["here"] or a["all"]
        wins = b["wr"] * b["n"] / 100
        return (0 if a["here"] else 1, -(wins + 2.5) / (b["n"] + 5), -b["n"])
    out.sort(key=key)
    return {"agents": out[:6], "games": sum(len(v["here"]) for v in by.values())}


# ================================================================ Tagesbilanz
TILT_GAP = 3 * 3600 * 1000      # so lange Pause beendet eine Serie
TILT_MIN = 10


def _after_two_losses(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Matches direkt nach zwei Niederlagen am Stück (ohne lange Pause) und alle übrigen."""
    after, rest = [], []
    for i, r in enumerate(rows):
        a, b = (rows[i - 2], rows[i - 1]) if i >= 2 else (None, None)
        hit = (a and not a["won"] and not b["won"] and r["start_ms"] - b["start_ms"] < TILT_GAP
               and b["start_ms"] - a["start_ms"] < TILT_GAP)
        (after if hit else rest).append(r)
    return after, rest


def day_report(rows: list[dict], rr: dict, start_ms: float, lang: str = "de") -> dict:
    """rows: volle Matches, alt → neu."""
    day = [r for r in rows if r["start_ms"] >= start_ms]
    if not day:
        return {"empty": True}
    before = [r for r in rows if r["start_ms"] < start_ms][-30:]

    def kd(rs):
        return sum(r["kills"] for r in rs) / max(sum(r["deaths"] for r in rs), 1)

    def acs(rs):
        return sum(r["score"] for r in rs) / max(sum(r["rounds"] for r in rs), 1)

    gained = [rr[r["match_id"]] for r in day if rr.get(r["match_id"]) is not None]
    streak = 0
    for r in reversed(day):
        if r["won"] != day[-1]["won"]:
            break
        streak += 1
    draws = sum(1 for r in day if r["score_red"] == r["score_blue"])
    wins = sum(1 for r in day if r["won"])
    out = {"n": len(day), "wins": wins, "losses": len(day) - wins - draws, "draws": draws,
           "rr": sum(gained) if gained else None, "kd": round(kd(day), 2), "acs": round(acs(day)),
           "kd_avg": round(kd(before), 2) if len(before) >= 5 else None,
           "acs_avg": round(acs(before)) if len(before) >= 5 else None,
           "results": [{"match_id": r["match_id"], "won": bool(r["won"]), "draw": r["score_red"] == r["score_blue"],
                        "rr": rr.get(r["match_id"])} for r in day], "hint": None}
    # Hinweis nur, wenn es gerade passt und die eigenen Daten es deutlich zeigen
    if not day[-1]["won"] and streak >= 2 and not day[-1]["score_red"] == day[-1]["score_blue"]:
        after, rest = _after_two_losses(rows)
        if len(after) >= TILT_MIN and len(rest) >= TILT_MIN:
            wa, wr = (100 * sum(r["won"] for r in x) / len(x) for x in (after, rest))
            if wr - wa >= 12 and kd(rest) - kd(after) >= 0.05:
                out["hint"] = tr(lang, "Nach zwei Niederlagen am Stück gewinnst du nur {a} % deiner Matches (sonst {b} %), "
                                       "und deine K/D fällt von {k} auf {l}. Eine Pause könnte sich lohnen.",
                                 a=round(wa), b=round(wr), k=nf(lang, kd(rest), 2), l=nf(lang, kd(after), 2))
    return out
