"""Checks the claims going around about Bending Spoons' AI coding costs against its Q3 2026 results release, where
the figures come from, and its two charts.

Reads:  sources/raw/q3_release.txt         pdftotext -layout of the release (made by fetch_sources.sh's PDF)
        results/f1_chart_values.json       the two charts, read marker by marker
Writes: results/f2_claims.json

Every quote from the release is checked to occur in it word for word (whitespace and line-end hyphens ignored).
Every number here is computed from the chart readings. The claims are stated plainly, as they circulate.

    python scripts/f2_claims.py
"""

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
release_raw = (ROOT / "sources/raw/q3_release.txt").read_text()
charts = json.loads((ROOT / "results/f1_chart_values.json").read_text())


def flat(s):
    s = re.sub(r"(\w)-\n\s*(\w)", r"\1-\2", s)  # "euro-\n denominated" -> "euro-denominated"
    s = re.sub(r"Bending Spoons S\.p\.A\. \| Q3 2026 Results \| Page \d+", " ", s)
    return re.sub(r"\s+", " ", s).replace("’", "'").replace("“", '"').replace("”", '"').strip()


RELEASE = flat(release_raw)


def q(src, text):
    """Return text if it occurs word for word in the release (flattened), else fail loudly."""
    assert src == "release"
    t = flat(text)
    assert t in RELEASE, f"not found in the release: {t[:90]}"
    return text


def page_of(text):
    """Release page a quote sits on, from the page footers in the pdftotext output."""
    pages = re.split(r"Bending Spoons S\.p\.A\. \| Q3 2026 Results \| Page (\d+)", release_raw)
    # pages = [p1_text, '1', p2_text, '2', ...]
    for i in range(0, len(pages) - 1, 2):
        if flat(text) in flat(pages[i]):
            return int(pages[i + 1])
    return None


P = charts["panels"]
prs = {d["week"]: d["value"] for d in P["prs_per_contributor"]["series"]["weekly"]}
trend = {d["week"]: d["value"] for d in P["prs_per_contributor"]["series"]["smoothed_trend"]}
est = {d["week"]: d["value"] for d in P["cost_per_pr"]["series"]["estimated"]}
act = {d["week"]: d["value"] for d in P["cost_per_pr"]["series"]["actual"]}
cost = {**est, **act}
measure = {w: ("estimated" if w in est else "actual") for w in cost}
last = max(cost)
first_actual = min(act)
err_prs = P["prs_per_contributor"]["reading_error"]
err_cost = P["cost_per_pr"]["reading_error"]

# Inference cost per contributor, indexed to week 1: pull requests per contributor x cost per pull request.
# Both charts are weekly and indexed to week 1, so the product is cost per contributor, indexed to week 1.
per_contrib = {w: round(prs[w] * cost[w], 3) for w in sorted(cost) if w in prs}

peak_w = max(cost, key=cost.get)
peak_pc_w = max(per_contrib, key=per_contrib.get)


def pct(new, old):
    return round(100 * (new / old - 1), 1)


# The week from which cost per pull request has stayed 90% below the peak.
below90 = [w for w in sorted(act) if all(cost[v] <= 0.1 * cost[peak_w] for v in act if v >= w)]

# The "roughly half since the beginning of 2026": week 1 is an estimate, the last week is a GPU bill. If what was
# really spent in week 1 differs from the estimate by a factor f, the change since week 1 is cost[last]/f - 1.
f_no_change = round(cost[last] / cost[1], 3)  # f at which the change since week 1 would be zero

out = {
    "headline": "AI coding spend is down 90%",
    "release": {"title": "Bending Spoons Announces Q3 2026 Results", "date": "2026-11-19",
                "url": "https://bendingspoons.com/documents/financials/2026/bsp_ex99-1-20261119-210314.pdf",
                "sec_filing": "https://www.sec.gov/Archives/edgar/data/0002004711/000200471126000027/bsp_ex99-1.htm",
                "harness_paragraph": q("release", "During Q3 2026, we continued improving our proprietary AI harness. "
                    "It is built on open-source components and automatically selects the appropriate AI model for each "
                    "task, balancing effectiveness and cost. Available models include a range of self-hosted, "
                    "open-weight models, which we use for most tasks. For the most complex or highest-stakes tasks—and "
                    "to supervise less advanced models—we use more expensive, closed-weight models. Our model-agnostic "
                    "harness keeps us independent of any single third-party vendor."),
                "results_sentence": q("release", "Since the beginning of 2026, we have increased the number of pull "
                    "requests⁵ per Spooner software engineer more than fourfold while reducing inference cost per pull "
                    "request by roughly half, and by over 90% from mid-year peak levels."),
                "pull_request_footnote": q("release", "A “pull request” is a formal proposal to add, modify, or remove "
                    "code in a shared software repository."),
                "chart_footnote": charts["footnote"],
                "chart_labels": {"before": "Extensive use of closed-weights models via API",
                                 "after": "Heavier reliance on open-weights, self-hosted models"},
                "page": page_of("Since the beginning of 2026, we have increased the number of pull requests")},
    "series": {"weeks": list(range(1, last + 1)), "prs_per_contributor": prs, "prs_trend": trend,
               "cost_per_pr": cost, "cost_measure": measure, "cost_per_contributor": per_contrib,
               "missing_weeks": [w for w in range(1, last + 1) if w not in cost],
               "reading_error": {"prs_per_contributor": err_prs, "cost_per_pr": err_cost}},
    "numbers": {
        "last_week": last, "first_actual_week": first_actual, "last_estimated_week": max(est),
        "prs_last": prs[last], "prs_trend_last": trend[last],
        "prs_change_since_w1_x": round(prs[last] / prs[1], 2),
        "prs_change_since_peak_x": round(prs[last] / prs[peak_w], 2),
        "prs_at_peak_week": prs[peak_w],
        "cost_peak_week": peak_w, "cost_peak": cost[peak_w], "cost_peak_measure": measure[peak_w],
        "cost_last": cost[last], "cost_w1": cost[1],
        "cost_change_since_w1_pct": pct(cost[last], cost[1]),
        "cost_change_since_peak_pct": pct(cost[last], cost[peak_w]),
        "cost_last_estimated": est[max(est)], "cost_max_estimated": max(est.values()),
        "cost_max_estimated_week": max(est, key=est.get),
        "cost_change_w1_to_last_estimate_x": round(est[max(est)] / est[1], 2),
        "weeks_from_peak_to_last": last - peak_w,
        "first_week_staying_90pct_below_peak": below90[0] if below90 else None,
        "cost_change_since_w1_if_last_week_were": {w: pct(cost[w], cost[1]) for w in sorted(act)},
        "per_contrib_peak_week": peak_pc_w, "per_contrib_peak": per_contrib[peak_pc_w],
        "per_contrib_last": per_contrib[last],
        "per_contrib_change_since_peak_pct": pct(per_contrib[last], per_contrib[peak_pc_w]),
        "per_contrib_change_since_w1_x": round(per_contrib[last] / per_contrib[1], 2),
        "per_contrib_last_estimated": per_contrib[max(est)],
        "estimate_factor_for_no_change_since_w1": f_no_change,
    },
}

n = out["numbers"]
C = []  # the claims as they circulate, headline first


def claim(cid, text, verdict, source, note, numbers=None):
    C.append({"id": cid, "claim": text, "verdict": verdict, "source": source, "note": note, "numbers": numbers or {}})


claim("spend", "Bending Spoons' AI coding spend is down 90%", "narrower",
      out["release"]["results_sentence"],
      "The release reports cost per pull request, never spend. Multiplying its two charts gives inference cost per "
      "contributor: down {a}% from its week-{pw} peak, and {b}× its week-1 level. And from week {pw} the chart counts "
      "GPU costs; it doesn't say it counts the people and the rest of the infrastructure that run the models.".format(
          a=-n["per_contrib_change_since_peak_pct"], pw=n["per_contrib_peak_week"], b=n["per_contrib_change_since_w1_x"]))
claim("per_pr", "Inference cost per pull request fell 90% from a mid-year peak", "matches",
      out["release"]["results_sentence"],
      "Week {pw} ({p}) to week {l} ({c}): {d}%. The peak is the first week measured from GPU costs.".format(
          pw=n["cost_peak_week"], p=n["cost_peak"], l=n["last_week"], c=n["cost_last"],
          d=n["cost_change_since_peak_pct"]))
claim("prs", "Pull requests went up 4×", "matches", out["release"]["results_sentence"],
      "Per engineer, since January: {x}× in week {l} ({t}× on the smoothed trend). From the peak week it is {y}×, so "
      "quoted next to the 90%, the 4× starts {g} weeks earlier.".format(
          x=n["prs_change_since_w1_x"], l=n["last_week"], t=n["prs_trend_last"], y=n["prs_change_since_peak_x"],
          g=n["cost_peak_week"] - 1))
claim("engineers", "It has 400+ engineers", "not_in_source", None, "The release gives no engineer count.")
claim("revenue", "It is on pace for over $3B in revenue this year", "matches",
      q("release", "Revenue of $3.07 billion to $3.09 billion, implying year-over-year organic growth of 4% at the midpoint"),
      "The full-year forecast. Most of the growth is bought: Q3 revenue rose 125%, organic growth was 3%.")
claim("harness", "It built its own AI harness", "matches",
      q("release", "we continued improving our proprietary AI harness. It is built on open-source components"),
      "Proprietary, built on open-source parts.")
claim("open", "It moved most coding tasks to open-weight models", "matches",
      q("release", "Available models include a range of self-hosted, open-weight models, which we use for most tasks."),
      "The release says most tasks, and that the open-weight models are self-hosted.")
claim("fraction", "It keeps closed models for only a fraction of the work", "narrower",
      q("release", "For the most complex or highest-stakes tasks—and to supervise less advanced models—we use more "
        "expensive, closed-weight models."),
      "Closed models also supervise the open ones, and the release gives no share of the work for either kind.")
claim("swap", "It swaps the models underneath whenever something better comes out", "not_in_source",
      q("release", "Our model-agnostic harness keeps us independent of any single third-party vendor."),
      "Consistent with a model-agnostic harness, but the release doesn't say models are swapped as better ones appear.")
out["claims"] = C

(ROOT / "results/f2_claims.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
for k, v in n.items():
    print(f"{k:45s} {v}")
for c in C:
    print(f"[{c['verdict']:13s}] {c['claim'][:60]:60s} | {c['note'][:110]}")
