"""Reads the two charts on page 4 of Bending Spoons' Q3 2026 results release, marker by marker.

The release (19 Nov 2026) prints one image holding two charts, both "2026, indexed, week 1 = 1":
  left:  "Pull requests per contributor", weekly values as green dots and a smoothed trend line;
  right: "Inference cost per pull request", "Estimated" (hollow grey circles, dashed) to week 29 and "Actual"
         (black dots, solid) from week 32. Its footnote: "Estimated cost based on average API per token pricing from
         third-party vendors. Actual cost based on GPU costs. Data for week 30 and week 31 unavailable as we updated our
         tracking capabilities".

How it reads them:
  1. The y scale comes from the chart's own gridlines, found as rows of light grey pixels, matched to their labels
     (1..5 on the left, 1..8 on the right).
  2. Green dots are found by colour and their centres taken.
  3. Hollow circles are found by shape: a dark ring around a light centre. Black dots: a dark disc wider than the line.
  4. The x scale is fitted to the markers themselves (they sit on whole weeks), and each marker is given its week.
  5. Each value is read from the marker's centre. Reading error: about 1 pixel, which is 0.008 on the left chart and
     0.012 on the right; it is recorded in the output.

    python scripts/f1_read_charts.py      ->  results/f1_chart_values.json
"""

import json
import pathlib

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMG = ROOT / "sources/raw/images/q3_p4-000.jpg"  # pdfimages -j -f 4 -l 4 of the release
OUT = ROOT / "results/f1_chart_values.json"

im = np.asarray(Image.open(IMG).convert("RGB")).astype(float)
H, W, _ = im.shape
R, G, B = im[..., 0], im[..., 1], im[..., 2]
grey = im.mean(axis=2)
dark = 255 - grey  # 0 white .. 255 black

# The two panels split at the image's middle; plot areas found below by gridlines.
PANELS = {"prs_per_contributor": (40, 990), "cost_per_pr": (1060, 1990)}


def gridlines(x0, x1):
    """Rows where most of the plot width is light grey (gridline colour), merged into single rows."""
    seg = im[:, x0 + 60 : x1 - 60]
    light = (seg.mean(axis=2) > 200) & (seg.mean(axis=2) < 245) & (np.ptp(seg, axis=2) < 12)
    frac = light.mean(axis=1)
    rows = np.where(frac > 0.5)[0]
    groups, cur = [], [rows[0]]
    for r in rows[1:]:
        if r - cur[-1] <= 2:
            cur.append(r)
        else:
            groups.append(cur)
            cur = [r]
    groups.append(cur)
    rows = [float(np.average(g, weights=frac[g])) for g in groups]
    return [r for r in rows if 150 < r < 880]  # inside the plot area: drops the panel's rounded border


def fit_y(rows, labels):
    """Least-squares line value = a + b*row through gridline rows and their labels."""
    b, a = np.polyfit(rows, labels, 1)
    resid = np.array(labels) - (a + b * np.array(rows))
    return a, b, float(np.abs(resid).max())


def green_dots(x0, x1):
    m = (G > 150) & (G - R > 30) & (G - B > 60)
    m[:, :x0] = False
    m[:, x1:] = False
    lab, n = ndimage.label(m)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(ys) < 20:
            continue
        w = (G[ys, xs] - B[ys, xs])  # weight by greenness so the anti-aliased edge counts less
        out.append((float(np.average(xs, weights=w)), float(np.average(ys, weights=w)), len(ys)))
    return out


def ring_score(cx, cy, r=5.0):
    ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    xs = np.clip(np.round(cx + r * np.cos(ang)).astype(int), 0, W - 1)
    ys = np.clip(np.round(cy + r * np.sin(ang)).astype(int), 0, H - 1)
    return dark[ys, xs].mean() - dark[int(cy) - 1 : int(cy) + 2, int(cx) - 1 : int(cx) + 2].mean()


def disc_score(cx, cy, r=4):
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    k = (xx**2 + yy**2) <= r * r
    patch = dark[int(cy) - r : int(cy) + r + 1, int(cx) - r : int(cx) + r + 1]
    return patch[k].mean()


def refine(score, cx, cy, span=3, step=0.25):
    best = (score(cx, cy), cx, cy)
    for dx in np.arange(-span, span + step, step):
        for dy in np.arange(-span, span + step, step):
            s = score(cx + dx, cy + dy)
            if s > best[0]:
                best = (s, cx + dx, cy + dy)
    return best


def find_markers(score, xs_guess, y_top, y_bot, min_score):
    """For each expected x, scan the column for the best-scoring marker centre."""
    found = []
    for x in xs_guess:
        col = [(score(x, y), y) for y in np.arange(y_top, y_bot, 0.5)]
        s, y = max(col)
        if s < min_score:
            continue
        s, xr, yr = refine(score, x, y)
        found.append((xr, yr, s))
    return found


result = {"source": "Bending Spoons S.p.A., Q3 2026 Results, 19 Nov 2026, page 4 (image 2000x1092 px)",
          "footnote": "Estimated cost based on average API per token pricing from third-party vendors. Actual cost based "
                      "on GPU costs. Data for week 30 and week 31 unavailable as we updated our tracking capabilities",
          "panels": {}}

# Left: pull requests per contributor
x0, x1 = PANELS["prs_per_contributor"]
rows = gridlines(x0, x1)
labels = [5, 4, 3, 2, 1]
assert len(rows) == 5, rows
rows_l = rows
a, b, worst = fit_y(rows_l, labels)
dots = sorted(green_dots(x0 + 30, x1 - 20))
dots = [d for d in dots if 180 < d[1] < 880]  # drop the legend dot
xs = np.array([d[0] for d in dots])
weeks0 = np.round((xs - xs[0]) / np.median(np.diff(xs))) + 1
bx, ax = np.polyfit(weeks0, xs, 1)
weeks = np.round((xs - ax) / bx).astype(int)
assert len(set(weeks)) == len(weeks), "two dots on one week"


def trend_at(x):
    """Centre row of the black trend line in the column at x, with green dot pixels left out."""
    c = int(round(x))
    col = im[200:880, c - 1 : c + 2]
    blk = (col.mean(axis=2) < 90) & (np.ptp(col, axis=2) < 40)
    ys = np.where(blk.any(axis=1))[0]
    return None if len(ys) == 0 else 200 + float(np.median(ys))


trend = []
for w in range(1, 43):
    x = ax + bx * w
    if w == 42:
        x -= 1.5  # the line ends at the last dot's centre; read just inside it
    y = trend_at(x)
    if y is not None:
        trend.append({"week": w, "value": round(a + b * y, 3), "px": [round(x, 2), round(y, 2)]})
result["panels"]["prs_per_contributor"] = {
    "title": "Pull requests per contributor", "series": {"weekly": [
        {"week": int(w), "value": round(a + b * y, 3), "px": [round(x, 2), round(y, 2)],
         "x_off_px": round(x - (ax + bx * w), 2)} for (x, y, _), w in zip(dots, weeks)],
        "smoothed_trend": trend},
    "y_scale": {"gridline_rows": [round(r, 2) for r in rows_l], "labels": labels, "units_per_px": round(-b, 5),
                "worst_gridline_misfit": round(worst, 4), "zero_row": round(-a / b, 2)},
    "x_scale": {"week1_px": round(ax + bx, 2), "px_per_week": round(bx, 3)},
    "reading_error": round(abs(b) * 1.0, 3)}

# Right: inference cost per pull request
x0, x1 = PANELS["cost_per_pr"]
rows = gridlines(x0, x1)
labels = [8, 7, 6, 5, 4, 3, 2, 1]
assert len(rows) == 8, rows
rows_r = rows
a, b, worst = fit_y(rows_r, labels)
# Expected x per week: same spacing as the left chart, starting at the panel's first marker (week 1 sits on value 1).
y_one = (1 - a) / b
first_x = None
for x in np.arange(x0 + 20, x0 + 80, 0.5):
    if ring_score(x, y_one) > 120:
        first_x = x
        break
assert first_x is not None
_, fx, fy = refine(ring_score, first_x + 2, y_one)
guess = [fx + bx * (w - 1) for w in range(1, 43)]
est = find_markers(ring_score, guess[:29], rows_r[0] - 30, rows_r[-1] + 40, 100)
act = find_markers(disc_score, guess[31:], rows_r[0] - 30, rows_r[-1] + 60, 200)
allx = np.array([m[0] for m in est + act])
wk = np.array([1 + round((m[0] - fx) / bx) for m in est + act])
bx2, ax2 = np.polyfit(wk, allx, 1)


def pack(ms):
    out = []
    for x, y, s in ms:
        w = int(round((x - ax2) / bx2))
        out.append({"week": w, "value": round(a + b * y, 3), "px": [round(x, 2), round(y, 2)],
                    "x_off_px": round(x - (ax2 + bx2 * w), 2), "score": round(s, 1)})
    return out


result["panels"]["cost_per_pr"] = {
    "title": "Inference cost per pull request", "series": {"estimated": pack(est), "actual": pack(act)},
    "y_scale": {"gridline_rows": [round(r, 2) for r in rows_r], "labels": labels, "units_per_px": round(-b, 5),
                "worst_gridline_misfit": round(worst, 4), "zero_row": round(-a / b, 2)},
    "x_scale": {"week1_px": round(ax2 + bx2, 2), "px_per_week": round(bx2, 3)},
    "reading_error": round(abs(b) * 1.0, 3)}

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(result, indent=1))
for k, p in result["panels"].items():
    for s, v in p["series"].items():
        print(k, s, len(v), "weeks", v[0]["week"], "-", v[-1]["week"])
        print("   ", " ".join(f"{d['week']}:{d['value']:.2f}" for d in v))
    print("   y misfit", p["y_scale"]["worst_gridline_misfit"], "zero row", p["y_scale"]["zero_row"],
          "x", p["x_scale"])

# A copy of the image with a red cross on every marker read, to check by eye. It is the release's image, so it stays
# out of the repository (.gitignore); the page shows it only where it exists.
from PIL import ImageDraw  # noqa: E402

ov = Image.open(IMG).convert("RGB")
dr = ImageDraw.Draw(ov)
for p in result["panels"].values():
    for k, pts in p["series"].items():
        for d in pts:
            x, y = d["px"]
            col = (40, 90, 255) if k == "smoothed_trend" else (230, 0, 0)
            dr.line([x - 10, y, x + 10, y], fill=col, width=2)
            dr.line([x, y - 10, x, y + 10], fill=col, width=2)
(ROOT / "page/img").mkdir(parents=True, exist_ok=True)
ov.save(ROOT / "page/img/q3-p4-overlay.jpg", quality=88)
