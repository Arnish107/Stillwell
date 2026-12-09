"""Edit the recorded assessment into the 1920x1080 demonstration video.

    python video/build.py <recording_dir> <out.mp4>

Inputs (made by record.mjs and narrate.py): <recording_dir>/frames, frames.json, markers.json; video/build/narration*.
Everything the viewer sees on screen is the real recording; the edit only trims, speeds up the waiting parts (labelled on screen),
dissolves between steps, and adds subtitles, step labels, the closing card, the narration and a quiet music bed.
Needs ffmpeg on PATH and `node` with playwright-core (for overlays.mjs).
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
REC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
BUILD = HERE / "build"
W, H, FPS = 1920, 1080, 30
URL = "stillwell-ten.vercel.app"
CLOSING_TEXT = "An experimental research prototype. Not a medical diagnosis."
OV = 0.14        # dissolve between steps
OV_END = 0.45    # dissolve into the closing card

frames = json.loads((REC / "frames.json").read_text())
M = json.loads((REC / "markers.json").read_text())
T0 = frames[0]["t"]
raw = lambda name, plus=0.0: M[name] - T0 + plus

# (name, raw start, raw end, seconds on screen, group label)
VOICE, DRAW, PIPE, RES = "Step 1 · Voice recording", "Step 2 · Hand-drawn wave", "Step 3 · Classification pipeline", "Result from the running pipeline"
PIECES = [
    ("home",       raw("home"),          raw("start_click"),   5.0, None),
    ("intro",      raw("start_click"),   raw("voice_page"),    1.7, None),
    ("voice_info", raw("voice_page"),    raw("prepare"),       0.9, VOICE),
    ("mic_ready",  raw("prepare"),       raw("begin"),         0.7, VOICE),
    ("countdown",  raw("begin"),         raw("recording"),     1.5, VOICE),
    ("recording",  raw("recording"),     raw("rec_done"),      3.2, VOICE),
    ("rec_done",   raw("rec_done"),      raw("drawing_page"),  0.8, VOICE),
    ("drawing",    raw("drawing_page"),  raw("review"),        3.2, DRAW),
    ("review",     raw("review"),        raw("analyze"),       0.8, DRAW),
    ("processing", raw("analyze"),       raw("result"),        2.4, PIPE),
    ("result",     raw("result"),        raw("end"),          10.4, RES),
]
CLOSING_LEN = 1.6
NARRATION_START = [0.3, 7.6, 14.9, 21.1, 27.5]   # seconds at which each sentence begins

# ---- timeline
T, t = [], 0.0
for p in PIECES:
    T.append(t); t += p[3]
T_CLOSE, TOTAL = t, t + CLOSING_LEN
nar = json.loads((BUILD / "narration.json").read_text())
clip_len = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(BUILD / "narration" / c["file"])])) for c in nar["clips"]]
for i, (s, d) in enumerate(zip(NARRATION_START, clip_len)):
    nxt = NARRATION_START[i + 1] if i + 1 < len(NARRATION_START) else T_CLOSE + 1.2
    assert s + d < nxt - 0.15, f"sentence {i + 1} ({s}+{d:.2f}) overlaps the next one"
print(f"total {TOTAL:.2f} s; closing card at {T_CLOSE:.2f}; narration ends {NARRATION_START[-1] + clip_len[-1]:.2f}")

# ---- raw video at constant 30 fps from the screencast frames
RAWV = BUILD / "raw.mp4"
lines = []
for i, f in enumerate(frames):
    d = (frames[i + 1]["t"] - f["t"]) if i + 1 < len(frames) else max(3.0, M["end"] + 1.0 - f["t"])   # a still page sends no new frames: hold the last one to the end
    lines += [f"file '{(REC / 'frames' / f['f']).as_posix()}'", f"duration {max(d, 0.001):.4f}"]
lines.append(f"file '{(REC / 'frames' / frames[-1]['f']).as_posix()}'")
(BUILD / "frames.txt").write_text("\n".join(lines))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(BUILD / "frames.txt"), "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos:out_range=tv,format=yuv420p",
                "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", str(RAWV)], check=True)

# ---- subtitles from the narration's own word timings
def with_punctuation(clip):
    """The word timings come without punctuation; put the script's own punctuation back when the words line up one to one."""
    tokens = clip["text"].split()
    words = [dict(w) for w in clip["words"]]
    if len(tokens) == len(words):
        for w, tok in zip(words, tokens): w["text"] = tok
    return words
def chunks(words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        text = " ".join(x["text"] for x in cur)
        if (w["text"].endswith(",") and len(text) >= 24) or len(text) >= 46:
            out.append(cur); cur = []
    if cur:
        if out and len(" ".join(x["text"] for x in cur)) < 14: out[-1] += cur
        else: out.append(cur)
    return out
cues = []
for i, c in enumerate(nar["clips"]):
    for ch in chunks(with_punctuation(c)):
        cues.append({"text": " ".join(x["text"] for x in ch), "start": NARRATION_START[i] + ch[0]["start"] - 0.05, "end": NARRATION_START[i] + ch[-1]["end"] + 0.12})
for a, b in zip(cues, cues[1:]):
    a["end"] = min(a["end"], b["start"] - 0.02)
(BUILD / "subtitles.srt").write_text("\n".join(
    f"{n}\n{int(c['start'] // 3600):02}:{int(c['start'] % 3600 // 60):02}:{c['start'] % 60:06.3f}".replace(".", ",") + " --> " +
    f"{int(c['end'] // 3600):02}:{int(c['end'] % 3600 // 60):02}:{c['end'] % 60:06.3f}".replace(".", ",") + f"\n{c['text']}\n"
    for n, c in enumerate(cues, 1)), encoding="utf-8")

# ---- overlay images
items, overlays = [], []   # overlays: (file, x_expr, y_expr, start, end)
for n, c in enumerate(cues):
    items.append({"file": f"sub{n}.png", "kind": "sub", "text": c["text"]})
    # on the result page the bottom of the screen holds the disclaimer, so its subtitles sit in the empty header band instead
    on_result = c["start"] >= T[[p[0] for p in PIECES].index("result")] - 0.3
    overlays.append((f"sub{n}.png", "(W-w)/2", "14" if on_result else "H-h-64", c["start"], c["end"]))
groups = {}
for i, p in enumerate(PIECES):
    if p[4]: groups.setdefault(p[4], [T[i], T[i] + p[3]])[1] = T[i] + p[3]
for g, (a, b) in groups.items():
    f = f"tag{len(items)}.png"; items.append({"file": f, "kind": "tag", "text": g}); overlays.append((f, "W-w-56", "120", a + 0.1, b))
for i, p in enumerate(PIECES):
    speed = (p[2] - p[1]) / p[3]
    if speed >= 1.5 and p[4]:
        f = f"badge{i}.png"; items.append({"file": f, "kind": "badge", "text": f"sped up {speed:.0f}×"}); overlays.append((f, "W-w-56", "166", T[i] + 0.1, T[i] + p[3]))
items.append({"file": "closing.png", "kind": "closing", "text": CLOSING_TEXT})
spec = {"fonts": {"sans": str(HERE.parent / "frontend/src/assets/fonts/ApfelGrotezk-Mittel.woff2"),
                  "mono": str(HERE.parent / "frontend/node_modules/@fontsource-variable/geist-mono/files/geist-mono-latin-wght-normal.woff2")},
        "url": URL, "items": items}
(BUILD / "overlay_spec.json").write_text(json.dumps(spec, indent=1))
subprocess.run(["node", str(HERE / "overlays.mjs"), str(BUILD / "overlay_spec.json"), str(BUILD / "overlays")], check=True)

# ---- ffmpeg graph
inputs = ["-i", str(RAWV), "-loop", "1", "-t", f"{CLOSING_LEN + OV_END:.2f}", "-i", str(BUILD / "overlays" / "closing.png")]
for f in sorted({o[0] for o in overlays}):
    inputs += ["-i", str(BUILD / "overlays" / f)]
ov_idx = {f: 2 + i for i, f in enumerate(sorted({o[0] for o in overlays}))}
n_clips = len(nar["clips"]); a0 = 2 + len(ov_idx)
for c in nar["clips"]:
    inputs += ["-i", str(BUILD / "narration" / c["file"])]

g = [f"[0:v]split={len(PIECES)}" + "".join(f"[r{i}]" for i in range(len(PIECES)))]
for i, p in enumerate(PIECES):
    ov = OV if i < len(PIECES) - 1 else OV_END
    L = p[3] + ov
    speed = (p[2] - p[1]) / p[3]
    g.append(f"[r{i}]trim=start={p[1]:.3f}:end={p[1] + L * speed:.3f},setpts=(PTS-STARTPTS)/{speed:.5f},fps={FPS}[c{i}]")
chain, cum = "c0", PIECES[0][3]
for i in range(1, len(PIECES)):
    ov = OV
    g.append(f"[{chain}][c{i}]xfade=transition=fade:duration={ov}:offset={T[i]:.3f}[x{i}]"); chain = f"x{i}"
g.append(f"[1:v]fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[card]")
g.append(f"[{chain}][card]xfade=transition=fade:duration={OV_END}:offset={T_CLOSE:.3f}[body]")
cur = "body"
for k, (f, x, y, a, b) in enumerate(overlays):
    g.append(f"[{cur}][{ov_idx[f]}:v]overlay=x={x}:y={y}:enable='between(t,{a:.3f},{b:.3f})':format=auto[o{k}]"); cur = f"o{k}"
g.append(f"[{cur}]fade=t=in:st=0:d=0.35:color=#f5f0e4,fade=t=out:st={TOTAL - 0.4:.3f}:d=0.4:color=#f5f0e4,format=yuv420p[vout]")

# audio: narration sentences at their start times + a soft synthetic pad (no third-party music)
for i, s in enumerate(NARRATION_START):
    g.append(f"[{a0 + i}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={int(s * 1000)}:all=1[n{i}]")
g.append("".join(f"[n{i}]" for i in range(n_clips)) + f"amix=inputs={n_clips}:normalize=0,volume=1.6[nar]")
chord = lambda freqs: "+".join(f"{a}*sin(2*PI*{f}*t)" for f, a in freqs)
g.append(f"aevalsrc='{chord([(110, .30), (164.81, .22), (220, .22), (277.18, .16)])}':s=48000:d={TOTAL:.2f}:c=stereo,afade=t=out:st={T_CLOSE - 3:.2f}:d=3[pa]")
g.append(f"aevalsrc='{chord([(92.5, .30), (138.59, .22), (185, .22), (233.08, .16)])}':s=48000:d={TOTAL:.2f}:c=stereo,afade=t=in:st={T_CLOSE / 2 - 2:.2f}:d=4[pb]")
g.append(f"[pa][pb]amix=inputs=2:normalize=0,lowpass=f=700,tremolo=f=0.2:d=0.35,afade=t=in:st=0:d=2,afade=t=out:st={TOTAL - 2.2:.2f}:d=2.2,volume=0.045[mus]")
g.append(f"[nar][mus]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=7,atrim=0:{TOTAL:.2f}[aout]")

(BUILD / "graph.txt").write_text(";\n".join(g))
subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-/filter_complex", str(BUILD / "graph.txt"), "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{TOTAL:.2f}", str(OUT)], check=True)
print("wrote", OUT)
json.dump({"total": TOTAL, "pieces": [(p[0], round(T[i], 2), p[3]) for i, p in enumerate(PIECES)], "close": T_CLOSE, "narration_start": NARRATION_START,
           "cues": cues}, open(BUILD / "timeline.json", "w"), indent=1)

# ---- the narration on its own (separate file), and the subtitles next to the video
nar_inputs, nar_graph = [], []
for i, c in enumerate(nar["clips"]):
    nar_inputs += ["-i", str(BUILD / "narration" / c["file"])]
    nar_graph.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=mono,adelay={int(NARRATION_START[i] * 1000)}:all=1[n{i}]")
nar_graph.append("".join(f"[n{i}]" for i in range(n_clips)) + f"amix=inputs={n_clips}:normalize=0,volume=1.6,apad=whole_dur={TOTAL:.2f},atrim=0:{TOTAL:.2f}[a]")
subprocess.run(["ffmpeg", "-y", "-v", "error", *nar_inputs, "-filter_complex", ";".join(nar_graph), "-map", "[a]", "-c:a", "libmp3lame", "-b:a", "160k",
                str(OUT.with_name("stillwell-narration.mp3"))], check=True)
import shutil; shutil.copy(BUILD / "subtitles.srt", OUT.with_name("stillwell-subtitles.srt"))
