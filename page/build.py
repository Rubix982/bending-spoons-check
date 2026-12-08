"""Builds page/index.html from page/template.html and the results, so every number on the page is computed.

Tokens in the template:  {{name}}  a value from T below, HTML-escaped;   __DATA__  the chart data as JSON.
The build fails on any token it doesn't know, and on any left unreplaced.

    python page/build.py [--repo URL] [--public]     ->  page/index.html

--public leaves out the marker-overlay image (it is the release's own image, kept out of public copies) and links to
the release instead.
"""

import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
R = lambda n: json.loads((ROOT / "results" / n).read_text())
f1, f2, f3 = R("f1_chart_values.json"), R("f2_claims.json"), R("f3_company.json")
n = f2["numbers"]
repo = sys.argv[sys.argv.index("--repo") + 1] if "--repo" in sys.argv else ""


def pct(v, d=1):
    """-92.7 -> '−92.7%'; +14 -> '+14%'"""
    s = f"{abs(v):.{d}f}".rstrip("0").rstrip(".") if d else f"{abs(v):.0f}"
    return ("−" if v < 0 else "+") + s + "%"


def drop(v, d=1):
    """-92.7 -> '92.7%' (for 'fell 92.7%')"""
    assert v < 0
    return f"{-v:.{d}f}".rstrip("0").rstrip(".") + "%"


def times(v, d=1):
    return f"{v:.{d}f}".rstrip("0").rstrip(".") + "×"


def usd(v):
    return f"${v / 1e6:,.0f} million"


rel = f2["release"]
post_paras = (ROOT / "sources/linkedin_post.txt").read_text().split("\n\n")[1:]
T = {
    # the post and the release
    "post_headline": f2["post"]["headline"],
    "harness_paragraph": rel["harness_paragraph"],
    "results_sentence": rel["results_sentence"],
    "chart_footnote": rel["chart_footnote"],
    "label_before": rel["chart_labels"]["before"],
    "label_after": rel["chart_labels"]["after"],
    "pr_footnote": rel["pull_request_footnote"],
    "release_url": rel["url"],
    "lyceum_title": f2["lyceum"]["title"].split(" | ")[0],
    "lyceum_desc": f2["lyceum"]["description"],
    # chart numbers
    "last": str(n["last_week"]),
    "peak_w": str(n["cost_peak_week"]),
    "peak": f"{n['cost_peak']:.2f}",
    "cost_last": f"{n['cost_last']:.2f}",
    "last_est_w": str(n["last_estimated_week"]),
    "last_est": f"{n['cost_last_estimated']:.2f}",
    "est_rise": times(n["cost_change_w1_to_last_estimate_x"]),
    "cost_since_peak": pct(n["cost_change_since_peak_pct"]),
    "cost_drop_peak": drop(n["cost_change_since_peak_pct"]),
    "cost_since_w1": pct(n["cost_change_since_w1_pct"]),
    "cost_drop_w1": drop(n["cost_change_since_w1_pct"], 0),
    "cost_drop_from_est": drop(round(100 * (n["cost_last"] / n["cost_last_estimated"] - 1), 1)),
    "below90_w": str(n["first_week_staying_90pct_below_peak"]),
    "weeks_fall": str(n["weeks_from_peak_to_last"]),
    "prs_last": f"{n['prs_last']:.2f}",
    "prs_trend_last": f"{n['prs_trend_last']:.2f}",
    "prs_x": times(n["prs_change_since_w1_x"]),
    "prs_trend_x": times(n["prs_trend_last"]),
    "prs_peak": f"{n['prs_at_peak_week']:.2f}",
    "prs_x_peak": times(n["prs_change_since_peak_x"]),
    "gap_weeks": str(n["cost_peak_week"] - 1),
    "pc_peak_w": str(n["per_contrib_peak_week"]),
    "pc_peak": f"{n['per_contrib_peak']:.1f}",
    "pc_last": f"{n['per_contrib_last']:.2f}",
    "pc_drop_peak": drop(n["per_contrib_change_since_peak_pct"]),
    "pc_x_w1": times(n["per_contrib_change_since_w1_x"]),
    "pc_x_w1_words": f"{n['per_contrib_change_since_w1_x']:.1f}".rstrip("0").rstrip(".") + " times",
    "f_no_change": f"{n['estimate_factor_for_no_change_since_w1']:.2f}",
    "f_no_change_pct": f"{100 * (1 - n['estimate_factor_for_no_change_since_w1']):.0f}%",
    "w41": pct(n["cost_change_since_w1_if_last_week_were"]["41"]),
    "w38": pct(n["cost_change_since_w1_if_last_week_were"]["38"]),
    "last_step": pct(100 * (f2["series"]["cost_per_pr"][str(n["last_week"])] / f2["series"]["cost_per_pr"][str(n["last_week"] - 1)] - 1), 0),
    "err_prs": f"{f1['panels']['prs_per_contributor']['reading_error']:.3f}",
    "err_cost": f"{f1['panels']['cost_per_pr']['reading_error']:.3f}",
    "max_x_off": f"{max(abs(d['x_off_px']) for p in f1['panels'].values() for k, v in p['series'].items() if k != 'smoothed_trend' for d in v):.1f}",
    # the company
    "rev25": usd(f3["revenue_q3"]["2025"]),
    "rev26": usd(f3["revenue_q3"]["2026"]),
    "rev_pct": f"{f3['revenue_q3']['change_pct']}%",
    "q_growth": f3["quotes"]["growth"],
    "q_acquired": f3["quotes"]["acquired"],
    "q_organic": f3["quotes"]["organic"],
    "q_separation": f3["quotes"]["separation"],
    "q_net_debt": f3["quotes"]["net_debt"],
    "q_ipo": f3["quotes"]["ipo"],
    "q_forecast": f3["quotes"]["forecast"],
    # ISO weeks of the two purchase dates the release gives ("On September 4, 2026, we completed the acquisition of
    # Airtable"; Miro: "The acquisition closed on October 26, 2026."), checked against the release text by f3.
    "airtable_wk": str(__import__("datetime").date(2026, 9, 4).isocalendar()[1]),
    "w_last_est": f"{100 * n['cost_last_estimated'] / 8:.1f}%",
    "w_peak": f"{100 * n['cost_peak'] / 8:.1f}%",
    "w_last": f"{100 * n['cost_last'] / 8:.1f}%",
    "rev25_w": f"{100 * f3['revenue_q3']['2025'] / f3['revenue_q3']['2026']:.1f}%",
    "repo_link": f'<a href="{html.escape(repo)}">Code and data</a>' if repo else "",
    "label_before_js": json.dumps(rel["chart_labels"]["before"]),
    "label_after_js": json.dumps(rel["chart_labels"]["after"]),
}
RAW = {"repo_link", "label_before_js", "label_after_js"}  # already HTML, or JavaScript strings

data = {
    "prs": f2["series"]["prs_per_contributor"], "trend": f2["series"]["prs_trend"],
    "cost": f2["series"]["cost_per_pr"], "measure": f2["series"]["cost_measure"],
    "pc": f2["series"]["cost_per_contributor"], "last": n["last_week"], "peak": n["cost_peak_week"],
    "claims": f2["claims"],
    "mentions": {k: [x for x in v if x != f3["quotes"]["separation"]] for k, v in f3["mentions"].items()}, "post": post_paras,
    "f0": n["estimate_factor_for_no_change_since_w1"],
}

tpl = (ROOT / "page/template.html").read_text()


def sub(m):
    k = m.group(1)
    if k not in T:
        raise KeyError(f"unknown token {k}")
    return T[k] if k in RAW else html.escape(T[k], quote=True)


out = re.sub(r"\{\{(\w+)\}\}", sub, tpl)
out = out.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
assert "{{" not in out and "__DATA__" not in out
img = ROOT / "page/img/q3-p4-overlay.jpg"
out = out.replace("<!--OVERLAY-->", (
    '<img src="img/q3-p4-overlay.jpg" alt="The release\'s two charts with a red cross on every marker the script read" '
    'width="2000" height="1092">' if img.exists() and "--public" not in sys.argv else
    '<p>The release\'s image isn\'t copied here; it is on page 4 of the <a href="' + html.escape(rel["url"]) +
    '">release</a>, and <code>scripts/f1_read_charts.py</code> draws the same check from a fresh download.</p>'))
(ROOT / "page/index.html").write_text(out)
print("page/index.html", len(out), "bytes; overlay", img.exists(), "; repo link", bool(repo))
