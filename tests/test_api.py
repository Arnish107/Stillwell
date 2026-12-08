import concurrent.futures as cf
import io
import os
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend import config, main
from tests import synth
from tests.conftest import make_pdf, wave_image

pytestmark = pytest.mark.skipif(not (config.MODEL_DIR / "voice_logreg.joblib").exists(), reason="fusion artifacts not trained yet")


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as c:
        for _ in range(300):
            if c.get("/api/health").json()["status"] != "loading":
                break
            time.sleep(0.1)
        assert c.get("/api/health").json()["status"] == "ok"
        yield c


def png_bytes(img, fmt="PNG"):
    b = io.BytesIO(); img.save(b, fmt); return b.getvalue()


def tmp_entries():
    return list(config.TMP_ROOT.iterdir()) if config.TMP_ROOT.exists() else []


def post(client, recording=None, drawing=None, **data):
    files = {}
    if recording is not None:
        files["recording"] = ("rec.webm", recording, "audio/webm")
    if drawing is not None:
        files["drawing"] = ("d.png", drawing, "image/png")
    return client.post("/api/analyze", files=files, data=data)


@pytest.fixture(scope="module")
def webm(vowel_files):
    return vowel_files["webm"].read_bytes()


def test_health_and_model_info_report_the_new_models(client):
    h = client.get("/api/health").json()
    assert h["voice"]["available"] and h["wave"]["available"] and h["audio_tools"]
    assert set(h) == {"status", "voice", "wave", "audio_tools"}
    info = client.get("/api/model-info").json()
    w = main.fusion.best_w
    assert info["fusion"]["voice_weight"] == w and info["fusion"]["wave_weight"] == pytest.approx(1 - w)
    assert info["fusion"]["how_chosen"].startswith("notebook 8 grid search") and len(info["fusion"]["validation_accuracy_by_weight"]) == 21
    assert info["voice"]["features"] and len(info["voice"]["features"]) == 13
    assert "LogisticRegression" in info["voice"]["model"] and info["wave"]["split"]["test"]["images"] > 0
    assert "SIMULATED" in info["fusion_evaluation"]["evaluation_type"]


def test_both_inputs_give_three_outputs_and_the_saved_validation_selected_fusion(client, webm):
    r = post(client, webm, png_bytes(wave_image(wobble=1.5, seed=2)))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["voice"] and j["wave"] and j["fused"]
    assert len(j["voice"]["features"]) == 13 and j["voice"]["audio"]["duration_s"] == pytest.approx(10.0, abs=0.3)
    w = main.fusion.best_w
    pv, pw, f = j["voice"]["scores"], j["wave"]["scores"], j["fused"]["scores"]
    for k in pv:
        assert f[k] == pytest.approx(w * pv[k] + (1 - w) * pw[k], abs=2e-4)   # 4-decimal rounding only
    assert j["fused"]["voice_weight"] == w and j["fused"]["wave_weight"] == pytest.approx(1 - w)
    for k in pv:   # the reported contributions add up to the fused score
        c = j["fused"]["contributions"][k]
        assert c["voice"] + c["drawing"] == pytest.approx(f[k], abs=2e-4)
    if w == 0:   # a zero weight must be reported, and the combined output must equal the drawing result
        assert j["fused"]["modality_excluded"] == "voice" and j["fused"]["scores"] == j["wave"]["scores"]
    assert j["timings_s"]["voice"] > 0
    assert tmp_entries() == []


def test_api_result_equals_predict_person_on_the_same_files(client, webm, tmp_path):
    img = wave_image(wobble=2.0, seed=9)
    j = post(client, webm, png_bytes(img), crop="false").json()
    from backend.audio_processing import prepare_recording
    p = prepare_recording(tmp_path / "x", "webm", tmp_path) if False else None  # (decode path covered elsewhere)
    raw = tmp_path / "u.webm"; raw.write_bytes(webm)
    prepared = prepare_recording(raw, "webm", tmp_path)
    png = tmp_path / "d.png"; img.save(png)
    _, pv, pw, fused, odd = main.fusion.predict_person(png, prepared.mp3_path)
    assert j["voice"]["scores"]["parkinson_associated"] == pytest.approx(float(pv[1]), abs=1e-4)
    assert j["wave"]["scores"]["parkinson_associated"] == pytest.approx(float(pw[1]), abs=1e-4)
    assert j["fused"]["scores"]["parkinson_associated"] == pytest.approx(float(fused[1]), abs=1e-4)
    assert [o["feature"] for o in j["voice"]["odd_features"]] == odd


def test_odd_features_are_reported_with_their_z_scores(client, webm):
    j = post(client, webm, None).json()
    assert j["fused"] is None and j["wave"] is None
    scaler = main.fusion.scaler
    for o in j["voice"]["odd_features"]:
        assert abs(o["z"]) > 3 and o["feature"] in main.fusion.feature_cols


def test_one_input_alone_never_produces_a_fused_result(client, webm):
    v = post(client, webm, None).json()
    assert v["voice"] and v["wave"] is None and v["fused"] is None
    w = post(client, None, png_bytes(wave_image(seed=3))).json()
    assert w["wave"] and w["voice"] is None and w["fused"] is None


def test_a_bad_input_never_fabricates_a_combined_result(client, webm):
    blank = png_bytes(Image.new("RGB", (800, 600), "white"))
    j = post(client, webm, blank).json()
    assert j["voice"] and j["wave"] is None and j["fused"] is None
    assert j["errors"]["wave"]["code"] == "no_drawing_found" and j["errors"]["voice"] is None
    silent = io.BytesIO()
    import wave as wv
    with wv.open(silent, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(b"\x00\x00" * 44100 * 10)
    j = client.post("/api/analyze", files={"recording": ("s.wav", silent.getvalue(), "audio/wav"), "drawing": ("d.png", png_bytes(wave_image(seed=4)), "image/png")}).json()
    assert j["wave"] and j["voice"] is None and j["fused"] is None and j["errors"]["voice"]["code"] == "recording_silent"
    both_bad = client.post("/api/analyze", files={"recording": ("s.wav", silent.getvalue(), "audio/wav"), "drawing": ("d.png", blank, "image/png")})
    assert both_bad.status_code == 422 and "error" in both_bad.json()
    assert tmp_entries() == []


def test_pdf_and_jpeg_drawings_are_accepted_and_preview_matches(client, webm):
    pdf = make_pdf(wave_image(seed=5, colour=(25, 70, 200)))
    r = client.post("/api/analyze", files={"recording": ("r.webm", webm, "audio/webm"), "drawing": ("s.pdf", pdf, "application/pdf")})
    assert r.status_code == 200 and r.json()["fused"]
    jp = png_bytes(wave_image(seed=6), "JPEG")
    r = client.post("/api/analyze", files={"drawing": ("p.jpg", jp, "image/jpeg")})
    assert r.status_code == 200 and r.json()["wave"]
    pv = client.post("/api/preview/drawing", files={"file": ("s.pdf", pdf, "application/pdf")}).json()
    assert pv["image_data_url"].startswith("data:image/png;base64,") and pv["page_count"] == 1


def test_crop_flag_is_honoured(client):
    page = Image.new("RGB", (1654, 2339), (250, 250, 248))
    page.paste(wave_image(500, 400, seed=4, colour=(25, 70, 200)), (600, 900))
    on = client.post("/api/analyze", files={"drawing": ("p.png", png_bytes(page), "image/png")}, data={"crop": "true"}).json()
    off = client.post("/api/analyze", files={"drawing": ("p.png", png_bytes(page), "image/png")}, data={"crop": "false"}).json()
    assert on["wave"]["image"]["cropped_to_drawing"] is True and off["wave"]["image"]["cropped_to_drawing"] is False


@pytest.mark.parametrize("kw,status,code", [
    (dict(recording=b"hello, not audio"), 415, "unsupported_audio"),
    (dict(drawing=b"plain text pretending to be a PDF"), 415, "unsupported_file"),
    (dict(), 400, "nothing_to_analyse"),
])
def test_invalid_inputs_get_structured_errors(client, kw, status, code):
    r = post(client, kw.get("recording"), kw.get("drawing"))
    assert r.status_code == status and r.json()["error"]["code"] == code and "Traceback" not in r.text
    assert tmp_entries() == []


def test_oversize_upload_rejected(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_DOC_BYTES", 1000)
    r = post(client, None, b"\x89PNG\r\n\x1a\n" + b"0" * 5000)
    assert r.status_code == 413 and r.json()["error"]["code"] == "file_too_large"


def test_simultaneous_assessments_do_not_interfere(client, tmp_path):
    blobs = []
    for i, f0 in enumerate((105, 140, 175, 210)):
        x, sr = synth.vowel(10.0, f0=f0, seed=20 + i)
        synth.write_wav(tmp_path / f"{i}.wav", x, sr)
        blobs.append((f0, synth.encode(tmp_path / f"{i}.wav", tmp_path / f"{i}.webm", "webm").read_bytes(), png_bytes(wave_image(seed=30 + i))))

    def go(item):
        f0, rec, img = item
        r = post(client, rec, img)
        return f0, r.status_code, r.json()

    with cf.ThreadPoolExecutor(4) as ex:
        results = list(ex.map(go, blobs * 2))
    seen = {}
    for f0, status, j in results:
        assert status == 200 and j["fused"]
        seen.setdefault(f0, set()).add(round(j["voice"]["scores"]["parkinson_associated"], 4))
    assert all(len(v) == 1 for v in seen.values()), "the same recording must always give the same result, whatever else is running"
    assert len({tuple(v) for v in seen.values()}) > 1, "different recordings must give different results"
    assert tmp_entries() == []


def test_security_headers_and_no_store(client):
    r = client.get("/api/health")
    assert "microphone=(self)" in r.headers["permissions-policy"] and "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["cache-control"] == "no-store"
    assert client.get("/api/nope").status_code == 404 and client.get("/api/analyze/voice").status_code == 404


def test_missing_artifacts_give_503_not_fake_predictions(tmp_path, webm, monkeypatch):
    from backend.fusion_core import FusionModels
    monkeypatch.setattr(main, "fusion", FusionModels(tmp_path))
    with TestClient(main.app) as c:
        monkeypatch.setitem(main.state, "loading", False)
        r = post(c, webm, None)
        assert r.status_code == 503 and r.json()["error"]["code"] == "model_unavailable"


def test_old_artifacts_cannot_be_loaded_by_accident(tmp_path):
    from backend.fusion_core import FusionModels
    (tmp_path / "voice_model.keras").write_bytes(b"old")
    (tmp_path / "voice_scaler.joblib").write_bytes(b"old")
    m = FusionModels(tmp_path)
    assert "voice_logreg.joblib" in m.missing_files()
    with pytest.raises(FileNotFoundError):
        m.load()


def test_rate_limiter_blocks_bursts():
    from fastapi import FastAPI
    from backend.security import RateLimit
    app = FastAPI()
    app.add_middleware(RateLimit, limit=3)

    @app.post("/api/analyze")
    def x():
        return {}

    c = TestClient(app)
    assert [c.post("/api/analyze").status_code for _ in range(5)] == [200, 200, 200, 429, 429]
