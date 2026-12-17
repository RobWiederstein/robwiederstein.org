"""Shrink post images: resize to 1400 px wide, convert to WebP, rasterize huge SVG charts.

Dry run (default): builds every candidate in a work folder and reports real before/after sizes.
    python3 R/optimize_images.py            # dry run, report only
    python3 R/optimize_images.py --apply    # copy smaller files in, update index.qmd references
Originals live in the old Hugo repo and in git history.
"""
import glob, os, re, shutil, subprocess, sys

MAX_W = 1400          # 2x a ~700 px column
MIN_BYTES = 50_000    # leave small files alone
SVG_LIMIT = 300_000   # bigger SVGs are point clouds; draw them as pictures
WORK = "/tmp/imgopt"
EXTS = (".png", ".jpg", ".jpeg", ".gif", ".svg")
apply = "--apply" in sys.argv


def width(path):
    out = subprocess.run(["identify", "-format", "%w ", path], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else 0


def convert(src, dst):
    ext = os.path.splitext(src)[1].lower()
    resize = ["-resize", f"{MAX_W}x>"]
    if ext == ".svg":
        cmd = ["convert", "-density", "200", "-background", "white", src, "-flatten", *resize, "-quality", "82", dst]
    elif ext == ".gif":
        cmd = ["convert", src, "-coalesce", *resize, "-quality", "75", dst]
    elif ext == ".png":
        cmd = ["convert", src + "[0]", *resize, "-define", "webp:lossless=true", "-define", "webp:method=6", dst]
    else:
        cmd = ["convert", src + "[0]", "-auto-orient", *resize, "-strip", "-quality", "80", dst]
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    if ext == ".png" and os.path.getsize(dst) > os.path.getsize(src) * 0.7:
        # lossless did little: probably a photo or dense chart saved as PNG
        lossy = dst + ".lossy.webp"
        subprocess.run(["convert", src + "[0]", *resize, "-quality", "85", lossy], check=True, capture_output=True)
        if os.path.getsize(lossy) < os.path.getsize(dst):
            os.replace(lossy, dst)
        else:
            os.remove(lossy)


changes, unused, kept = [], [], 0
for post in sorted(glob.glob("posts/*/")):
    texts = "".join(open(f, encoding="utf-8", errors="ignore").read()
                    for f in glob.glob(post + "**/*.*", recursive=True)
                    if f.endswith((".qmd", ".html")) and "_libs/" not in f)
    for f in sorted(glob.glob(post + "**/*", recursive=True)):
        if not f.lower().endswith(EXTS) or "_libs/" in f or "/libs/" in f:
            continue
        rel = f[len(post):]
        if os.path.basename(rel) not in texts:
            unused.append(f); continue
        size = os.path.getsize(f)
        ext = os.path.splitext(f)[1].lower()
        if size < MIN_BYTES or (ext == ".svg" and size < SVG_LIMIT):
            kept += 1; continue
        dst = os.path.join(WORK, os.path.splitext(f)[0] + ".webp")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            if not os.path.exists(dst):
                convert(f, dst)
        except Exception as e:
            print("FAILED", f, e); continue
        new = os.path.getsize(dst)
        w = "vector" if ext == ".svg" else width(f + "[0]")
        changes.append((size, new, w, f, dst, new < size * 0.9))

do = [c for c in changes if c[5]]
before = sum(c[0] for c in do); after = sum(c[1] for c in do)
print(f"# Image optimization {'(APPLIED)' if apply else '(dry run)'}\n")
print(f"- Converted to WebP: {len(do)} files, {before/1e6:.1f} MB -> {after/1e6:.1f} MB")
print(f"- Tried but kept (WebP not 10% smaller): {len(changes) - len(do)}")
print(f"- Left alone (small, or small SVG): {kept}")
print(f"- Not used by any post: {len(unused)} files, {sum(map(os.path.getsize, unused))/1e6:.1f} MB\n")
print("| before | after | width | file |\n|---|---|---|---|")
for size, new, w, f, dst, ok in sorted(do, reverse=True):
    print(f"| {size/1e3:,.0f} KB | {new/1e3:,.0f} KB | {w} | {f[6:]} |")
print("\n## Not used by any post\n")
for f in unused:
    print(f"- {f[6:]} ({os.path.getsize(f)/1e3:,.0f} KB)")

if apply:
    for size, new, w, f, dst, ok in do:
        post = re.match(r"posts/[^/]+/", f).group(0)
        rel, new_rel = f[len(post):], os.path.splitext(f[len(post):])[0] + ".webp"
        shutil.copy(dst, post + new_rel)
        qmd = post + "index.qmd"
        s = open(qmd, encoding="utf-8").read()
        # social cards keep the original file (some sites reject WebP)
        og = re.search(r"^open-graph:\n  image: (\S+)\n", s, re.M)
        keep_original = og and og.group(1) == rel
        body = s.replace(og.group(0), "\0OG\0") if og else s
        body = re.sub(r"(?<![\w-])" + re.escape(rel) + r"(?![\w-])", new_rel, body)
        s = body.replace("\0OG\0", og.group(0)) if og else body
        open(qmd, "w", encoding="utf-8").write(s)
        if not keep_original:
            os.remove(f)
    for f in unused:
        os.remove(f)
