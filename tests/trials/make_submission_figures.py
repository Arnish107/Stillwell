"""Figures 1-6 for the rubric paragraphs: copies of the app diagrams plus a model-design diagram and a corrected pipeline."""
import shutil
from pathlib import Path
exec(open(Path(__file__).with_name("make_diagrams.py"), encoding="utf-8").read().split("# 1. frontend")[0].replace("Path(__file__).resolve().parents[2]", "Path.cwd()").replace('"SCIENCE-FAIR" / "figures"', '"SUBMISSION" / "figures"'))
SF = Path.cwd() / "SCIENCE-FAIR"

# Figure 2: model design, data partitions and fusion
fig, ax = canvas(13, 8.0, "Model design, data partitioning and fusion")
ax.text(3, 70, "Voice branch (split by person)", fontsize=13, fontweight="bold", color=BLUE)
v = ["195 recordings,\n32 name-based IDs\n(public dataset)", "Train 135 rec. / 22\nValidation 18 / 3\nTest 42 / 7", "13 features:\nlog of 12 (not HNR),\nthen standardise\n(fit on training)", "Logistic regression\nbalanced classes,\nC = 0.03"]
w = ["1,734 wave images\n888 comparison\n846 Parkinson", "Stratified by image\nTrain 1,387\nValidation 173\nTest 174", "RGB, one resize to\n224 × 224,\nMobileNetV2\ninput scaling", "MobileNetV2 (frozen,\nImageNet) → average\npooling → dropout 0.3\n→ 2-class softmax"]
for row, y, items in ((0, 49, v), (1, 22, w)):
    for i, s in enumerate(items):
        box(ax, 3 + i * 25, y, 21, 17, s, LB if i == 3 else LG, BLUE if i == 3 else INK, fs=9)
        if i < 3: arrow(ax, 24.4 + i * 25, y + 8.5, 27.6 + i * 25, y + 8.5)
ax.text(3, 43, "Drawing branch (split by image; no person IDs)", fontsize=13, fontweight="bold", color=BLUE)
box(ax, 105, 31, 22, 25, "Late fusion\nw·voice +\n(1 − w)·drawing\n\nw tested 0 to 1\nin steps of 0.05\non validation", LB, BLUE, True, fs=9.5)
arrow(ax, 99.4, 57.5, 104.6, 50); arrow(ax, 99.4, 30.5, 104.6, 38)
ax.text(3, 13, "Selected voice weight w = 0.0 (weights 0.00, 0.05 and 0.10 tied; the first is kept), so the combined output equals the drawing output.", fontsize=11, color=INK)
ax.text(3, 7, "Fusion was evaluated on SIMULATED pairs: a recording and a drawing from different people with the same class label.", fontsize=11, color=GREY)
save(fig, "figure2-model-design")

# Figure 3: submission pipeline, including the margin crop the app applies before the model
src = open(Path.cwd() / "tests/trials/make_diagrams.py", encoding="utf-8").read()
src = "# 4. audio" + src.split("# 4. audio")[1]
src = src.replace(r"Convert to lossless\nRGB PNG (blue and\nwhite kept)", r"Trim blank margin,\nsave lossless RGB PNG\n(colors kept)")
src = src.replace('"audio-image-submission-pipeline"', '"figure3-preprocessing-pipeline"')
exec(src)

for ext in ("png", "svg"):
    shutil.copy(SF / f"figures/architecture-frontend-backend.{ext}", FIG / f"figure1-system-architecture.{ext}")
    shutil.copy(SF / f"figures/assessment-workflow.{ext}", FIG / f"figure4-assessment-workflow.{ext}")
    shutil.copy(SF / f"figures/deployment-architecture.{ext}", FIG / f"figure6-deployment.{ext}")
shutil.copy(SF / "screenshots/desktop-07-drawing-instructions.png", FIG / "figure5-drawing-instructions.png")
