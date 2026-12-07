#!/bin/sh
# Rebuild all artwork and the social card from their editable sources.
#   sh art/build.sh
# Needs python3 and a headless Chromium. Set CHROME to its binary if the
# default below (Playwright's cached headless shell) is not present.
set -eu
cd "$(dirname "$0")/.."

python3 art/build_art.py

CHROME="${CHROME:-$(ls -d "$HOME"/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell 2>/dev/null | tail -1)}"
if [ -z "$CHROME" ] || [ ! -x "$CHROME" ]; then
  echo "No headless Chromium found. Set CHROME=/path/to/binary and rerun." >&2
  exit 1
fi

PROFILE="$(mktemp -d /tmp/vms-card-profile.XXXXXX)"
"$CHROME" --headless --disable-gpu --hide-scrollbars --no-first-run \
  --user-data-dir="$PROFILE" --force-device-scale-factor=1 \
  --window-size=1200,630 --virtual-time-budget=3000 \
  --screenshot="$PWD/docs/assets/social-card.png" \
  "file://$PWD/art/social-card.html" >/dev/null 2>&1
rm -rf "$PROFILE"

# Flatten to opaque 8-bit RGB and strip metadata.
if command -v magick >/dev/null 2>&1; then
  magick docs/assets/social-card.png -alpha off -strip -define png:compression-level=9 docs/assets/social-card.png
fi
echo "wrote docs/assets/social-card.png"
