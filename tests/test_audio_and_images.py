"""Recording -> MP3 (no trimming) and drawing -> RGB PNG handling."""
import io
import os

import numpy as np
import pytest
from PIL import Image

from backend.audio_processing import decode_to_wav, prepare_recording, read_wav
from backend.errors import ScreeningError
from backend.image_processing import check_has_drawing, crop_to_drawing, load_drawing, save_png
from tests import synth
from tests.conftest import make_pdf, wave_image


def tone_energy(wav_path, t0, t1):
    x, sr = read_wav(wav_path)
    seg = x[int(t0 * sr):int(t1 * sr)].astype(float)
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    f = np.fft.rfftfreq(len(seg), 1 / sr)
    return float(spec[(f > 950) & (f < 1050)].sum() / (spec.sum() + 1e-9))


@pytest.mark.parametrize("fmt", ["webm", "ogg", "mp4", "wav", "mp3"])
def test_every_browser_format_becomes_a_complete_mp3(vowel_files, tmp_path, fmt):
    p = prepare_recording(vowel_files[fmt], fmt, tmp_path)
    assert 9.9 < p.duration_s < 10.3
    assert p.mp3_path.suffix == ".mp3" and p.mp3_path.exists()
    assert p.converted is (fmt != "mp3")
    out = tmp_path / "chk.wav"
    decode_to_wav(p.mp3_path, out, "mp3")
    x, sr = read_wav(out)
    assert abs(len(x) / sr - p.duration_s) < 0.25, "the MP3 must contain the whole recording"


def test_nothing_is_trimmed_start_middle_and_end_all_survive(tmp_path):
    x, sr = synth.vowel(10.0, seed=4, marker_second=0.5)
    for a, b in ((9.4, 9.6),):
        i, j = int(a * sr), int(b * sr)
        x[i:j] = 0.9 * np.sin(2 * np.pi * 1000 * np.arange(j - i) / sr)
    wav = tmp_path / "m.wav"
    synth.write_wav(wav, x, sr)
    p = prepare_recording(synth.encode(wav, tmp_path / "m.webm", "webm"), "webm", tmp_path)
    out = tmp_path / "o.wav"
    decode_to_wav(p.mp3_path, out, "mp3")
    assert tone_energy(out, 0.4, 0.8) > 0.3, "the start (0.5 s) must be present"
    assert tone_energy(out, 9.35, 9.65) > 0.3, "the end (9.4 s) must be present: the old nine-second trim is gone"


def test_an_uploaded_mp3_is_passed_through_untouched(vowel_files, tmp_path):
    p = prepare_recording(vowel_files["mp3"], "mp3", tmp_path)
    assert p.mp3_path.read_bytes() == vowel_files["mp3"].read_bytes()


def test_unusable_recordings_are_rejected_never_repaired(tmp_path):
    x, sr = synth.vowel(6.0, seed=5)
    synth.write_wav(tmp_path / "s.wav", x, sr)
    with pytest.raises(ScreeningError) as e:
        prepare_recording(tmp_path / "s.wav", "wav", tmp_path)
    assert e.value.code == "recording_too_short"
    synth.write_wav(tmp_path / "q.wav", np.zeros(10 * 44100, dtype=np.float32) + 1e-5, 44100)
    with pytest.raises(ScreeningError) as e:
        prepare_recording(tmp_path / "q.wav", "wav", tmp_path)
    assert e.value.code == "recording_silent"
    x, sr = synth.vowel(10.0, seed=6)
    synth.write_wav(tmp_path / "c.wav", np.clip(x * 8, -1, 1), sr)
    with pytest.raises(ScreeningError) as e:
        prepare_recording(tmp_path / "c.wav", "wav", tmp_path)
    assert e.value.code == "recording_clipped"
    (tmp_path / "bad.webm").write_bytes(b"\x1a\x45\xdf\xa3" + os.urandom(500))
    with pytest.raises(ScreeningError) as e:
        prepare_recording(tmp_path / "bad.webm", "webm", tmp_path)
    assert e.value.code == "undecodable_audio"


def test_video_and_audio_file_uses_only_the_audio_stream(tmp_path):
    import subprocess
    av = tmp_path / "av.webm"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=duration=10:size=160x120:rate=10",
                    "-f", "lavfi", "-i", "sine=frequency=150:duration=10", "-c:v", "libvpx", "-c:a", "libopus", str(av)], check=True)
    p = prepare_recording(av, "webm", tmp_path)
    assert 9.9 < p.duration_s < 10.3


# ------------------------------------------------------------- drawings
def test_pdf_renders_to_rgb_and_honours_rotation():
    img = wave_image(900, 600)
    out, count = load_drawing(make_pdf(img, extra_blank_pages=1), "pdf", page=0)
    assert count == 2 and out.mode == "RGB" and out.width > out.height
    rot, _ = load_drawing(make_pdf(img, rotate=90), "pdf")
    assert rot.height > rot.width
    user, _ = load_drawing(make_pdf(img), "pdf", rotate=90)
    assert user.height > user.width


def test_png_and_jpeg_uploads_decode_and_transparency_goes_white():
    rgba = Image.new("RGBA", (400, 300), (0, 0, 0, 0))
    buf = io.BytesIO(); rgba.save(buf, "PNG")
    out, _ = load_drawing(buf.getvalue(), "png")
    assert np.asarray(out).min() == 255
    jb = io.BytesIO(); wave_image(seed=2).save(jb, "JPEG", quality=92)
    out, _ = load_drawing(jb.getvalue(), "jpeg")
    assert out.mode == "RGB"


def test_blue_ink_on_white_survives_every_step_unchanged(tmp_path):
    img = wave_image(900, 600, colour=(25, 70, 200), bg=(255, 255, 255), seed=3)
    b = io.BytesIO(); img.save(b, "PNG")
    out, _ = load_drawing(b.getvalue(), "png")
    np.testing.assert_array_equal(np.asarray(out), np.asarray(img))          # not greyscaled, not filtered
    save_png(out, tmp_path / "o.png")
    back = np.asarray(Image.open(tmp_path / "o.png").convert("RGB"))
    np.testing.assert_array_equal(back, np.asarray(img))
    assert back[..., 2].max() == 255 and (back[..., 2].astype(int) - back[..., 0].astype(int)).max() > 150   # still blue
    assert tuple(back[0, 0]) == (255, 255, 255)                                # background still white


def test_blank_page_rejected_real_drawing_accepted():
    with pytest.raises(ScreeningError) as e:
        check_has_drawing(Image.new("RGB", (800, 600), "white"))
    assert e.value.code == "no_drawing_found"
    assert check_has_drawing(wave_image())["ink_fraction"] > 0.001


def test_margin_crop_fills_the_frame_and_keeps_pixels():
    page = Image.new("RGB", (1654, 2339), (250, 250, 248))
    page.paste(wave_image(500, 400, wobble=1.5, seed=4, colour=(25, 70, 200)), (600, 900))
    out, info = crop_to_drawing(page)
    assert info["cropped"] and out.width == out.height and 400 <= out.width <= 700
    assert np.asarray(out.convert("L")).min() == np.asarray(page.convert("L")).min()
    full, info2 = crop_to_drawing(wave_image(900, 900))
    assert not info2["cropped"] or full.width >= 800
