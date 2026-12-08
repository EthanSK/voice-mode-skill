#!/bin/sh
# Rebuild the derived hero photographs and the social card from their sources.
#   sh art/build.sh
# Sources: art/photos/opera-interior.jpg, art/photos/red-curtains.jpg (see
# art/PHOTOGRAPHY.md) and art/social-card.html.
# Needs ImageMagick (magick) and a headless Chromium. Set CHROME to its binary if the
# default below (Playwright's cached headless shell) is not present.
set -eu
cd "$(dirname "$0")/.."

# Opera interior: balcony tiers and lamps, softly blurred, with a warm bloom around its lamps.
magick art/photos/opera-interior.jpg -crop 2000x1300+0+520 +repage -resize 1800x \
  -gaussian-blur 0x5 \
  \( +clone -threshold 80% -gaussian-blur 0x22 -fill '#ffb45a' -colorize 45 \) -compose screen -composite \
  -modulate 96,118,100 -fill '#ff9a3c' -colorize 6 \
  -strip -interlace Plane -quality 80 docs/assets/hero-interior.jpg
# Red velvet: an unblurred portrait crop of the real curtain, used on both sides.
magick art/photos/red-curtains.jpg -crop 800x1500+140+30 +repage -resize 640x \
  -strip -interlace Plane -quality 84 docs/assets/hero-curtain.jpg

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

# Rebuild the optional Three.js subset from the pinned local r187 sources.
# esbuild is a build-time tool only; the page has no CDN dependency.
npm exec --yes --package=esbuild@0.28.2 -- esbuild art/three-exports.js \
  --bundle --minify --format=esm --target=es2020 --legal-comments=external \
  --outfile=docs/vendor/three.stage.min.js
