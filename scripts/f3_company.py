"""What the Q3 2026 release says about Bending Spoons itself: revenue, how much of its growth is bought, the businesses it
names, and the debt that pays for them. For the page's opening, so a reader who doesn't know the company can follow.

Reads:  sources/raw/q3_release.txt     (pdftotext -layout of the release)
Writes: results/f3_company.json

Every sentence is taken from the release word for word; the script fails if one isn't found.

    python scripts/f3_company.py
"""

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
raw = (ROOT / "sources/raw/q3_release.txt").read_text()


def flat(s):
    s = re.sub(r"(\w)-\n\s*(\w)", r"\1-\2", s)
    s = re.sub(r"Bending Spoons S\.p\.A\. \| Q3 2026 Results \| Page \d+", " ", s)
    return re.sub(r"\s+", " ", s).replace("’", "'").strip()


T = flat(raw)


def q(text):
    assert flat(text) in T, text[:80]
    return text


def table_row(label):
    """Q3 2025 and Q3 2026 values (thousands of dollars) from the operating results table."""
    m = re.search(re.escape(label) + r"\s+\$\s+([\d,]+)\s+\$\s+([\d,]+)", raw)
    return [int(m.group(1).replace(",", "")) * 1000, int(m.group(2).replace(",", "")) * 1000]


rev = table_row("Revenue")
names = ["Airtable", "AOL", "Eventbrite", "Harvest", "MileIQ", "Tractive", "Vimeo", "WeTransfer", "Remini",
         "Brightcove", "komoot", "Miro", "Mailchimp"]
# Sentences of the release up to its forward-looking statements, split at full stops followed by a capital letter.
body = T[: T.rindex("Forward-looking statements")]  # the section heading, not footnote 3's mention of it
sentences = re.split(r"(?<=[.])\s+(?=[A-Z])", body)
# "Highlights of our progress with recent acquisitions" is a list of bullets that each open with the business's name
# ("AOL. We substantially completed ..."); keep each bullet whole, and drop the bare "AOL." the splitter leaves.
bullets = {m.group(1): q(flat(m.group(1) + ". " + m.group(2))) for m in re.finditer(
    r"\n\s{2,}(AOL|Eventbrite|Tractive|Vimeo)\. (.*?)(?=\n\s{2,}[A-Z][a-z]+\. |\n\s*\n)", raw, re.S)}
assert len(bullets) == 4, bullets.keys()
mentions = {}
for n in names:
    hits = [bullets[n]] if n in bullets else []
    for s in sentences:
        if re.search(r"(^|: )" + re.escape(n) + r"\.$", s) or (n in bullets and flat(s) in bullets[n]):
            continue
        if re.search(r"\b" + re.escape(n) + r"\b", s) and s not in hits and len(s) < 700:
            hits.append(q(s.strip()))
    mentions[n] = hits

out = {
    "source": "Bending Spoons S.p.A., Q3 2026 Results, 19 Nov 2026",
    "revenue_q3": {"2025": rev[0], "2026": rev[1], "change_pct": round(100 * (rev[1] / rev[0] - 1))},
    "quotes": {
        "growth": q("Revenue grew by $434 million, or 125%, from Q3 2025 to Q3 2026, primarily driven by acquisitions."),
        "acquired": q("The businesses acquired from the start of Q3 2025 until the end of Q3 2026 are Airtable, AOL, "
                      "Eventbrite, Harvest, MileIQ, Tractive, and Vimeo."),
        "organic": q("Organic revenue growth⁴ was 3% in Q3 2026, with Tractive and WeTransfer making the largest "
                     "contributions."),
        "separation": q("The increase in operating expenses primarily reflects personnel costs associated with the ongoing "
                        "operation of newly acquired businesses, and separation packages offered to team members in "
                        "connection with the reorganizations of Airtable, AOL, Tractive, and Vimeo."),
        "net_debt": q("At the end of Q3 2026, net debt totaled $4.00 billion, and leverage ratio was 2.1×."),
        "ipo": q("During the quarter, net debt decreased by $187 million, primarily reflecting the $1.09 billion aggregate "
                 "net proceeds from our initial public offering and $261 million of net cash from operating activities, "
                 "partially offset by $1.21 billion of net cash paid for acquisitions."),
        "forecast": q("Revenue of $3.07 billion to $3.09 billion, implying year-over-year organic growth of 4% at the "
                      "midpoint"),
        "mailchimp": q("We entered into an agreement to acquire Mailchimp from Intuit for an enterprise value of $3.68 "
                       "billion."),
        "miro": q("The acquisition closed on October 26, 2026."),
        "airtable": q("On September 4, 2026, we completed the acquisition of Airtable for an enterprise value of $1.29 "
                      "billion."),
        "listing": q("Bending Spoons S.p.A. (Nasdaq: BSP) today announced its results for Q3 2026."),
        "hq": q("Milan, Italy | November 19, 2026"),
    },
    "mentions": mentions,
}
(ROOT / "results/f3_company.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(out["revenue_q3"])
for n, h in mentions.items():
    print(f"{n:11s} {len(h)}  {h[0][:100] if h else '-'}")
