# Credits and licences

## Data
- **Oxford Parkinson's Disease Detection Dataset** (Little MA, McSharry PE, Roberts SJ, Costello DAE, Moroz IM, 2007), via the UCI Machine Learning Repository. Licence: CC BY 4.0. Used for the voice model (file in `data/parkinsons.data`). The original script used the Kaggle copy `imkrkannan/parkinsons`.
- **Parkinson YOLO dataset** by `cornelioac` on Kaggle (wave and spiral drawings). Downloaded once for training (wave drawings only; 1,734 images used). Its licence was not checked: confirm it on Kaggle before redistributing `models/wave_model.keras`, which is derived from it.

## The notebook
The voice model, drawing model, feature extraction and fusion are ported from `parkinson-s-fusion (7).ipynb`, supplied by the project owner. It is kept unmodified in `reference/`.

## Software (all permissive or open licences)
Praat (Paul Boersma, David Weenink; GPL) accessed through **praat-parselmouth** (Yannick Jadoul; GPL-3.0 package, which matters if you redistribute a combined work). TensorFlow and Keras (Apache-2.0). scikit-learn, NumPy, pandas, SciPy (BSD). FastAPI, Starlette, Uvicorn (MIT/BSD). Pillow (HPND). **PyMuPDF (AGPL-3.0 / commercial)**: the AGPL requires source availability for network services you modify and offer to users; the project source is open here, but check this before any non-research use. FFmpeg (LGPL/GPL, used as an external program). React, React Router, Vite, Tailwind CSS (MIT). **Motion** (MIT) for the few animations. lucide-react (ISC). Fonts: Newsreader and Source Sans 3 (SIL OFL 1.1) via Fontsource.

## UI libraries consulted
componentry.dev, gsap.com, skiper-ui.com and reactbits.dev were **not** used: their licences and documentation were not reviewed, and no code from them is in this project. Only Motion's public API was used. All components and SVG graphics are original to this project.

## Imagery
No photographs. All illustrations are original line drawings (`frontend/src/components/Graphics.tsx`). They illustrate tasks and are not patient data.

## Medical resource links
Links point to Parkinson's Foundation, The Michael J. Fox Foundation, APDA, NINDS, NIA, WHO, Parkinson's UK, and ClinicalTrials.gov. Stillwell is not affiliated with or endorsed by any of them. Pages and helpline numbers were checked on 2026-12-01.

## Authors
Written with Claude (Anthropic) for a student science project. No team members, affiliations or endorsements are claimed.
