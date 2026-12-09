# AI usage

| Where | Tool | What it did | How it was checked |
|---|---|---|---|
| Application, tests, documentation, redesign | Claude (Anthropic) through Claude Code, directed by the project owner | Wrote and edited code, ran tests, searched the web, produced reports | Every claim about behaviour was backed by running code: pytest, Playwright browser suites, API trials, prediction-parity comparisons, container and Vercel checks. Things not tested (a physical phone, real Safari) are listed in `TEST-REPORT.md` |
| Demo video footage | none | A real, unedited screen capture of the live app (Chrome, scripted by `video/record.mjs`) | Server answer and the app's own recording were saved and compared with the input |
| Demo narration | Microsoft Edge neural text-to-speech voice (`en-US-AndrewNeural`) via the free `edge-tts` package | Read the fixed narration text | The text is sent to Microsoft's speech service; no personal data is sent. The service is unofficial for third-party use, so check its terms before reuse |
| Background music | none | Generated with FFmpeg from simple sine tones; no third-party music | n/a |

The models themselves were trained with ordinary scikit-learn / TensorFlow code (`training/`); no generative AI is part of the running application.
