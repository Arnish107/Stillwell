# Research Problem

Parkinson disease (PD) is a progressive neurological condition with no cure; global estimates for 2019 showed more than 8.5 million people living with it, and its prevalence had doubled over the preceding 25 years (World Health Organization [WHO], 2023). Diagnosis is clinical and centers on motor signs, namely slowness of movement accompanied by rest tremor or rigidity (Postuma et al., 2015), yet specialist neurological services are unavailable in some low- and middle-income settings (WHO, 2023). An accessible preliminary screening tool is therefore worth investigating, not to diagnose PD but to help people decide to seek professional evaluation. Voice and fine motor control were selected as complementary indicators that can be sampled with everyday equipment: vocal impairment has been measured in early, untreated PD (Rusz et al., 2011), dysphonia measures have separated people with PD from comparison participants (Little et al., 2009), drawing behavior such as pen speed and pressure during spiral sketching differs in PD (Zham et al., 2017), and research has examined several such signals together (Vásquez-Correa et al., 2019). The engineering problem was to design, deploy, and test a web application that accepts a sustained-vowel recording and a photograph or scan of a hand-drawn wave and returns separate voice, drawing, and combined research classifications from previously trained models. The success criteria written into the development specifications required the solution to (a) generate every output from saved trained models, without retraining or simulated values during screening; (b) return results within 30 seconds of submission; (c) match the research notebook's outputs for identical MP3 and PNG files within numerical rounding; (d) delete submitted files after each request; and (e) target Web Content Accessibility Guidelines (WCAG) 2.2 Level AA (World Wide Web Consortium [W3C], 2024), with interactive targets of at least 44 × 44 pixels and mobile Lighthouse scores of at least 90 for performance and 95 for accessibility, best practices, and search optimization on informational pages. No minimum classification accuracy was fixed in advance, so accuracy is reported as a finding rather than a pass-or-fail criterion. Constraints included materials (a microphone, plain white paper, a blue colored pencil or crayon, and a phone camera or scanner), cost (public datasets and no paid hosting or subscriptions), time (a 10-second recording, the 30-second processing limit, and a short development period), computational resources (CPU-only inference and a 4.5 MB upload ceiling on the hosting platform), and safety (no diagnostic claims, a comfortable vocal effort with the option to stop, no accounts or retained submissions, and login-restricted access).

# Design and Methodology

Stillwell was designed as two independent classifiers joined by late fusion inside a single web application: a React browser interface records and uploads the inputs, and a Python (FastAPI) server validates them, runs the models, and returns the results (Figure 1). Late fusion was chosen because the public voice and drawing datasets come from different people, so a single model could not be trained on paired measurements, and because separate branches let one result still be returned when the other input fails. The voice branch uses 195 recordings from a public dataset (Little, 2007), split by person rather than by recording (training, 135 recordings from 22 name-based identifiers; validation, 18 from 3; testing, 42 from 7) so that the same voice could not appear in both training and testing (Saeb et al., 2017); the drawing branch uses 1,734 wave images (CornelioAC, n.d.), divided approximately 80:10:10 with class stratification (1,387, 173, and 174), by image because no person identifiers exist (Figure 2). For voice, 13 jitter, shimmer, and noise measures are extracted with Praat through Parselmouth (Jadoul et al., 2018), the 12 skewed measures are log-transformed, all are standardized using training-set statistics, and a class-balanced logistic regression classifies them; this small, regularized model was selected to limit overfitting on a small and imbalanced dataset and to run quickly on a CPU, with its regularization strength (C = 0.03) taken from person-grouped four-fold cross-validation in the research notebook (a later rerun scored C = 0.01 almost identically). For drawings, an ImageNet-pretrained MobileNetV2 with frozen weights, followed by average pooling, 30% dropout, and a two-class output, was chosen because transfer learning suits a limited dataset and the architecture was designed for efficient computation (Sandler et al., 2018). Preprocessing was designed to preserve the movement information while satisfying the input and time constraints (Figure 3): browser audio is rejected if shorter than 9.5 seconds, silent, or clipped, and the complete recording is converted to MP3, after which the model analyzes the steadiest fully voiced 0.2-second window, defined by the lowest combined jitter and shimmer; photographs, images, and PDF scans are converted to lossless color PNG files, blank margins are trimmed without altering the line (in a simulation, shrinking a whole page reduced accuracy to 51–65%, compared with 89–93% after trimming), and each image is resized once to 224 × 224 pixels. To control variation between users, the interface standardizes both tasks (Figure 4): after a three-second countdown the participant sustains "ahhh" at a comfortable, steady pitch for 10 seconds, with automatic stopping, playback, and retry; the participant then draws the reference wave naturally on plain white paper with a blue colored pencil or crayon, photographs it from directly above in even light, and previews it before submission (Figure 5). The blue-on-white rule standardizes capture, but it does not exactly match the training images, which contain blue ink on tinted backgrounds or gray pencil, so its effect remains to be validated. Fusion computes w × voice + (1 − w) × drawing; 21 values of w from 0 to 1 were compared on 3,600 simulated validation pairs matched only by class label, and the selected voice weight was 0.0 (tied with 0.05 and 0.10), meaning that the combined output currently equals the drawing output and no benefit from fusion has been demonstrated. A later experiment compared eight classifier types using person-grouped nested cross-validation; the best (a linear support vector machine) did not meaningfully improve on the logistic regression (balanced accuracy 0.723 vs. 0.721), so the model was kept. As an outside check, the unchanged voice processing and model were then run on 81 telephone recordings from a separate public dataset (Prior et al., 2023), under rules written before any voice measurement was computed. The model performed no better than chance (area under the receiver operating characteristic curve [AUC] = 0.43, 95% interval 0.30–0.56; Figure 7), whereas age and sex alone reached 0.85 because the Parkinson group was much older (mean 67 vs. 48 years). These recordings were short telephone audio, unlike the training data or the application's microphone input, and the application's minimum-length check was bypassed for this test, so the cause cannot be determined; however, the earlier voice results should not be assumed to apply to new recordings, and the voice weight remains 0.0. For deployment (Figure 6), the interface, server, and saved models were packaged into one Docker container, so that the tested environment matched the hosted one, models load once at startup, no database is needed, and temporary files are deleted after every request; after the originally planned Hugging Face hosting required payment, the container was deployed as a login-protected Vercel preview with a 4 MB application upload limit, satisfying the cost, privacy, and platform constraints. The testing plan evaluates each model on held-out data with accuracy, sensitivity, specificity, precision, F1 score, balanced accuracy, and confusion matrices, and evaluates fusion on separately generated simulated test pairs; the application is then tested by comparing its outputs with the notebook's on identical files, timing 10 complete requests and three cold starts in each of three environments (local computer, container, and hosted preview) against the 30-second limit, and checking format conversion, invalid and oversized uploads, simultaneous requests, file deletion, login protection, accessibility audits, and automated browser trials using synthetic inputs. This approach is feasible with free tools and public datasets, without collecting new patient data; testing on Safari, Firefox, physical phones, real blue-pencil drawings, and human users remains necessary before any claim about real-world performance.

# Figures

![](figures/figure1-system-architecture.png)

*Figure 1.* Application architecture from browser to server and model pipeline.

![](figures/figure2-model-design.png)

*Figure 2.* Model architectures, dataset partitions, and fusion-weight selection.

![](figures/figure3-preprocessing-pipeline.png)

*Figure 3.* Audio and image validation, conversion, and preprocessing.

![](figures/figure4-assessment-workflow.png)

*Figure 4.* Standardized assessment workflow.

![](figures/figure5-drawing-instructions.png)

*Figure 5.* Screenshot of the drawing instructions and reference wave shown to participants.

![](figures/figure6-deployment.png)

*Figure 6.* Deployment methodology.

![](figures/figure7-outside-recordings-test.png)

*Figure 7.* The unchanged voice model on 81 outside telephone recordings, using the application's 0.2-second window and two longer alternatives; the dotted line shows guessing.

# AI Usage Log

**Tool:** Claude Code (Anthropic), model Claude Sonnet 5.5, December 1–7, 2026.

**Extent of AI involvement:** The AI wrote the application code (browser interface and server), converted the notebooks into application code, trained and saved the models the application uses, ran the evaluations and tests, deployed the application, made the diagrams and screenshots, and drafted the project documentation and the written materials in this document. The team supplied the original Python scripts and the model notebooks, wrote or provided the instructions below, and made decisions when asked. This log has no record of how the scripts, notebooks, or prompts were produced.

## Four major prompts (all summarized)

| No. and date | Prompt (summary, not verbatim) | Assistance provided |
|---|---|---|
| 1. Dec. 1 | Build Stillwell, a research-only Parkinson's voice and wave-drawing screening web application from three supplied Python training scripts, with accessibility, security, testing, documentation, and deployment requirements. | Reviewed the scripts and fixed problems in them; wrote the interface and server; trained both models; checked data leakage; wrote tests and documentation; built the Docker container; attempted Hugging Face and deployed to Vercel. |
| 2. Dec. 6 | Replace the models and preprocessing with fusion notebook version 7, require blue pencil on white paper, show voice, drawing, and 40/60 combined results, and report evaluation statistics. | Converted the notebook into application code; retrained and saved models; corrected a scaling leak in cross-validation; added an exact speed-up to the audio window search; updated the interface and reports; tested and redeployed. |
| 3. Dec. 6 | Integrate notebook version 8 with its validation-selected fusion weight, run real application trials with timings, and create the science fair materials. | Integrated the weight (voice 0.0); ran trials in three environments and two browsers; produced the trial data, graphs, diagrams, screenshots, evaluation report, problem log, and draft trifold paragraphs; redeployed. |
| 4. Dec. 6 | Compile the application portion (architecture, deployment, trials, problems, security, statistics, trifold content) into a message and attachment package for my partner. | Wrote the partner message and email draft and assembled the ZIP packages. Nothing was sent by the AI. |

## Later major prompt: voice model investigation (summarized)

| No. and date | Prompt (summary, not verbatim) | Assistance provided |
|---|---|---|
| 5. Dec. 7 | Investigate why the voice classifier received a fusion weight of 0.0, retrain and compare other voice models without data leakage or forced results, and re-evaluate fusion. | Wrote the evaluation rules and code; trained and compared the models; corrected its own probability-calibration error from the first run; found a public outside dataset; after the student approved the download, tested the voice model on it; wrote the reports and graphs and added the findings to this document. |

## Troubleshooting and clarification questions (verbatim)

| Question asked | Assistance provided |
|---|---|
| "how will i know if its done" | Explained how the background build reports completion and how to check it. |
| "do you need cloud storage or anything like that or arre you good to host" | Explained that no database or cloud storage was needed and that phone microphone testing requires a secure (HTTPS) address. |
| "can we not use vercel" (asking whether Vercel could be used) | Checked Vercel's limits, found its container runtime workable on the free plan, and asked before deploying. |
| "how long will the build take" | Gave an estimate of 5 to 12 minutes and explained why the first build is slower. |

## Other assistance and decisions

- **Choices the AI introduced:** margin trimming of drawing images, input quality checks and thresholds, the application's security limits, the test procedures and pass tolerances, and the visual design.
- **Decisions made by the student:** use Vercel with no payment card linked; deploy the voice model with C = 0.03; approve downloading the outside voice recordings and adding that test to this document; permit one-time use of a Kaggle key found in the original scripts to download the drawing data.
- **This document:** The AI also drafted the Research Problem and Design and Methodology paragraphs, searched for and checked the sources, made the figure set, and prepared this log and the Works Cited.

# Works Cited

CornelioAC. (n.d.). *Parkinson Yolo dataset* [Data set]. Kaggle. https://www.kaggle.com/datasets/cornelioac/parkinson-yolo-dataset

Jadoul, Y., Thompson, B., & de Boer, B. (2018). Introducing Parselmouth: A Python interface to Praat. *Journal of Phonetics, 71*, 1–15. https://doi.org/10.1016/j.wocn.2018.07.001

Little, M. (2007). *Parkinsons* [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C59C74

Little, M. A., McSharry, P. E., Hunter, E. J., Spielman, J., & Ramig, L. O. (2009). Suitability of dysphonia measurements for telemonitoring of Parkinson's disease. *IEEE Transactions on Biomedical Engineering, 56*(4), 1015–1022. https://doi.org/10.1109/TBME.2008.2005954

Postuma, R. B., Berg, D., Stern, M., Poewe, W., Olanow, C. W., Oertel, W., Obeso, J., Marek, K., Litvan, I., Lang, A. E., Halliday, G., Goetz, C. G., Gasser, T., Dubois, B., Chan, P., Bloem, B. R., Adler, C. H., & Deuschl, G. (2015). MDS clinical diagnostic criteria for Parkinson's disease. *Movement Disorders, 30*(12), 1591–1601. https://doi.org/10.1002/mds.26424

Prior, F., Virmani, T., Iyer, A., Larson-Prior, L., Kemp, A., Rahmatallah, Y., Pillai, L., & Glover, A. (2023). *Voice samples for patients with Parkinson's disease and healthy controls* [Data set]. figshare. https://doi.org/10.6084/m9.figshare.23849127

Rusz, J., Cmejla, R., Ruzickova, H., & Ruzicka, E. (2011). Quantitative acoustic measurements for characterization of speech and voice disorders in early untreated Parkinson's disease. *The Journal of the Acoustical Society of America, 129*(1), 350–367. https://doi.org/10.1121/1.3514381

Saeb, S., Lonini, L., Jayaraman, A., Mohr, D. C., & Kording, K. P. (2017). The need to approximate the use-case in clinical machine learning. *GigaScience, 6*(5), 1–9. https://doi.org/10.1093/gigascience/gix019

Sandler, M., Howard, A., Zhu, M., Zhmoginov, A., & Chen, L.-C. (2018). MobileNetV2: Inverted residuals and linear bottlenecks. In *Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition* (pp. 4510–4520). https://openaccess.thecvf.com/content_cvpr_2018/html/Sandler_MobileNetV2_Inverted_Residuals_CVPR_2018_paper.html

Vásquez-Correa, J. C., Arias-Vergara, T., Orozco-Arroyave, J. R., Eskofier, B., Klucken, J., & Nöth, E. (2019). Multimodal assessment of Parkinson's disease: A deep learning approach. *IEEE Journal of Biomedical and Health Informatics, 23*(4), 1618–1630. https://ieeexplore.ieee.org/document/8444654

World Health Organization. (2023, August 9). *Parkinson disease*. https://www.who.int/news-room/fact-sheets/detail/parkinson-disease

World Wide Web Consortium. (2024, December 12). *Web Content Accessibility Guidelines (WCAG) 2.2*. https://www.w3.org/TR/WCAG22/
