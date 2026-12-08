"""Draw the four system diagrams (white background, restrained palette, PNG + SVG). No machine-learning architecture or training graphs."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

FIG = Path(__file__).resolve().parents[2] / "SCIENCE-FAIR" / "figures"; FIG.mkdir(exist_ok=True)
INK, BLUE, GREY, LB, LG = "#111111", "#1f4fd1", "#6b6b6b", "#e4ebfb", "#f1f1f1"
plt.rcParams.update({"font.family": "DejaVu Sans", "savefig.facecolor": "white", "figure.facecolor": "white"})


def canvas(w, h, title):
    fig, ax = plt.subplots(figsize=(w * 1.4, h * 1.4)); ax.set_xlim(0, w * 10); ax.set_ylim(0, h * 10); ax.axis("off")
    ax.text(2, h * 10 - 4, title, fontsize=17, fontweight="bold", va="top", color=INK)
    return fig, ax


def box(ax, x, y, w, h, text, fc=LG, ec=INK, bold=False, fs=11.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.5", fc=fc, ec=ec, lw=1.6))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", color=INK, linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, label=None, ls="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.7, linestyle=ls, shrinkA=2, shrinkB=2))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 1.6, label, ha="center", fontsize=10, color=GREY)


def save(fig, name):
    for ext in ("png", "svg"): fig.savefig(FIG / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


# 1. frontend -> backend architecture ------------------------------------------------------------
fig, ax = canvas(13, 7.2, "Stillwell: browser to server")
box(ax, 4, 38, 38, 22, "Browser (React + TypeScript)\n\nVoice recorder · drawing upload\nphoto shrinking · preview\nresults page", LB, BLUE, True)
box(ax, 54, 46, 34, 14, "FastAPI server\nvalidates · converts · calls pipeline", LG, INK, True)
box(ax, 54, 22, 34, 18, "Notebook pipeline\n(production port of notebook 8)\nvoice path · drawing path · fusion", LB, BLUE, True)
box(ax, 96, 46, 30, 14, "FFmpeg\n(audio → MP3)", LG)
box(ax, 96, 28, 30, 14, "PyMuPDF\n(PDF → image)", LG)
box(ax, 96, 10, 30, 14, "Praat-Parselmouth\n(13 voice features)", LG)
box(ax, 54, 4, 34, 14, "Saved model files\n(loaded once at start-up)", LG)
arrow(ax, 42, 52, 54, 52); ax.text(48, 62, "one request:\nrecording + drawing", ha="center", fontsize=10, color=GREY)
arrow(ax, 54, 49, 42, 49)
arrow(ax, 71, 46, 71, 40); arrow(ax, 88, 53, 96, 53); arrow(ax, 88, 48, 96, 36); arrow(ax, 88, 30, 96, 17)
arrow(ax, 71, 18, 71, 22, ls="--")
ax.text(4, 28, "Nothing is stored: each request uses a private temporary\nfolder that is deleted when the request ends.", fontsize=10.5, color=GREY, va="top")
ax.text(4, 12, "Research prototype · not a medical device", fontsize=10.5, color=GREY)
save(fig, "architecture-frontend-backend")

# 2. assessment workflow --------------------------------------------------------------------------
fig, ax = canvas(13, 5.6, "Assessment workflow (what the participant does)")
steps = ["1  Read notice\n& give consent", "2  Voice:\nmicrophone check", "3  3-2-1 countdown,\nthen 10 s “ahhh”", "4  Listen back /\nrecord again", "5  Drawing: blue\npencil on white\npaper, photo", "6  Preview &\nconfirm", "7  Review &\nanalyse", "8  Three results +\nwhat to do next"]
xs = [3 + i * 15.6 for i in range(8)]
for i, (x, s) in enumerate(zip(xs, steps)):
    box(ax, x, 24 if i % 2 == 0 else 24, 13.2, 20, s, LB if i in (2, 4, 7) else LG, BLUE if i in (2, 4, 7) else INK, fs=9.6)
    if i < 7: arrow(ax, x + 13.6, 34, xs[i + 1] - 0.4, 34)
ax.text(3, 14, "Either part can be skipped; each part gives its own result. The combined result needs both.", fontsize=11, color=GREY)
ax.text(3, 7, "A denied microphone, an unreadable photo, or a failed analysis always leads to a plain explanation and a way to try again.", fontsize=11, color=GREY)
save(fig, "assessment-workflow")

# 3. deployment architecture ----------------------------------------------------------------------
fig, ax = canvas(13, 6.2, "Deployment")
box(ax, 3, 28, 22, 18, "Source project\nDockerfile\n(+ Dockerfile.vercel copy)", LG)
box(ax, 36, 40, 26, 14, "Local Docker image\nstillwell:v3\n(hardened test run)", LB, BLUE, True)
box(ax, 36, 12, 26, 16, "Vercel build\n(container runtime, Beta)\nvercel deploy", LB, BLUE, True)
box(ax, 73, 12, 28, 16, "Protected preview\nVercel Authentication ON\nport 7860, 4.5 MB body cap", LB, BLUE, True)
box(ax, 108, 12, 20, 16, "Signed-in\nproject owner\n(login required)", LG)
box(ax, 73, 40, 28, 14, "Earlier images & previews\nv1 · v2 · v2.1 kept", LG, GREY)
arrow(ax, 25, 40, 36, 46); arrow(ax, 25, 33, 36, 22); arrow(ax, 62, 20, 73, 20); arrow(ax, 108, 20, 101, 20)
ax.text(3, 6, "Not used: production deployment, paid hosting, external storage or databases. An earlier Hugging Face attempt stopped at a payment requirement (HTTP 402).", fontsize=10.5, color=GREY)
save(fig, "deployment-architecture")

# 4. audio / image submission pipeline ------------------------------------------------------------
fig, ax = canvas(13, 7.6, "Audio and image submission pipeline")
ax.text(3, 66, "Recording", fontsize=13, fontweight="bold", color=BLUE)
r = ["Browser records\n10 s (WebM/MP4/Ogg)", "Check type, size,\nduration, silence,\nclipping", "FFmpeg → one MP3\n(whole recording,\nnothing trimmed)", "Notebook voice path:\nsteadiest 0.2 s window →\n13 features → log →\nscaler → classifier", "Voice result"]
for i, s in enumerate(r):
    box(ax, 3 + i * 25, 44, 21, 18, s, LB if i in (2, 3) else LG, BLUE if i in (2, 3) else INK, fs=8.6)
    if i < 4: arrow(ax, 24.4 + i * 25, 53, 27.6 + i * 25, 53)
ax.text(3, 30, "Drawing", fontsize=13, fontweight="bold", color=BLUE)
d = ["Photo, PNG, JPEG\nor PDF (≤ 4 MB)", "Check real file type,\nblank page, size", "Convert to lossless\nRGB PNG (blue and\nwhite kept)", "Notebook drawing path:\none resize to 224×224 →\nclassifier", "Drawing result"]
for i, s in enumerate(d):
    box(ax, 3 + i * 25, 6, 21, 18, s, LB if i in (2, 3) else LG, BLUE if i in (2, 3) else INK, fs=8.6)
    if i < 4: arrow(ax, 24.4 + i * 25, 15, 27.6 + i * 25, 15)
box(ax, 93, 29, 34, 11, "Combined result: w × voice + (1 − w) × drawing\n(w read from the saved file)", LB, BLUE, True, fs=9)
arrow(ax, 113.5, 44, 113.5, 40.5); arrow(ax, 113.5, 24, 113.5, 28.5)
save(fig, "audio-image-submission-pipeline")
print("diagrams written to", FIG)
