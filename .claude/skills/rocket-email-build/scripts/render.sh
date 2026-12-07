#!/bin/bash
# Render an email at desktop (800px) and mobile widths with headless Chrome.
#
#   render.sh "Folder/Email.html" [MOBILE_WIDTH] [OUT_DIR]
#
# Mobile is drawn inside an iframe because headless Chrome won't make a window narrower
# than ~500px, which would show the desktop layout. Default mobile width is 350 (the Figma
# mobile frame); try 320 to check wrapping on small phones.

set -e
FILE="$1"; MW="${2:-350}"; OUT="${3:-${TMPDIR:-/tmp}/email-renders}"
[ -f "$FILE" ] || { echo "no such file: $FILE" >&2; exit 1; }

CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
[ -x "$CHROME" ] || { echo "Chrome not found; set CHROME=/path/to/chrome" >&2; exit 1; }

mkdir -p "$OUT"
ABS="$(cd "$(dirname "$FILE")" && pwd)/$(basename "$FILE")"
URL="file://$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))' "$ABS")"
NAME="$(basename "$FILE" .html | tr ' ' '-')"
PROFILE="$OUT/.chrome-profile"

"$CHROME" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$PROFILE" \
  --window-size=800,3000 --screenshot="$OUT/$NAME-desktop.png" "$URL" >/dev/null 2>&1

HARNESS="$OUT/$NAME-mobile-harness.html"
printf '<html><body style="margin:0"><iframe src="%s" style="width:%spx;height:3000px;border:0"></iframe></body></html>' "$URL" "$MW" > "$HARNESS"
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files \
  --user-data-dir="$PROFILE" --window-size=600,3000 --screenshot="$OUT/$NAME-mobile.png" \
  "file://$HARNESS" >/dev/null 2>&1

# crop the mobile shot to the iframe width when Pillow is available
python3 - "$OUT/$NAME-mobile.png" "$MW" <<'EOF' 2>/dev/null || true
import sys
from PIL import Image
p, w = sys.argv[1], int(sys.argv[2])
im = Image.open(p); im.crop((0, 0, w, im.height)).save(p)
EOF

echo "$OUT/$NAME-desktop.png"
echo "$OUT/$NAME-mobile.png"
