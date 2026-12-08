# Design brief (version 4: the visual redesign)

The previous green and serif design is preserved on the `main` branch.

## Concept
A research instrument written up as an editorial publication. Large grotesque headlines, thin rules, asymmetric twelve-column compositions, square controls, and one recurring object: the grid-paper "plate" that every diagram sits in. The design language follows webworkscollective.com (the owner's studio site); amphi-forum.org and zamp.ai informed composition and scroll storytelling. No code or artwork was copied from any of them.

## Audience
Older adults and people with tremor, low vision, reduced dexterity or cognitive difficulty; also parents, teachers and science-fair judges.

## Colour (CSS variables in `frontend/src/styles.css`)
| Token | Hex | Use | Contrast on `--paper` |
|---|---|---|---|
| `--paper` | `#F7F9FC` | page | n/a |
| `--warm` | `#FAF8F4` | one warm band | n/a |
| `--blue-soft` | `#DBE7FB` | invitation band, selection | n/a |
| `--ink` | `#0D1A33` | text | 16.4:1 |
| `--ink-soft` | `#43506B` | secondary text | 7.7:1 |
| `--accent` | `#1D4FB2` | actions, links, selected words | 7.0:1 |
| `--control-border` | `#56647F` | control outlines | 5.7:1 |
| `--rule` | `#C5D3E8` | decorative hairlines | n/a |
| warning | `#FBF1DC` / `#4E3300` | real warnings only | n/a |

No gradients, glow, glass or shadows.

## Typography
Apfel Grotezk by Collletttivo (SIL OFL, self-hosted from `frontend/src/assets/fonts/`): 400 body, 500 headlines, 700 emphasis. Geist Mono for technical labels, numbers and metadata. Headline tracking -0.03em. No third-party font requests.

## Homepage
Hero, understanding Parkinson's, the two signals, the seven-stage assessment explanation, models and methods, support, invitation, animated closing and footer. Each section has its own composition.

## Motion
| Moment | What moves | Why |
|---|---|---|
| Hero canvas | grid, waveform, drawn wave, 13 measurements, pixels, two models, output | shows the pipeline; replayable; says the voice branch is not used |
| Assessment explanation | the same 49 marks are rearranged at each of seven stages | one object can be followed from microphone to result |
| Companion "Ripple" | hops between perches on the homepage | optional; on/off button; wide screens only; never during the assessment |
| Closing | the two traces settle into the mark | end of the page |
| Assessment | countdown number and the live microphone trace from real samples | information, not decoration |

Scrolling is native: nothing is pinned or hijacked. Everything is rendered complete first, so with reduced motion, or if the animation library fails, the page is static and readable.

## Results
One result: the final output of the existing pipeline, labelled with what influenced it (currently "Based on your drawing"), what it means, how sure it is, what to do next, resources and restart. Voice alone gives "No assessment result" because the saved voice weight is 0. Scores, weights and methods are on the Research page. The server still returns both independent outputs.

## Reference drawing
One continuous blue (`#1f4fd1`) line on white sweeping back and forth in rounded passes, matching the training task. It is an original illustration, not a patient's drawing.
