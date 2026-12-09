# Processing times (measured)

Each environment: 10 requests, each with a 10 s recording and a drawing (PNG, PDF and JPEG in rotation), after one uncounted warm-up. The 30 s engineering target applies to the total request.


## Local server (Windows)

| Stage | Mean (s) | Min (s) | Max (s) |
|---|---|---|---|
| Audio conversion (to MP3) | 0.18 | 0.175 | 0.186 |
| Voice preprocessing + feature extraction | 2.351 | 1.952 | 2.687 |
| Voice inference | 0.0 | 0.0 | 0.0 |
| Image conversion (to PNG) | 0.044 | 0.021 | 0.088 |
| Drawing inference | 0.083 | 0.076 | 0.098 |
| Multimodal fusion | 0.0 | 0.0 | 0.0 |
| Server total | 2.661 | 2.241 | 2.983 |
| Total request (client view) | 2.668 | 2.245 | 2.995 |

10 individual total times (s): 2.91, 3.00, 2.75, 2.80, 2.58, 2.25, 2.30, 2.50, 2.99, 2.62. **30 s target met in 10 of 10 trials (slowest 3.00 s).**

## Docker container

| Stage | Mean (s) | Min (s) | Max (s) |
|---|---|---|---|
| Audio conversion (to MP3) | 0.227 | 0.218 | 0.235 |
| Voice preprocessing + feature extraction | 2.635 | 2.131 | 3.044 |
| Voice inference | 0.0 | 0.0 | 0.001 |
| Image conversion (to PNG) | 0.048 | 0.021 | 0.111 |
| Drawing inference | 0.082 | 0.078 | 0.087 |
| Multimodal fusion | 0.0 | 0.0 | 0.0 |
| Server total | 2.993 | 2.46 | 3.382 |
| Total request (client view) | 3.006 | 2.465 | 3.426 |

10 individual total times (s): 3.31, 3.43, 3.12, 3.17, 2.89, 2.46, 2.50, 2.79, 3.39, 2.99. **30 s target met in 10 of 10 trials (slowest 3.43 s).**

## Vercel preview

| Stage | Mean (s) | Min (s) | Max (s) |
|---|---|---|---|
| Audio conversion (to MP3) | 0.32 | 0.307 | 0.346 |
| Voice preprocessing + feature extraction | 5.669 | 4.774 | 6.305 |
| Voice inference | 0.001 | 0.001 | 0.001 |
| Image conversion (to PNG) | 0.079 | 0.038 | 0.165 |
| Drawing inference | 0.166 | 0.15 | 0.192 |
| Multimodal fusion | 0.0 | 0.0 | 0.0 |
| Server total | 6.236 | 5.319 | 6.991 |
| Total request (client view) | 6.595 | 5.574 | 7.718 |

10 individual total times (s): 6.77, 7.72, 6.75, 6.75, 6.42, 5.57, 5.62, 6.85, 7.03, 6.46. **30 s target met in 10 of 10 trials (slowest 7.72 s).**

## Cold start (seconds until the models are loaded and `/api/health` reports ok)

| Environment | Trials (s) | Mean | Min | Max |
|---|---|---|---|---|
| Local server (Windows) | 5.39, 5.0, 5.02 | 5.137 | 5.0 | 5.39 |
| Docker container | 5.15, 3.61, 3.71 | 4.157 | 3.61 | 5.15 |
| Vercel preview | 14.02, 12.73, 12.56 | 13.103 | 12.56 | 14.02 |

Vercel cold-start figures were taken with `vercel curl` and include a second or two of CLI start-up on every poll. All cold starts were far below 30 s.
