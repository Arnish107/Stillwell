"""Load the notebook's OWN function definitions (from the .ipynb) so the production port can be compared against them.

Nothing is retyped: the source of each function is taken from the notebook JSON and exec'd. Only function definitions and a
few constants are executed (never the notebook's training cells, widgets or downloads).
"""
from __future__ import annotations

import ast
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "reference" / "parkinson-s-fusion (7).ipynb"   # the supplied notebook, unmodified

# (cell index, function names to take). Later cells override earlier ones, exactly as when the notebook is run top to bottom.
WANTED = [(1, {"prep"}), (4, {"load"}), (10, {"read_voiced_segment", "praat_features", "extract_voice_features"}),
          (11, {"best_window", "load_recording", "read_voiced_segment"}), (13, {"predict_person"})]
CONSTS = {"CLIP_SECONDS", "IMG", "feature_cols", "FEATURE_COLS"}


def notebook_namespace(scaler=None, voice_model=None, wave_model=None, best_w=None) -> dict:
    import parselmouth
    import tensorflow as tf
    from parselmouth.praat import call

    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    ns: dict = {"np": np, "pd": pd, "Path": Path, "subprocess": subprocess, "parselmouth": parselmouth, "call": call, "tf": tf,
                "FFMPEG": shutil.which("ffmpeg"), "IMG": (224, 224), "scaler": scaler, "wave_model": wave_model, "best_w": best_w,
                "voice_predict": (voice_model.predict_proba if voice_model is not None else None)}
    ns["FEATURE_COLS"] = ["MDVP:Jitter(%)", "MDVP:Jitter(Abs)", "MDVP:RAP", "MDVP:PPQ", "Jitter:DDP", "MDVP:Shimmer", "MDVP:Shimmer(dB)",
                          "Shimmer:APQ3", "Shimmer:APQ5", "MDVP:APQ", "Shimmer:DDA", "NHR", "HNR"]
    ns["feature_cols"] = ns["FEATURE_COLS"]
    ns["CLIP_SECONDS"] = 0.2
    for idx, names in WANTED:
        tree = ast.parse("".join(nb["cells"][idx]["source"]))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in names:
                exec(compile(ast.Module([node], []), f"notebook_cell_{idx}", "exec"), ns)
            elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in CONSTS for t in node.targets):
                exec(compile(ast.Module([node], []), f"notebook_cell_{idx}", "exec"), ns)
    for needed in ("prep", "load", "praat_features", "best_window", "load_recording", "extract_voice_features", "predict_person"):
        assert needed in ns, f"{needed} not found in the notebook"
    return ns

