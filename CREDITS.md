# Credits and licences

## Data
- **Oxford Parkinson's Disease Detection Dataset** (Little MA, McSharry PE, Roberts SJ, Costello DAE, Moroz IM, 2007), via the UCI Machine Learning Repository. Licence: CC BY 4.0. Used for the voice model (file in `data/parkinsons.data`). The original script used the Kaggle copy `imkrkannan/parkinsons`.
- **Parkinson YOLO dataset** by `cornelioac` on Kaggle (wave and spiral drawings). Downloaded once for training (wave drawings only; 1,734 images used). Licence: **CC BY 4.0** (checked on the dataset's Kaggle page on 2026-12-09), so `models/wave_model.keras`, which is derived from it, may be redistributed with this attribution. The dataset images themselves are not included in this repository.

## The notebook
The voice model, drawing model, feature extraction and fusion are ported from `parkinson-s-fusion (7).ipynb`, supplied by the project owner. It is kept unmodified in `reference/`.

## Software (all permissive or open licences)
Praat (Paul Boersma, David Weenink; GPL) accessed through **praat-parselmouth** (Yannick Jadoul; GPL-3.0 package, which matters if you redistribute a combined work). TensorFlow and Keras (Apache-2.0). scikit-learn, NumPy, pandas, SciPy (BSD). FastAPI, Starlette, Uvicorn (MIT/BSD). Pillow (HPND). **PyMuPDF (AGPL-3.0 / commercial)**: the AGPL requires source availability for network services you modify and offer to users; the project source is open here, but check this before any non-research use. FFmpeg (LGPL/GPL, used as an external program). React, React Router, Vite, Tailwind CSS (MIT). **GSAP** with ScrollTrigger (GreenSock's standard "no charge" licence, not an open-source licence: read it before any commercial use) and **Motion** (MIT) for animation. lucide-react (ISC). Fonts (both SIL OFL 1.1, self-hosted): **Apfel Grotezk** by Collletttivo, from https://github.com/collletttivo/apfel-grotezk (licence in `frontend/src/assets/fonts/`), and **Geist Mono** via Fontsource.

## Design references
webworkscollective.com (the owner's own site), amphi-forum.org and zamp.ai were viewed as references for typography, composition and motion. No code, text or artwork was copied from them. No component libraries were used; all components and SVG graphics are original to this project.

## Imagery
No photographs. All illustrations are original SVG (`frontend/src/components/Graphics.tsx` and `frontend/src/home/`). They illustrate tasks and are not patient data.

## Medical resource links
Links point to Parkinson's Foundation, The Michael J. Fox Foundation, APDA, NINDS, NIA, WHO, Parkinson's UK, and ClinicalTrials.gov. Stillwell is not affiliated with or endorsed by any of them. Pages and helpline numbers were checked on 2026-12-01.

## Authors
Written with Claude (Anthropic) under the project owner's direction. No team members, affiliations or endorsements are claimed.

## Additional attributions and notices
- **Outside voice test data:** Prior et al., figshare, 2023, https://doi.org/10.6084/m9.figshare.23849127 (81 telephone recordings). The record lists no licence, so the recordings and per-participant rows are **not** redistributed here; only aggregate results of the one experiment are published.
- **Geist Mono** (Vercel / Basement Studio), SIL Open Font License 1.1: `frontend/src/assets/fonts/GeistMono-OFL.txt`. **Apfel Grotezk** (Collletttivo), SIL OFL 1.1: `frontend/src/assets/fonts/ApfelGrotezk-OFL.txt`.
- **Demo video:** footage is a screen recording of this application; narration is synthetic speech from the `edge-tts` package (Microsoft Edge neural voice); the background music bed is generated from sine tones with FFmpeg.
- **Dependencies** keep their own licences (see the list above and each package's own licence file). Notably praat-parselmouth is GPL-3.0 and PyMuPDF is AGPL-3.0.

