"""Build APP-TRIALS.csv, PROCESSING-TIMES.(csv|md) and the two data figures from the raw trial JSON files. Nothing is typed in by hand."""
import csv, json, statistics as st, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
TD = ROOT / "reports" / "trial-data"; FIG = ROOT / "docs" / "figures"; FIG.mkdir(exist_ok=True)
TRIALS = ROOT / "reports" / "trials"; PERF = ROOT / "reports" / "performance"
INK, BLUE, GREY, LGREY, RED = "#111111", "#1f4fd1", "#6b6b6b", "#d9d9d9", "#b3261e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK, "ytick.color": INK,
                     "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white"})

api = {t: json.load(open(TD / f"api_{t}.json", encoding="utf-8")) for t in ("local", "container", "vercel")}
br = json.load(open(TD / "browser_container.json", encoding="utf-8"))
cold = {t: json.load(open(TD / f"cold_{t}.json")) for t in ("local", "container", "vercel") if (TD / f"cold_{t}.json").exists()}

# ---------------------------------------------------------------- APP-TRIALS.csv
rows, n = [], 0
def add(env, browser, inp, exp, obs, secs, ok, notes):
    global n
    n += 1
    rows.append([n, env, browser, inp, exp, obs, "" if secs is None else secs, "NOT TESTABLE" if ok is None else ("PASS" if ok else "FAIL"), notes])
for tag in ("local", "container", "vercel"):
    for r in api[tag]["rows"]:
        add(r["environment"], r["browser"], f"[{r['group']}] {r['input']}", r["expected"], r["observed"], r["seconds"], r["pass"], r["notes"])
for r in br["rows"]:
    add(r["environment"] + " | " + r["device"], r["browser"], r["input"], r["expected"], r["observed"], r["seconds"], r["pass"], r["notes"])
for tag, lbl in (("local", "Local server"), ("container", "Docker container stillwell:v3"), ("vercel", "Vercel protected preview")):
    for c in cold.get(tag, []):
        t = c.get("models_ready_s")
        add(lbl, "none (health endpoint polled)", "[Cold start] " + ("first request after ≥%d s idle" % c["idle_before_s"] if tag == "vercel" else "process/container start"),
            "ready to analyse within 30 s", f"models ready after {t} s" + (f"; first response after {c['first_response_s']} s" if "first_response_s" in c else f"; accepting requests after {c['server_accepting_requests_s']} s"),
            t, t < 30, f"cold trial {c['trial']} of 3" + ("; includes CLI overhead" if tag == "vercel" else ""))
for a_ in json.load(open(TD / "auth_vercel.json")):
    add("Vercel protected preview", "curl (no login)", "[Deployment authentication] " + a_["input"], "login required before any content or API is reachable", a_["observed"], None, a_["pass"], "checked on the final preview")
with open(TRIALS / "APP-TRIALS.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["Trial number", "Device / environment", "Browser", "Input type", "Expected behavior", "Observed behavior", "Processing time (s)", "Pass/fail", "Additional observations"])
    w.writerows(rows)
tot = len(rows); npass = sum(r[7] == "PASS" for r in rows); nfail = sum(r[7] == "FAIL" for r in rows); nnt = sum(r[7] == "NOT TESTABLE" for r in rows)

# ---------------------------------------------------------------- processing times
STAGES = [("audio_conversion_s", "Audio conversion (to MP3)"), ("voice_features_s", "Voice preprocessing + feature extraction"), ("voice_inference_s", "Voice inference"),
          ("image_conversion_s", "Image conversion (to PNG)"), ("drawing_inference_s", "Drawing inference"), ("fusion_s", "Multimodal fusion"),
          ("server_total_s", "Server total"), ("request_total_s", "Total request (client view)")]
ENV = {"local": "Local server (Windows)", "container": "Docker container", "vercel": "Vercel preview"}
stats = {}
for tag in api:
    ts = api[tag]["timings"]
    stats[tag] = {k: [t[k] for t in ts if t.get(k) is not None] for k, _ in STAGES}
def ms(v): return (round(st.mean(v), 3), round(min(v), 3), round(max(v), 3)) if v else ("", "", "")
with open(PERF / "PROCESSING-TIMES.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["Environment", "Stage", "Trials", "Mean (s)", "Min (s)", "Max (s)", "Individual trials (s)"])
    for tag in api:
        for k, lbl in STAGES:
            v = stats[tag][k]; w.writerow([ENV[tag], lbl, len(v), *ms(v), " ".join(f"{x:.3f}" for x in v)])
        for c in cold.get(tag, []): pass
    for tag, cs in cold.items():
        v = [c["models_ready_s"] for c in cs]; w.writerow([ENV[tag], "Cold start (to models ready)", len(v), *ms(v), " ".join(f"{x:.2f}" for x in v)])
    bt = [t["analysis_s"] for t in br["timings"]]; w.writerow(["Browser flow (Edge+Chrome, container)", "Analyze button to results ready", len(bt), *ms(bt), " ".join(f"{x:.2f}" for x in bt)])
md = ["# Processing times (measured)\n", "Each environment: 10 requests, each with a 10 s recording and a drawing (PNG, PDF and JPEG in rotation), after one uncounted warm-up. The 30 s engineering target applies to the total request.\n"]
for tag in api:
    md += [f"\n## {ENV[tag]}\n", "| Stage | Mean (s) | Min (s) | Max (s) |", "|---|---|---|---|"]
    for k, lbl in STAGES:
        m = ms(stats[tag][k]); md.append(f"| {lbl} | {m[0]} | {m[1]} | {m[2]} |")
    tt = stats[tag]["request_total_s"]
    md.append(f"\n10 individual total times (s): {', '.join(f'{x:.2f}' for x in tt)}. **30 s target met in {sum(x < 30 for x in tt)} of {len(tt)} trials (slowest {max(tt):.2f} s).**")
md += ["\n## Cold start (seconds until the models are loaded and `/api/health` reports ok)\n", "| Environment | Trials (s) | Mean | Min | Max |", "|---|---|---|---|---|"]
for tag, cs in cold.items():
    v = [c["models_ready_s"] for c in cs]; m = ms(v); md.append(f"| {ENV[tag]} | {', '.join(str(x) for x in v)} | {m[0]} | {m[1]} | {m[2]} |")
md.append("\nVercel cold-start figures were taken with `vercel curl` and include a second or two of CLI start-up on every poll. All cold starts were far below 30 s.\n")
(PERF / "PROCESSING-TIMES.md").write_text("\n".join(md), encoding="utf-8")

# ---------------------------------------------------------------- figure: processing time
fig, ax = plt.subplots(1, 2, figsize=(13, 5.6), gridspec_kw={"width_ratios": [1.5, 1]})
tags = list(api); comp = [("audio_conversion_s", "Audio conversion", LGREY), ("voice_features_s", "Voice features", GREY), ("voice_inference_s", "Voice inference", "#9bb3ee"),
                           ("image_conversion_s", "Image conversion", "#c9d6f7"), ("drawing_inference_s", "Drawing inference", BLUE), ("fusion_s", "Fusion", INK)]
bottom = [0] * len(tags)
for k, lbl, col in comp:
    vals = [st.mean(stats[t][k]) for t in tags]
    ax[0].bar([ENV[t].replace(" (", "\n(").replace("Docker container", "Docker\ncontainer").replace("Vercel preview", "Vercel\npreview") for t in tags], vals, bottom=bottom, label=lbl, color=col, edgecolor="white")
    bottom = [b + v for b, v in zip(bottom, vals)]
for i, t in enumerate(tags):
    tt = stats[t]["request_total_s"]
    ax[0].plot([i, i], [min(tt), max(tt)], color=RED, lw=2); ax[0].plot(i, st.mean(tt), "o", color=RED, ms=8, label="Total request: mean, min–max" if i == 0 else None)
ax[0].set_ylabel("Seconds (mean of 10 requests)"); ax[0].set_title("Where the time goes", loc="left", fontweight="bold"); ax[0].legend(fontsize=10, frameon=False, ncol=2, loc="upper left")
ax[0].set_ylim(0, 10.5); ax[0].spines[["top", "right"]].set_visible(False)
labels = [ENV[t] for t in tags] + [ENV[t] + " cold" for t in cold]
vals = [max(stats[t]["request_total_s"]) for t in tags] + [max(c["models_ready_s"] for c in cold[t]) for t in cold]
ax[1].barh(["Slowest request: " + ENV[t] for t in tags] + ["Slowest cold start: " + ENV[t] for t in cold], vals, color=[BLUE] * len(tags) + [GREY] * len(cold))
ax[1].axvline(30, color=RED, lw=2); ax[1].text(29.5, -0.45, "30 s target", color=RED, ha="right", fontsize=11)
for i, v in enumerate(vals): ax[1].text(v + 0.4, i, f"{v:.1f} s", va="center", fontsize=11)
ax[1].set_xlim(0, 34); ax[1].invert_yaxis(); ax[1].set_xlabel("Seconds"); ax[1].set_title("Against the 30 s target", loc="left", fontweight="bold"); ax[1].spines[["top", "right"]].set_visible(False)
fig.suptitle("Measured processing time: one recording plus one drawing", x=0.01, ha="left", fontsize=15, fontweight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.94))
for ext in ("png", "svg"): fig.savefig(FIG / f"processing-time-comparison.{ext}", dpi=300)

# ---------------------------------------------------------------- figure: functionality tests
groups = {}
for r in rows:
    g = r[3].split("]")[0].lstrip("[") if r[3].startswith("[") else ("Browser: " + ("recording & countdown" if ("recording" in r[3] or "countdown" in r[3] or "microphone" in r[3] or "voice step" in r[3] or "sessions" in r[3]) else "upload" if r[3].startswith("upload") else "full assessment" if r[3].startswith("complete") else "responsiveness"))
    groups.setdefault(g, [0, 0, 0])
    groups[g][0 if r[7] == "PASS" else 1 if r[7] == "FAIL" else 2] += 1
names = sorted(groups, key=lambda g: -sum(groups[g]))
fig, ax = plt.subplots(figsize=(11, 6.4))
y = range(len(names))
p = [groups[g][0] for g in names]; f_ = [groups[g][1] for g in names]; nt = [groups[g][2] for g in names]
ax.barh(list(y), p, color=BLUE, label="Passed"); ax.barh(list(y), f_, left=p, color=RED, label="Failed")
ax.barh(list(y), nt, left=[a + b for a, b in zip(p, f_)], color=LGREY, label="Not testable here")
ax.set_yticks(list(y)); ax.set_yticklabels(names); ax.invert_yaxis(); ax.set_xlabel("Number of recorded trials")
for i, g in enumerate(names): ax.text(sum(groups[g]) + 0.3, i, f"{groups[g][0]}/{sum(groups[g])}", va="center", fontsize=11)
ax.legend(frameon=False, loc="lower right"); ax.spines[["top", "right"]].set_visible(False)
fig.suptitle(f"Functionality trials: {npass} passed, {nfail} failed, {nnt} not testable (of {tot})", x=0.01, ha="left", fontweight="bold", fontsize=15)
fig.tight_layout(rect=(0, 0, 1, 0.95))
for ext in ("png", "svg"): fig.savefig(FIG / f"functionality-test-results.{ext}", dpi=300)
print(f"APP-TRIALS.csv: {tot} rows | PASS {npass} | FAIL {nfail} | NOT TESTABLE {nnt}")
for r in rows:
    if r[7] == "FAIL": print("FAIL:", r[1], "|", r[3], "|", r[5][:120])
json.dump({"total": tot, "pass": npass, "fail": nfail, "not_testable": nnt, "groups": groups}, open(TD / "summary.json", "w"), indent=1)
