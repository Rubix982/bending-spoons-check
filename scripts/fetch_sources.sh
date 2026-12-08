#!/bin/sh
# Gets the files the checks read that belong to others, into sources/raw:
#   - Bending Spoons' Q3 2026 results release (19 Nov 2026), from the company's site. The same release is filed with
#     the SEC as exhibit 99.1 to a Form 6-K, but sec.gov refuses clients that don't send an email address, so the
#     company's copy is used.
#   - Lyceum's homepage, for what the post's author sells.
# Then makes what the scripts read: the release's text (pdftotext -layout) and its page-4 chart image (pdfimages).
# The repository keeps only SHA-256 fingerprints of the downloads (sources/raw/SHA256SUMS, taken 8 Dec 2026).
# Needs curl and poppler (pdftotext, pdfimages). It won't overwrite copies that are already there.
#
#     sh scripts/fetch_sources.sh
set -eu
cd "$(dirname "$0")/../sources/raw"
UA="claim-check-script/1.0"
mkdir -p lyceum images
get() { [ -e "$1" ] || curl -fsSL -A "$UA" -o "$1" "$2"; }
get bendingspoons_q3_release.pdf https://bendingspoons.com/documents/financials/2026/bsp_ex99-1-20261119-210314.pdf
get lyceum/home.html https://lyceum.technology/
[ -e q3_release.txt ] || pdftotext -layout bendingspoons_q3_release.pdf q3_release.txt
[ -e images/q3_p4-000.jpg ] || pdfimages -j -f 4 -l 4 bendingspoons_q3_release.pdf images/q3_p4
if [ -e SHA256SUMS ]; then
  shasum -a 256 -c SHA256SUMS || echo "some files differ from the 8 Dec 2026 copies: the source changed since"
else
  shasum -a 256 bendingspoons_q3_release.pdf images/q3_p4-000.jpg lyceum/home.html > SHA256SUMS
  date -u +%Y-%m-%dT%H:%M:%SZ > fetched_at.txt
fi
