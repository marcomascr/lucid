# Lucid salary model

Estimates the 10th, 50th and 90th percentile of **advertised yearly pay in USD** from a post's title,
description, location and experience level. Real results: [reports/RESULTS.md](reports/RESULTS.md).

## Run
Put `postings.csv` in `data/raw/`, then from `ml/`:

    uv sync
    ./run.sh -m pytest
    ./run.sh -m lucid_ml.prepare    # clean, group, split
    ./run.sh -m lucid_ml.train      # train, tune, calibrate
    ./run.sh -m lucid_ml.diagnose   # leak checks on validation
    ./run.sh -m lucid_ml.evaluate   # test set; refuses to run twice
    ./run.sh -m lucid_ml.report

## Rules
- **Pay:** midpoint of the posted range, or the posted median if there is no range.
- **Yearly:** hourly x 2,080, weekly x 52, biweekly x 26, monthly x 12. Part-time pay becomes a full-time equivalent.
- **Currency:** USD only.
- **Outliers:** drop pay under $15,080 (federal minimum wage, full time) or over $1,000,000, and ranges whose
  maximum is over 3x the minimum. Wrong pay periods are dropped, not guessed.
- **Duplicates:** same title, description and location: keep the newest.
- **Leak protection:** every number and pay unit is removed from titles and descriptions. Only years of
  experience, title levels ("Engineer 2") and retirement plan names are kept, as words. The build fails if a digit survives.
- **Sets:** 70% train, 15% validation (half for tuning, half for calibrating the range), 15% test. Posts with about
  70%+ similar descriptions, or the same company and title, stay in one set.
- **Baseline:** median by title, else the overall median.

## Limits
- US posts from 24 March to 20 April 2024. Not adjusted for later pay changes.
- Advertised pay, not what people earn. Trained only on posts that showed pay.
- Pay amounts written out in words are not removed.
- Job categories come from title keywords and only affect the results breakdown.
- Data format matches Kaggle's "LinkedIn Job Postings (2023 - 2024)" (`arshkon/linkedin-job-postings`), listed there as
  CC BY-SA 4.0. It was scraped from LinkedIn, whose own terms may also apply. The data is not in this repo.
