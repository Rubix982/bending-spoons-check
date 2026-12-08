# Checking "Bending Spoons AI coding spend is down 90%"

A LinkedIn post of about 7 December 2026, by the CEO of Lyceum (which sells open-model inference), says "Bending
Spoons AI coding spend is down 90%". This repository checks that post against Bending Spoons' own Q3 2026 results
release (19 November 2026), which is where its numbers come from.

The release says how the cost fell: in mid-2026 Bending Spoons moved most coding tasks from closed-weight models,
bought from their makers and paid per token, to open-weight models on its own GPUs. Its own harness picks the model
for each task, and keeps "more expensive, closed-weight models" for the hardest tasks and to supervise the rest.

The release reports **inference cost per pull request**, not spend. It prints two charts, both indexed to week 1 of
2026: pull requests per contributor, and inference cost per pull request. The post shows only the second. Multiplying
them week by week gives inference cost per contributor, which is:

- **down 90.5%** from its peak in week 32, and
- **2.5 times** its week-1 level in week 42.

![The opening of the page: why the cost fell, as the release tells it, and the two charts multiplied, compared with week 1](docs/hero.png)

Four more things the charts show:
- The cost line changes measure at week 30. Up to week 29 it's an estimate from average third-party API prices; from
  week 32 it's GPU costs; weeks 30 and 31 are missing. The 92.7% fall from the peak is measured on GPU costs at both
  ends, but the release's "roughly half" since January compares a GPU bill with an estimate.
- The two sides count different things. An API price includes the model makers' chips, power, staff and margin;
  "GPU costs" doesn't say it counts the people and the rest of the infrastructure that run the models in-house. The
  first week on Bending Spoons' own GPUs cost as much per pull request as the last week on APIs (7.75 against 7.55);
  the fall came over the next 10 weeks.
- "Roughly half" rests on the last week: −43% at week 42, −30% at week 41, −6% at week 38.
- The post's "90% ... while PRs went up 4x" pairs a fall counted from week 32 with a rise counted from week 1.

![The ruler explorer: if January's real cost was 43% below the estimate, cost per pull request hasn't fallen since January](docs/ruler.png)

The page: [Open Concept Lab](https://rubix982.github.io/open-concept-lab/demos/bending-spoons-check/index.html).
Six questions for Bending Spoons are in [REPORT.md](REPORT.md).

## The checks

| Script | What it does | Writes |
|---|---|---|
| `scripts/fetch_sources.sh` | Downloads the release PDF and Lyceum's homepage, extracts the release's text and chart image, checks fingerprints | `sources/raw/` |
| `scripts/f1_read_charts.py` | Reads every marker on both charts from the image: gridlines by colour, markers by colour or shape | `results/f1_chart_values.json` |
| `scripts/f2_claims.py` | Checks each claim in the post against the release, word for word, and computes every number | `results/f2_claims.json` |
| `scripts/f3_company.py` | Takes what the release says about the company itself: revenue, acquisitions, debt | `results/f3_company.json` |
| `page/build.py` | Builds the page from the results, so every number on it is computed | `page/index.html` |

Nothing here costs money or needs an account.

## Running it

```sh
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
sh scripts/fetch_sources.sh        # needs curl and poppler (pdftotext, pdfimages)
python scripts/f1_read_charts.py
python scripts/f2_claims.py
python scripts/f3_company.py
python page/build.py
```

## Known limits

- Values are read from a picture, to about one pixel: 0.008 on the left chart and 0.012 on the right. Every marker
  sits within 1.2 pixels of a whole week, and week 1 reads as 1.00 on both charts.
- The charts are indices with no dollar amounts, so the size of the spend is unknown. Total spend would also need the
  number of contributors, which the release doesn't give.
- The release is also filed with the SEC (Form 6-K, exhibit 99.1), but sec.gov refuses scripts that don't send an
  email address, so the company's copy is used.
- "400+ engineers" appears in a post on X by a Bending Spoons employee; X wouldn't load it, so it is cited as a search
  engine indexed it on 8 December 2026.
- The LinkedIn post is transcribed from a screenshot (`sources/linkedin_post.txt`); the screenshot isn't included.

## Licence

The code is MIT. Bending Spoons' release, its chart image and Lyceum's homepage belong to their owners and aren't
included; `sources/raw/SHA256SUMS` holds the fingerprints of the copies read on 8 December 2026, and
`fetch_sources.sh` downloads them again.
