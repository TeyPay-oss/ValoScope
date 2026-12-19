"""Siegwahrscheinlichkeit im Live-Match.

Ein einfaches, nachvollziehbares Modell statt einer Blackbox: Jeder Faktor wird in „Rang-Stufen“
umgerechnet (eine Stufe = z. B. Gold 1 -> Gold 2) und über eine logistische Kurve in eine
Wahrscheinlichkeit übersetzt. Die Gewichte sind bewusst zurückhaltend – ein einzelnes Match hat viel
Zufall, deshalb bleibt die Schätzung zwischen 20 und 80 %.
"""
from __future__ import annotations

import math

from .i18n import tr

K = 0.14            # Steilheit: 3 Stufen (ein ganzer Rang) Unterschied ≈ 60 %
P_MIN, P_MAX = 0.20, 0.80


def _skill(p) -> float | None:
    tier = ((p.get("rank") or {}).get("tier") or 0)
    if tier < 3:     # ungewertet / unbekannt
        return None
    return tier + min(100, (p.get("rank") or {}).get("rr") or 0) / 100


def _momentum(p) -> float | None:
    """-1 … +1 aus den letzten 5 Competitive-Ergebnissen, Niederlagenserie wiegt extra."""
    rr = ((p.get("form") or {}).get("rr") or [])[:5]
    if len(rr) < 3:
        return None
    res = [1 if x > 0 else -1 if x < 0 else 0 for x in rr]
    m = sum(res) / len(res)
    if len(res) >= 3 and all(r < 0 for r in res[:3]):
        m -= 0.3        # drei Niederlagen in Folge: Tilt-Gefahr
    if len(res) >= 3 and all(r > 0 for r in res[:3]):
        m += 0.15       # Siegesserie
    return max(-1.0, min(1.0, m))


def _act_wr(p) -> float | None:
    act = p.get("act") or {}
    games, wins = act.get("games") or 0, act.get("wins") or 0
    if games < 10:
        return None
    return (wins + 5) / (games + 10) - 0.5      # zur Mitte gezogen, -0.5 … +0.5


def _perf(p) -> float | None:
    sc = p.get("scout") or {}
    if not sc.get("n") or not sc.get("kd"):
        return None
    base = sc.get("lobby_kd") or 1.0
    return max(-0.7, min(0.7, math.log(max(0.2, sc["kd"]) / max(0.2, base))))


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return (sum(xs) / len(xs), len(xs)) if xs else (None, 0)


def _recent_wins(p) -> float | None:
    rr = ((p.get("form") or {}).get("rr") or [])[:5]
    return sum(1 for x in rr if x > 0) / len(rr) if len(rr) >= 3 else None


def predict(players: list[dict], lang: str = "de", tier_name=None) -> dict | None:
    allies = [p for p in players if p.get("side") == "ally"]
    enemies = [p for p in players if p.get("side") == "enemy"]
    if not allies or not enemies:
        return None

    def T(key, **kw):
        return tr(lang, key, **kw)

    factors = []

    def add(key, label, a, e, weight, fmt):
        if a is None or e is None:
            return 0.0
        d = (a - e) * weight
        factors.append({"key": key, "label": label, "ally": fmt(a), "enemy": fmt(e), "delta": d})
        return d

    # 1. Rang (wichtigster Faktor); Spieler ohne Rang zählen mit dem Schnitt ihres Teams
    sa, na = _mean(_skill(p) for p in allies)
    se, ne = _mean(_skill(p) for p in enemies)
    rank_fmt = (lambda v: tier_name(int(v))) if tier_name else (lambda v: f"{v:.1f}")
    total = add("rank", T("Ø Rang"), sa, se, 1.0, rank_fmt)
    # 2. Momentum aus den letzten Matches
    ma, _ = _mean(_momentum(p) for p in allies)
    me, _ = _mean(_momentum(p) for p in enemies)
    d = add("momentum", T("Momentum: Siege in den letzten 5 Matches"), ma, me, 1.2, lambda v: "")
    if d:   # Anzeige als Siegquote statt als abstrakter Wert
        ra, _ = _mean(_recent_wins(p) for p in allies)
        re_, _ = _mean(_recent_wins(p) for p in enemies)
        factors[-1]["ally"], factors[-1]["enemy"] = f"{round(100 * (ra or 0))} %", f"{round(100 * (re_ or 0))} %"
    total += d
    # 3. Siegquote im aktuellen Act
    wa, _ = _mean(_act_wr(p) for p in allies)
    we, _ = _mean(_act_wr(p) for p in enemies)
    total += add("act", T("Siegquote im Act"), wa, we, 3.0, lambda v: f"{round(100 * (v + 0.5))} %")
    # 4. Leistung aus dem Scouting (K/D im Vergleich zur eigenen Lobby)
    pa, npa = _mean(_perf(p) for p in allies)
    pe, npe = _mean(_perf(p) for p in enemies)
    if npa >= 2 and npe >= 2:
        total += add("perf", T("Form (K/D zur Lobby)"), pa, pe, 1.5, lambda v: f"{math.exp(v):.2f}×")
    # 5. Eingespielte Party
    def stack(team):
        sizes = {}
        for p in team:
            if p.get("party") is not None:
                sizes[p["party"]] = sizes.get(p["party"], 0) + 1
        return max(sizes.values()) if sizes else 1
    total += add("party", T("Größte Party"), stack(allies), stack(enemies), 0.3, lambda v: str(int(v)))

    prob = 1 / (1 + math.exp(-K * total))
    prob = max(P_MIN, min(P_MAX, prob))
    for f in factors:   # Anteil am Ergebnis in Prozentpunkten (Näherung um 50 %)
        f["pp"] = round(100 * K * 0.25 * f["delta"], 1)
        del f["delta"]
    known = na + ne
    return {"ally": round(100 * prob), "enemy": 100 - round(100 * prob), "factors": factors,
            "confidence": "low" if known < 6 or len(factors) < 2 else "normal"}
