"""The production port must give the notebook's answers on identical PNG and MP3 inputs (numerical tolerance only)."""
import numpy as np
import pytest
from PIL import Image

from backend import config, fusion_core as fc
from tests import synth
from tests.conftest import wave_image
from tests.nb_namespace import notebook_namespace

MODELS = config.ROOT / "models"
pytestmark = pytest.mark.skipif(not (MODELS / "voice_logreg.joblib").exists(), reason="fusion artifacts not trained yet")


@pytest.fixture(scope="module")
def models():
    m = fc.FusionModels(MODELS)
    m.load()
    return m


@pytest.fixture(scope="module")
def nb(models):
    return notebook_namespace(models.scaler, models.voice_model, models.wave_model, models.best_w)


def make_mp3(tmp_path, seed, f0=120.0, jitter=0.004, shimmer=0.03, noise=0.002, name="r"):
    x, sr = synth.vowel(10.0, f0=f0, jitter=jitter, shimmer=shimmer, noise=noise, seed=seed)
    wav = tmp_path / f"{name}.wav"
    synth.write_wav(wav, x, sr)
    return synth.encode(wav, tmp_path / f"{name}.mp3", "mp3")


@pytest.mark.parametrize("seed,f0,jit,shim,noise", [(1, 120, .004, .03, .002), (2, 180, .01, .08, .02), (3, 95, .002, .01, .0005), (4, 210, .02, .15, .05)])
def test_chosen_window_is_identical_to_the_notebooks_best_window(tmp_path, nb, seed, f0, jit, shim, noise):
    mp3 = make_mp3(tmp_path, seed, f0, jit, shim, noise)
    nb_seg, nb_start = nb["best_window"](nb["load_recording"](mp3))
    my_seg, my_start = fc.best_window(fc.load_recording(mp3))
    assert nb_start == my_start, "the optimised search must choose exactly the notebook's window"
    assert nb_seg.duration == my_seg.duration


def test_extracted_features_equal_the_notebooks(tmp_path, nb):
    mp3 = make_mp3(tmp_path, 7)
    a = nb["extract_voice_features"](mp3)
    b = fc.extract_voice_features(mp3)
    assert list(a.columns) == list(b.columns) and len(b.columns) == 13
    np.testing.assert_allclose(a.to_numpy(float), b.to_numpy(float), rtol=1e-12, atol=0)


def test_predict_person_matches_the_notebook(tmp_path, nb, models):
    mp3 = make_mp3(tmp_path, 11)
    png = tmp_path / "d.png"
    wave_image(wobble=2.0, seed=5).save(png)
    n_vf, n_pv, n_pw, n_fused, n_odd = nb["predict_person"](str(png), str(mp3))
    vf, pv, pw, fused, odd = models.predict_person(png, mp3)
    np.testing.assert_allclose(vf.to_numpy(float), n_vf.to_numpy(float), rtol=1e-12)
    np.testing.assert_allclose(pv, n_pv, atol=1e-9)
    np.testing.assert_allclose(pw, n_pw, atol=1e-5)          # Keras predict() vs direct call: float32 round-off only
    np.testing.assert_allclose(fused, n_fused, atol=1e-5)
    assert odd == n_odd


def test_deployed_voice_model_is_the_chosen_logistic_regression(models):
    lr = models.voice_model
    assert type(lr).__name__ == "LogisticRegression" and lr.C == 0.03 and lr.class_weight == "balanced"
    assert lr.n_features_in_ == 13 and models.scaler.n_features_in_ == 13 and models.feature_cols == fc.FEATURE_COLS
    assert models.meta["voice"]["deployed_C"] == 0.03 and "0.03" in models.meta["voice"]["model"]
    assert models.meta["voice"]["split"]["test"]["people"] == 7 and models.meta["wave"]["reused_from_earlier_training_run"] is True


def test_fusion_uses_the_saved_validation_selected_weight(tmp_path, models):
    mp3 = make_mp3(tmp_path, 12)
    png = tmp_path / "d.png"
    wave_image(seed=6).save(png)
    _, pv, pw, fused, _ = models.predict_person(png, mp3)
    w = models.best_w
    np.testing.assert_allclose(fused, w * pv + (1 - w) * pw, rtol=0, atol=1e-12)
    assert fc.CLIP_SECONDS == 0.2 and fc.ODD_Z == 3
    assert not hasattr(fc, "BEST_W"), "the old hard-coded 0.4 must not exist in the production module"


def test_image_is_resized_once_by_the_notebooks_load(tmp_path, nb):
    png = tmp_path / "x.png"
    wave_image(900, 600, seed=1).save(png)
    a, b = nb["load"](str(png)), fc.load(png)
    assert a.shape == b.shape == (224, 224, 3)
    np.testing.assert_array_equal(a, b)
    assert -1.0001 <= b.min() and b.max() <= 1.0001


def test_blue_drawing_colour_survives_to_the_model_input(tmp_path):
    from backend.image_processing import save_png
    im = Image.new("RGB", (700, 500), (255, 255, 255))
    from PIL import ImageDraw
    ImageDraw.Draw(im).line([(40, 250), (350, 100), (660, 250)], fill=(30, 70, 200), width=8)
    save_png(im, tmp_path / "b.png")
    back = Image.open(tmp_path / "b.png").convert("RGB")
    np.testing.assert_array_equal(np.asarray(back), np.asarray(im))     # lossless, not greyscaled, background still white
    arr = fc.load(tmp_path / "b.png")
    ink = arr[arr[..., 2] > arr[..., 0] + 0.3]
    assert ink.size > 0, "blue ink must still be blue (B above R) after the notebook's preprocessing"


def test_saved_weight_is_what_notebook_8s_search_selects_from_the_saved_validation_grid():
    """Notebook 8, cell 7: weights = linspace(0, 1, 21); best_w = weights[argmax(validation accuracies)] (first maximum wins)."""
    import json
    cfg = json.loads((MODELS / "fusion_config.json").read_text(encoding="utf-8"))
    grid = cfg["validation_accuracy_by_weight"]
    weights = np.linspace(0, 1, 21)
    acc = [grid[f"{x:.2f}"] for x in weights]
    assert len(acc) == 21
    assert round(float(weights[int(np.argmax(acc))]), 10) == cfg["voice_weight"]
    assert cfg["wave_weight"] == round(1 - cfg["voice_weight"], 10)
    assert cfg["tied_best_weights"][0] == cfg["voice_weight"], "ties go to the smaller voice weight"
    assert cfg["modality_excluded"] == ("voice" if cfg["voice_weight"] == 0 else "drawing" if cfg["voice_weight"] == 1 else None)
