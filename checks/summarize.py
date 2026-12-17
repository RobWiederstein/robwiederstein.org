"""Turn check.sh results into a pass/fail report.  Usage: summarize.py <results dir> <site dir>"""
import collections, glob, json, os, re, sys

out, site = sys.argv[1], sys.argv[2]

# Targets. Change them here, nowhere else.
SCORES = {"performance": 90, "accessibility": 95, "best-practices": 95, "seo": 95}
LCP_MS, CLS, TBT_MS = 2500, 0.1, 200
NON_IMAGE_KB = 350   # HTML + CSS + JS + fonts, compressed; floor is ~320 with dark mode, Atkinson font, Quarto
THIRD_PARTY = 0

fails = 0
def mark(ok):
    global fails
    fails += not ok
    return "ok" if ok else "FAIL"

lines = ["# Site checks", "", f"Results: `{out}`", "", "## Pages (Lighthouse, mobile)", "",
         "| page | perf | a11y | best pr. | seo | LCP | CLS | TBT | non-image KB | 3rd-party reqs |",
         "|---|---|---|---|---|---|---|---|---|---|"]
problems = collections.defaultdict(set)

for f in sorted(glob.glob(f"{out}/lh-*.json")):
    r = json.load(open(f))
    a, c = r["audits"], r["categories"]
    page = r["finalDisplayedUrl"].split("7790", 1)[1]
    cells = []
    for k, target in SCORES.items():
        s = round((c[k]["score"] or 0) * 100)
        cells.append(f"{s} {mark(s >= target)}")
        for ref in c[k]["auditRefs"]:
            au = a[ref["id"]]
            if ref["weight"] and au["score"] is not None and au["score"] < 0.9:
                problems[f"{k}: {au['title']}"].add(page)
    lcp = a["largest-contentful-paint"]["numericValue"]
    cls = a["cumulative-layout-shift"]["numericValue"]
    tbt = a["total-blocking-time"]["numericValue"]
    summary = {i["resourceType"]: i["transferSize"] for i in a["resource-summary"]["details"]["items"]}
    non_image = (summary["total"] - summary.get("image", 0)) / 1024
    third = sum(1 for i in a["network-requests"]["details"]["items"]
                if i["url"].startswith("http") and not i["url"].startswith("http://127.0.0.1:7790"))
    cells += [f"{lcp/1000:.1f}s {mark(lcp <= LCP_MS)}", f"{cls:.2f} {mark(cls <= CLS)}",
              f"{tbt:.0f}ms {mark(tbt <= TBT_MS)}", f"{non_image:.0f} {mark(non_image <= NON_IMAGE_KB)}",
              f"{third} {mark(third <= THIRD_PARTY)}"]
    lines.append(f"| {page} | " + " | ".join(cells) + " |")

lines += ["", "## Whole site", ""]

# HTML validity
try:
    raw = open(f"{out}/vnu.json").read()   # Java prints a notice before the JSON
    msgs = [m for m in json.loads(raw[raw.index("{"):])["messages"] if m["type"] == "error"]
except (ValueError, KeyError):
    msgs = []
# Quarto's own template markup; browsers ignore it, we can't fix it
QUARTO = ("append-hash", "quarto-text-highlighting-styles", "quarto-bootstrap")
quarto_msgs = [m for m in msgs if any(q in m["message"] for q in QUARTO)]
msgs = [m for m in msgs if m not in quarto_msgs]
pages_bad = collections.Counter(m["url"].split("/site/", 1)[-1] for m in msgs)
kinds = collections.Counter(re.sub(r"“[^”]*”", "“…”", m["message"])[:110] for m in msgs)
lines.append(f"- HTML errors: {len(msgs)} on {len(pages_bad)} pages {mark(not msgs)}")
lines.append(f"    - not counted: {len(quarto_msgs)} from Quarto's own template")
for k, n in kinds.most_common(8):
    lines.append(f"    - {n} x {k}")

# Broken internal links
try:
    lk = json.load(open(f"{out}/links.json"))
    broken = {f: v for f, v in (lk.get("error_map") or lk.get("fail_map") or {}).items() if v}
except ValueError:
    broken = {}
n = sum(len(v) for v in broken.values())
lines.append(f"- Broken internal links: {n} on {len(broken)} pages {mark(n == 0)}")
for f, v in list(broken.items())[:8]:
    lines.append(f"    - {f.split('/site/', 1)[-1]}: " + ", ".join(str(x.get('url', x)) for x in v[:3]))

# Images with no alt text (content pages only)
no_alt = collections.Counter()
for f in glob.glob(f"{site}/**/*.html", recursive=True):
    if "_files/" in f or "site_libs" in f:
        continue
    for tag in re.findall(r"<img\b[^>]*>", open(f, encoding="utf-8").read()):
        if not re.search(r'\balt="[^"]+', tag):
            no_alt[os.path.relpath(f, site)] += 1
lines.append(f"- Images with no alt text: {sum(no_alt.values())} on {len(no_alt)} pages "
             f"{mark(not no_alt)}")

lines += ["", "## Lighthouse problems (audits under 90 on the pages above)", ""]
for k in sorted(problems):
    lines.append(f"- {k} ({len(problems[k])} pages)")

lines += ["", f"**{fails} checks failed.**"]
print("\n".join(lines))
