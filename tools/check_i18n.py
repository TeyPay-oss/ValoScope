"""Prüft, ob jeder Text der App in allen Sprachen übersetzt ist.

    python tools/check_i18n.py          -> Bericht, Exit-Code 1 bei Lücken
    python tools/check_i18n.py --keys   -> nur alle Frontend-Schlüssel ausgeben
"""
import ast
import json
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)


def js_string(s):
    return json.loads('"' + s + '"')


def frontend_keys():
    app = open(os.path.join(ROOT, "web", "app.js"), encoding="utf8").read()
    keys = {js_string(m) for m in re.findall(r'\bt\("((?:[^"\\]|\\.)*)"', app)}
    # Labels, die als Variable an t() gehen
    for block in re.findall(r"subs: \[(.*?)\]\s*\}", app):
        keys |= set(re.findall(r'\["\w+", "([^"]+)"\]', block))
    bases = re.search(r"const RANK_BASES = \[(.*?)\];", app).group(1)
    keys |= set(re.findall(r'"([^"]+)"', bases))
    verdict = re.search(r"const VERDICT = \{(.*?)\};", app, re.S).group(1)
    keys |= {m for m in re.findall(r'\[\s*"([^"]+)", "var', verdict)} | set(re.findall(r'\["(kein Gefecht)"', verdict))
    upd = re.search(r"const UPDATE_ERR = \{(.*?)\};", app, re.S).group(1)
    keys |= set(re.findall(r':\s*"([^"]+)"', upd))
    cat = re.search(r"const CAT = \{(.*?)\};", app).group(1)
    keys |= set(re.findall(r'"([^"]+)"', cat)) - {"ability", "spike", "melee", "other"}
    gloss = re.search(r"const GLOSSARY = \{(.*?)\};", app, re.S).group(1)
    keys |= set(re.findall(r':\s*"([^"]+)"', gloss))   # Erklärungen (die Schlüssel sind bereits übersetzte Labels)
    html = open(os.path.join(ROOT, "web", "index.html"), encoding="utf8").read()
    keys |= {m.strip() for m in re.findall(r"data-i18n>([^<]+)<", html)}
    keys |= set(re.findall(r'data-i18n-title="([^"]+)"', html))
    return keys


def frontend_dict():
    js = os.path.join(ROOT, "web", "i18n.js")
    out = subprocess.run(["node", "-e", f"global.window={{}};require({json.dumps(js)});"
                                        "console.log(JSON.stringify(window.I18N))"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return json.loads(out)


def backend_keys():
    keys = set()
    for fn in ("coach.py", "deaths.py", "service.py", "riot.py", "i18n.py", "utility.py", "scout.py", "prediction.py", "insights.py", "progress.py", "ask.py"):
        tree = ast.parse(open(os.path.join(ROOT, "valoscope", fn), encoding="utf8").read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                args = node.args
                if node.func.id == "T" and args and isinstance(args[0], ast.Constant):
                    keys.add(args[0].value)
                if node.func.id == "tr" and len(args) > 1 and isinstance(args[1], ast.Constant):
                    keys.add(args[1].value)
                if node.func.id == "RiotNotRunning" and args and isinstance(args[0], ast.Constant):
                    keys.add(args[0].value)
            if isinstance(node, ast.Assign) and any(getattr(t, "attr", "") == "status_msg" for t in node.targets):
                if isinstance(node.value, ast.Constant):
                    keys.add(node.value.value)
    from valoscope import coach, deaths, i18n, progress, utility
    keys |= {x for pair in progress.TEXT.values() for x in pair} | set(progress.REASON.values()) | set(progress.NEED_TEXT.values())
    keys |= {m[0] for m in progress.METRICS.values() if m[0] not in ("ACS", "K/D", "ADR", "KAST")}
    keys |= set(utility.AGENT_TIPS.values()) | set(utility.DEFENSE_TIPS.values())
    keys |= {"{name} weiter ausbauen", "{name} halten", "Ziel: im Schnitt mindestens {v} über die nächsten {n} Matches",
             "Ziel: im Schnitt höchstens {v} über die nächsten {n} Matches"}
    keys |= set(utility.CAT_LABEL.values())
    keys |= set(coach.ROLE_FOCUS.values()) | {c[1] for c in coach.COMPARE if c[1] not in ("ACS", "K/D", "ADR", "KAST")}
    keys |= {b[2] for b in deaths.DIST_BUCKETS + deaths.TIME_BUCKETS}
    keys |= {v for v in deaths.ABILITY_SLOTS.values() if len(v) > 1}
    keys |= set(i18n.ROLES.values())
    return keys


def main():
    fk = frontend_keys()
    if "--keys" in sys.argv:
        print("\n".join(sorted(fk)))
        return 0
    ok = True
    fd = frontend_dict()
    for k in sorted(fk):
        row = fd.get(k)
        if not row or len(row) != 3 or not all(row):
            print("Frontend fehlt:", repr(k))
            ok = False
    unused = set(fd) - fk
    for k in sorted(unused):
        print("Frontend unbenutzt:", repr(k))
    from valoscope.i18n import TR
    for k in sorted(backend_keys()):
        if k.startswith("Netzwerkfehler"):
            continue
        row = TR.get(k, {})
        miss = [l for l in ("en", "fr", "ru") if not row.get(l)]
        if miss:
            print("Backend fehlt:", repr(k), miss)
            ok = False
    for q, row in __import__("valoscope.i18n", fromlist=["QUEUES"]).QUEUES.items():
        if set(row) != {"de", "en", "fr", "ru"}:
            print("Modus unvollständig:", q)
            ok = False
    print(f"{len(fk)} Frontend-Texte, {len(backend_keys())} Backend-Texte geprüft:", "alles übersetzt" if ok else "LÜCKEN")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
