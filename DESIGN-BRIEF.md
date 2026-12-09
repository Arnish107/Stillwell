# Design brief (version 4: the visual redesign)

The previous green and serif design is preserved on the `main` branch.

## Concept
A research instrument written up as an editorial publication. Large grotesque headlines, thin rules, asymmetric twelve-column compositions, square controls, and one recurring object: the grid-paper "plate" that every diagram sits in. The design language follows webworkscollective.com (the owner's studio site); amphi-forum.org and zamp.ai informed composition and scroll storytelling. No code or artwork was copied from any of them.

## Audience
Older adults and people with tremor, low vision, reduced dexterity or cognitive difficulty; also parents, teachers and science-fair judges.

## Colour (CSS variables in `frontend/src/styles.css`)
Green and beige, requested by the owner after the first blue version.

| Token | Hex | Use | Contrast on `--paper` |
|---|---|---|---|
| `--paper` | `#F5F0E4` | beige page | n/a |
| `--warm` | `#FBF8F0` | one lighter band | n/a |
| `--accent-soft` | `#DBE5D0` | invitation band, selection | n/a |
| `--ink` | `#18271D` | text | 13.7:1 |
| `--ink-soft` | `#48564A` | secondary text | 6.8:1 |
| `--accent` | `#2F6043` | actions, links, selected words | 6.4:1 |
| `--control-border` | `#606A55` | control outlines | 5.0:1 |
| `--rule` | `#D4CAB2` | decorative hairlines | n/a |
| warning | `#FBF1DC` / `#4E3300` | real warnings only | n/a |

The drawing examples stay blue (`#1F4FD1`) because participants must draw in blue.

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
One result: the final output of the existing pipeline, labelled "Experimental assessment result", with one sentence saying the current configuration relies on drawing classification, what it means, how sure it is, what to do next, resources and restart. Voice alone gives "No assessment result" because the saved voice weight is 0. Scores, weights and methods are on the Research page. The server still returns both independent outputs.

## Reference drawing
One continuous blue (`#1f4fd1`) line on white sweeping back and forth in rounded passes, matching the training task. It is an original illustration, not a patient's drawing.
