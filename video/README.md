# Demo video tooling

Makes `demo/stillwell-demo.mp4` (1920x1080, 30 fps, H.264 + AAC, about 32 s) from a **real run** of the live application.

1. `narrate.py` generates the narration with the free `edge-tts` voice (`pip install -r requirements.txt`).
2. `record.mjs` (Playwright, Chrome) opens the site, plays the supplied voice file through Chrome's fake microphone, uploads the supplied drawing, completes the assessment and captures frames with the browser's screencast. Nothing is mocked; it also saves what the app recorded and the server's answer.
3. `overlays.mjs` renders subtitle, step-label and closing-card images with the site's fonts.
4. `build.py` edits it with FFmpeg: trims, speeds up the waiting parts (labelled "sped up" on screen), dissolves, subtitles, closing card, narration and a quiet generated music bed. It also writes the narration-only MP3 and the SRT.

```powershell
cd video; npm install; pip install -r requirements.txt
python narrate.py en-US-AndrewNeural +16%
node record.mjs <voice.mp3> <drawing.jpg> <out_dir> https://stillwell-ten.vercel.app
python build.py <out_dir> ../demo/stillwell-demo.mp4
```
The input recording and drawing are the owner's own files and are **not** stored in this repository. The voice file is not audible in the video; the narration is separate from it. The input drawing appears small in a preview on screen.
