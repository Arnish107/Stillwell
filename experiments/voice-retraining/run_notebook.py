"""experiment_source.py -> voice-retraining.ipynb, executed top to bottom so the saved outputs are real."""
import re
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
cells = []
for chunk in re.split(r"(?m)^# %%", (HERE / "experiment_source.py").read_text(encoding="utf-8"))[1:]:
    head, body = chunk.split("\n", 1)
    if "[markdown]" in head:
        cells.append(nbf.v4.new_markdown_cell("\n".join(l[2:] for l in body.strip().splitlines())))
    else:
        cells.append(nbf.v4.new_code_cell(body.strip()))
nb = nbf.v4.new_notebook(cells=cells)
try:
    NotebookClient(nb, timeout=3600, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
finally:
    nbf.write(nb, HERE / "voice-retraining.ipynb")
print("done")
