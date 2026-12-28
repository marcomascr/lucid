# Lucid

Paste a job post and find out what could put candidates off, plus an estimated salary range.
Lucid is free, non-commercial, works for any industry and runs on your own computer.

**Status:** the salary model and the analysis work. There is no visual interface yet: you send a post to a local
address and get a JSON report. The Claude features are tested with simulated replies, not yet with the live API.

## What you get

- **A score out of 100**, with the points lost and the reason for each.
- **A salary estimate:** low, middle and high yearly pay in USD.
- **A clearer rewrite** (needs a Claude API key). Missing details are marked, like `[add salary range]`.

For [this example](web/example.json), a "Junior Accountant" post in Columbus, OH that asks for 5 years of experience,
Lucid gives **50 out of 100**:

| Problem | Points lost |
|---|---|
| No salary | 25 |
| Entry level, but experience required | 15 |
| No schedule | 10 |

Estimated salary: $51,500 to $78,800, with a middle estimate of $63,000.

## Run it

You need [uv](https://docs.astral.sh/uv/), Node.js 20.9 or newer, and macOS or Linux.

**1. Get the code.**

```sh
git clone https://github.com/marcomascr/lucid.git
cd lucid
mkdir -p data/raw
```

**2. Train the salary model.** The trained model is not included in this repository. Download
[LinkedIn Job Postings (2023 - 2024)](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings) from Kaggle and
put `postings.csv` in `data/raw/`. Then, from the main folder:

```sh
cd ml
uv sync
./run.sh -m lucid_ml.prepare
./run.sh -m lucid_ml.train
```

Training takes a minute or two on a recent laptop. You can skip this step: you still get the score, without an estimate.

**3. Start the salary service** from the main folder.

```sh
cd api
uv sync
./run.sh -m uvicorn lucid_api.main:app --port 8000 --no-access-log
```

Or with Docker, from the main folder:

```sh
docker build -f api/Dockerfile -t lucid-api .
docker run --rm -p 127.0.0.1:8000:8000 -v "$PWD/data/processed/model.joblib:/model/model.joblib:ro" lucid-api
```

**4. Start Lucid** in a second terminal, from the main folder.

```sh
cd web
npm install
cp .env.example .env.local   # optional: add your Claude API key here
npm run dev
```

**5. Analyze a post** in a third terminal, from the main folder.

```sh
curl http://127.0.0.1:3210/api/analyze -H 'content-type: application/json' -d @web/example.json
```

`post` is required (50 to 20,000 characters). `title` and `location` are optional with a key. Without one, add them:
the salary estimate needs a title.

## With and without a Claude API key

| | No key | With a key |
|---|---|---|
| Score and problems | Yes, using text patterns | Yes, using facts Claude extracts |
| Salary estimate | Yes, if you give a title | Yes |
| Skills, benefits and work type | No | Yes |
| Rewrite | No | Yes |

You pay Anthropic for your own usage. One analysis makes 2 calls, or up to 3 if a rewrite has to be redone. Lucid stops
at 100 calls a day unless you change `DAILY_LLM_CALLS`. It uses Claude Opus 5.6; set `LUCID_MODEL` to change that.

## How the score works

Every post starts at 100. Plain code rules, not the LLM, decide the points.

| Problem | Points |
|---|---|
| No salary | 25 |
| No duties | 20 |
| Entry level, but asks for 3 or more years | 15 |
| No location (remote counts as a location) | 10 |
| No schedule | 10 |
| More than 12 requirements | 10 |
| More than 1,000 words | 10 |

The points are our judgment. They are not measured from how candidates behave.

## How good is the salary estimate?

Tested once on 5,190 posts the model had never seen:

| | Lucid | Baseline: median pay for the title |
|---|---|---|
| Median error, all posts | $10,889 | $28,650 |
| Median error, titles the baseline knows | $9,750 | $13,200 |
| Real salary inside the range | 79.7% (target: 80%) | |

The second row is the fairer comparison, because the baseline has never seen 69% of the titles.
See [all results by job category](ml/reports/RESULTS.md) and [every cleaning rule](ml/README.md).

## Privacy and safety

- Lucid does not store or log posts. It saves only a date and the number of LLM calls made that day.
- With a key, the post is sent to Anthropic, whose own data retention terms apply. Without one, it stays on your computer.
- Pasted posts are treated as untrusted text. Claude is told to ignore instructions inside them and has no tools.
- Facts that Claude extracts are dropped unless their wording appears in the post.
- A rewrite is hidden if it adds a number, link, email or common benefit that is not in the post. This can't catch every
  added claim, so read the rewrite before you publish it.
- Lucid only accepts requests from your own computer.

## Limitations

- The estimate reflects **advertised US pay from 24 March to 20 April 2024**, not current pay or what people really earn.
- Ranges are wide: typically about $57,000 from low to high. Treat them as a rough guide.
- Part-time pay is shown as a full-time yearly amount.
- Places Lucid can't match to the US get no estimate. A few smaller US areas are missed too, unless you add the state.
- Very short posts give much weaker estimates. The report marks them with `limited_text`.
- Without a key, patterns can miss details. They found the pay in 95% of 1,460 real posts with a dollar figure.
- Lucid is written for posts in English.

## Tests

```sh
cd ml && ./run.sh -m pytest     # data cleaning and model
cd api && ./run.sh -m pytest    # salary service
cd web && npm test              # rules, scoring, LLM handling and endpoint
```

## Project layout

- `ml/`: cleans the data, trains and tests the salary model
- `api/`: the salary service (FastAPI, Docker)
- `web/`: the analysis: LLM calls, rules, scoring and rewrite (Next.js)

## Data and license

The salary model is trained on [LinkedIn Job Postings (2023 - 2024)](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings)
by Arsh Koneru, listed on Kaggle under CC BY-SA 4.0. It was collected from LinkedIn, whose own terms may also apply.
Neither the data nor the trained model is in this repository.

No license has been chosen for the code yet.
