"""Assemble MESSAGE-TO-PARTNER.md from hand-written parts plus generated tables (so every number comes from the data files)."""
import csv, re, json, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]; SF = R / "SCIENCE-FAIR"
email = (R / "EMAIL-TO-PARTNER.md").read_text(encoding="utf-8")
blocks = {}
for part in re.split(r"\n(?=## )", email):
    m = re.match(r"## (\d+)\. ", part)
    if m: blocks[int(m.group(1))] = part.split("\n", 1)[1].strip("\n- ")
def body(n): return blocks[n].replace("section 5, problem 16", "section 7, problem 16")

rows = list(csv.DictReader(open(SF / "APP-TRIALS.csv", encoding="utf-8-sig")))
def envkey(r):
    e = r["Device / environment"]
    if "on localhost" in e: return "Browser (container)"
    if "Vercel" in e: return "Vercel"
    if "Local server" in e: return "Local"
    if "container" in e.lower(): return "Container"
    return e
ENVS = ["Local", "Container", "Vercel", "Browser (container)"]
def norm(t):
    t = re.sub(r"#\d+", "#n", t); t = re.sub(r"timing trial \d+", "timing trial n", t); t = re.sub(r", recording \d/3|recording \d/3", "recording n/3", t)
    t = re.sub(r"\d+/3", "n/3", t); return t
agg = collections.OrderedDict()
for r in rows:
    if envkey(r) == "Browser (container)": continue
    g = r["Input type"]; grp = g.split("]")[0].lstrip("[") if g.startswith("[") else "?"
    name = norm(g.split("] ", 1)[1] if "] " in g else g)
    k = (grp, name); agg.setdefault(k, {"exp": r["Expected behavior"], "res": collections.defaultdict(lambda: [0, 0, 0])})
    agg[k]["res"][envkey(r)][{"PASS": 0, "FAIL": 1}.get(r["Pass/fail"], 2)] += 1
def cell(c): return "-" if not c else f"{c[0]}/{sum(c)}" + (f" ({c[1]} FAIL)" if c[1] else "") + (f" ({c[2]} not testable)" if c[2] else "")
A = ["| Group | Test case | Expected | Local | Container | Vercel |", "|---|---|---|---|---|---|"]
for (grp, name), v in agg.items():
    A.append(f"| {grp} | {name[:110]} | {v['exp'][:150]} | " + " | ".join(cell(v["res"].get(e)) for e in ENVS[:3]) + " |")
B = ["| # | Browser | Device | Test | Observed | Time (s) | Result |", "|---|---|---|---|---|---|---|"]
n = 0
for r in rows:
    if envkey(r) != "Browser (container)": continue
    n += 1; dev = r["Device / environment"].split("|")[-1].strip()
    B.append(f"| {n} | {r['Browser'].split()[0]} {r['Browser'].split()[1]} | {dev[:40]} | {r['Input type'][:70]} | {r['Observed behavior'][:260]} | {r['Processing time (s)']} | {r['Pass/fail']} |")
proc = (SF / "PROCESSING-TIMES.md").read_text(encoding="utf-8").split("\n", 1)[1].replace("\n## ", "\n#### ").replace("\n# ", "\n### ")
prob = (SF / "PROBLEMS-AND-SOLUTIONS.md").read_text(encoding="utf-8").split("\n", 2)[2]
trif = (SF / "TRIFOLD-CONTENT.md").read_text(encoding="utf-8").split("\n", 2)[2].replace("\n## ", "\n### ")
cfg = (SF / "DEPLOYMENT.md").read_text(encoding="utf-8")
cfg = cfg[cfg.index("## Configuration that matters"):cfg.index("## Verification of the final build")].replace("## ", "### ", 1)
tmpl = (R / "tests/trials/message_template.md").read_text(encoding="utf-8")
for k, v in {"{{OVERVIEW}}": body(1), "{{INTEGRATION}}": body(2), "{{DEPLOYMENT}}": body(3), "{{TRIALS}}": body(4), "{{SECURITY}}": body(6), "{{MODELSTATS}}": body(10), "{{LINK}}": body(12), "{{UNVERIFIED}}": body(13),
             "{{PROCESSING}}": proc, "{{PROBLEMS}}": prob, "{{TRIFOLD}}": trif, "{{APPX_A}}": "\n".join(A), "{{APPX_B}}": "\n".join(B), "{{CONFIG}}": cfg}.items():
    tmpl = tmpl.replace(k, v)
tmpl = re.sub(r"(?m)^#{3,4} 4\.(\d) ", r"#### 6.\1 ", tmpl)
tmpl = tmpl.replace("(see section 5, problem 7)", "(see section 7, problem 7)")
(R / "MESSAGE-TO-PARTNER.md").write_text(tmpl, encoding="utf-8")
print(len(tmpl.splitlines()), "lines;", len(agg), "distinct API test cases;", n, "browser rows;", re.findall(r"section \d+", tmpl)[:20])
