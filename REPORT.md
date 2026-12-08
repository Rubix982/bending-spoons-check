# A note for Bending Spoons' investor relations team

On 7 December 2026 a LinkedIn post summed up page 4 of your Q3 2026 results release as "Bending Spoons AI coding
spend is down 90%". We checked the post against the release, and read the two charts on page 4 marker by marker.
Nothing here was reviewed by Bending Spoons; this is what we did and what we would like to ask.

## What we read

- The release PDF from bendingspoons.com (SHA-256 `1fe4d8ce…821c1`), page 4: the harness paragraph, the sentence on
  pull requests and cost per pull request, and the image holding the two charts and their footnote.
- Every marker on both charts, read from the image (`scripts/f1_read_charts.py`; values in
  `results/f1_chart_values.json`). Week 1 reads as 1.00 on both, and every marker sits within 1.2 pixels of a whole
  week.

## What the charts show

| | Week 1 | Week 32 (peak) | Week 42 | Week 1 → 42 | Week 32 → 42 |
|---|---|---|---|---|---|
| Pull requests per contributor | 1.00 | 3.39 | 4.40 | 4.4× | 1.3× |
| Inference cost per pull request | 1.00 (estimate) | 7.75 (GPU costs) | 0.57 (GPU costs) | −43% | −92.7% |
| Product: inference cost per contributor | 1.00 | 26.3 | 2.50 | 2.5× | −90.5% |

The release's sentence ("more than fourfold", "roughly half", "over 90% from mid-year peak levels") agrees with its
charts. The post's headline speaks of spend, which the release doesn't; read as cost per contributor, it holds from
week 32 and not from week 1.

## Questions

1. Does the cost marked "Actual" include the closed-weight models the harness still uses for the hardest tasks and to
   supervise, or only GPU costs?
2. Are the GPUs paid for by the hour, or are they a fixed fleet whose cost is spread over more pull requests as use
   grows?
3. What did week 1 cost on the invoices, compared with the estimate from average API prices? The "roughly half"
   since January depends on it: if January's real cost was 43% below the estimate, cost per pull request hasn't
   fallen since January.
4. Did the typical pull request get smaller over the year? Cost per pull request falls if the same work is split
   into more of them.
5. Is a "contributor" (the chart's title) the same as a "Spooner software engineer" (the sentence), and how many were
   there in week 1 and in week 42?

Everything above can be rerun from this repository; see the README.
