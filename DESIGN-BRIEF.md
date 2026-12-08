# Design brief

## Concept
An independent healthcare publication crossed with a quiet research tool: warm paper, one deep green, serif headlines, thin rules, left-aligned text in a two-column editorial rhythm (a heading in the left rail, prose on the right). Calm and plain rather than clinical-blue or product-marketing. The assessment itself drops all site chrome and runs in a single centered column.

## Audience
Older adults and people with tremor, low vision, reduced dexterity or cognitive difficulty; also parents, teachers and science-fair judges. Everything is sized and worded for the first group.

## Colour (CSS variables in `frontend/src/styles.css`)
| Token | Hex | Use | Contrast on `--paper` |
|---|---|---|---|
| `--paper` | `#F8F7F3` | page | n/a |
| `--ink` | `#202D28` | body | 13.4:1 |
| `--ink-soft` | `#55615B` | secondary text (darker than the suggested `#5F6A64` for margin) | 5.9:1 |
| `--accent` | `#315C4B` | actions, links, drawn line | 6.9:1 |
| `--rule` | `#DADFD8` | decorative dividers only | n/a |
| `--control-border` | `#6F7D75` | form and button outlines | 3.9:1 |
| `--wash` | `#EEF0EA` | one quiet band for the limitations section and notes | n/a |
| warning | `#FBF1DC` / `#4E3300` | only for real warnings (service unavailable, unreliable input) | 9.6:1 |
No gradients, glow, glass, shadows or pastel sections. Recording state is shown by text ("Recording") as well as a dot.

## Typography
Newsreader (display, variable) with Source Sans 3 (text, variable), both self-hosted from npm (`@fontsource-variable`), so no third-party font request and no data leaves the page. Base size 18 px (`html{font-size:112.5%}`, everything in rem so browser zoom and OS text size work). Line height 1.65, measure about 38 rem, weights 400/500/600.

## Components
- Buttons: 48 px minimum (56 px for primary), 2 px border, 3 px radius, labelled with words. Quiet variant is outlined.
- Disclosure: button with `aria-expanded`, `+`/`-` marker; height tween only when motion is allowed.
- Filter chips (resources): real `<button aria-pressed>`.
- Notices: left rule plus a tinted block; the amber version is reserved for warnings.
- No cards-with-icons grids. Lists are ruled rows; diagrams are original line SVGs.

## Motion (five purposeful moments, all off under `prefers-reduced-motion`)
1. Hero line draws once. 2. Step-to-step fade and 10 px rise. 3. Large countdown number. 4. Live microphone oscilloscope (real samples). 5. Smooth expansion of research details.

## User experience
- Pages: Home, Assessment, Understanding Parkinson's, Symptoms, Diagnosis, Treatment, Resources (filterable), Research, Privacy.
- Assessment: Introduction and consent, Voice, Hand movement, Review, Analysis, Results. Browser Back moves one step. Each step has one primary action; either assessment can be skipped.
- Voice (v2): the instruction "Take a comfortable breath before the countdown ends. As soon as recording begins, immediately start saying 'ahhh' and continue at a comfortable, steady pitch until the recording stops." appears in the preparation and countdown screens. Otherwise unchanged: "Prepare microphone" (permission only after the click), mic-ready meter, "Begin recording", 3-2-1 countdown, recording begins in the same tick as the final number, 10 s counter + progress + waveform, automatic stop, playback, Record again / Continue.
- Drawing (v2): a prominent notice for plain white paper and a blue colored pencil or crayon; "What you will need"; the six drawing steps beside a blue-on-white reference; seven photography requirements; "Take a photo" (camera) or choose a photo / PNG / JPEG / PDF; the 4 MB limit explained; large photos shrunk in the browser with colours kept; preview of exactly what is analysed, optional margin trim, rotate / page select / replace; a three-item confirmation (white paper, blue pencil or crayon, whole drawing visible) before "Use this drawing".
- Results (v2): three outputs (voice, hand movement, combined 40/60), the unusual-measurement warning, and the statement that the combination was only tested on different people paired at random. Calm headline per assessment in the specified cautious wording, uncertainty stated, raw scores only inside "Research details" and labelled uncalibrated, never a combined score, next steps, download or print summary.

## Reference drawing
The first version was a smooth sine curve. After the dataset's real wave drawings were inspected (`reports/wave_dataset_samples.png`) it was redrawn: one continuous line sweeping back and forth in five rounded passes, which is what the training task looks like. In v2 it is drawn in blue (`#1f4fd1`) on white to match the required capture protocol; the shape was re-checked against the dataset and kept. It is an original, evenly drawn illustration, not a patient's drawing.
