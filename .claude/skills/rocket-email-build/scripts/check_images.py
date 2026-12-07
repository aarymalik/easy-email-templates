#!/usr/bin/env python3
"""Check hosted images before using them in an email.

For each image prints: pixel size, the colour just inside the top edge (the "baked-in" card
background for icons) and whether the corner is transparent. Also writes a contact sheet PNG
so candidates can be compared by eye.

Usage:
  check_images.py URL [URL ...]          # images the user just sent
  check_images.py --repo-icons [ROOT]    # every small icon already used in the repo
  options: --out DIR (default: a new temp dir)

Needs Pillow (python3 -m pip install --user pillow).
"""
import argparse
import os
import re
import sys
import tempfile
import urllib.request

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("Pillow is missing: python3 -m pip install --user pillow")

ICON_RE = re.compile(
    r'(https://framerusercontent\.com/images/[A-Za-z0-9]+\.png)(\?width=\d+&(?:amp;)?height=\d+)?"'
    r'\s+width="(?:24|30|32|40)"\s+height="(?:24|30|32|40)"'
)


def repo_icon_urls(root):
    urls = set()
    for dirpath, _, files in os.walk(root):
        if "/.git" in dirpath:
            continue
        for f in files:
            if f.endswith(".html"):
                with open(os.path.join(dirpath, f), encoding="utf-8", errors="ignore") as fh:
                    for m in ICON_RE.finditer(fh.read()):
                        urls.add(m.group(1))
    return sorted(urls)


def fetch(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "email-template-check"})
    with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as fh:
        fh.write(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--repo-icons", nargs="?", const=".", metavar="ROOT")
    ap.add_argument("--out")
    a = ap.parse_args()

    urls = list(a.urls)
    if a.repo_icons:
        urls += repo_icon_urls(a.repo_icons)
    if not urls:
        ap.error("give image URLs or --repo-icons")

    out = a.out or tempfile.mkdtemp(prefix="email-images-")
    os.makedirs(out, exist_ok=True)
    rows = []
    for i, url in enumerate(urls, 1):
        path = os.path.join(out, "%02d.png" % i)
        try:
            fetch(url.split("?")[0], path)
            im = Image.open(path).convert("RGBA")
            w, h = im.size
            r, g, b, _ = im.getpixel((w // 2, min(2, h - 1)))
            corner = "transparent" if im.getpixel((0, 0))[3] == 0 else "opaque"
            print("%02d  %4dx%-4d  bg #%02X%02X%02X  corner %-11s  %s" % (i, w, h, r, g, b, corner, url))
            rows.append((i, im))
        except Exception as e:  # keep going; one bad URL shouldn't stop the check
            print("%02d  ERROR %s  %s" % (i, e, url))

    cols, cell = 10, 90
    sheet = Image.new("RGB", (cols * cell, ((len(rows) + cols - 1) // cols) * cell or cell), "white")
    d = ImageDraw.Draw(sheet)
    for k, (i, im) in enumerate(rows):
        t = im.copy()
        t.thumbnail((64, 64))
        bg = Image.new("RGBA", t.size, (255, 0, 255, 255))  # magenta shows transparency
        bg.alpha_composite(t)
        x, y = (k % cols) * cell, (k // cols) * cell
        sheet.paste(bg.convert("RGB"), (x + 13, y + 4))
        d.text((x + 35, y + 74), "%02d" % i, fill="black")
    sheet_path = os.path.join(out, "sheet.png")
    sheet.save(sheet_path)
    print("contact sheet: " + sheet_path)


if __name__ == "__main__":
    main()
