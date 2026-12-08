#!/bin/sh
# Rebuild every derived website asset from its source.
#   sh art/build.sh
# Sources: art/photos/*.jpg and art/generated/*.png (see
# art/PHOTOGRAPHY.md), art/fonts/ (Archivo, OFL), art/social-card.html and
# art/three-exports.js.
# Needs ImageMagick (magick), pyftsubset (fontTools), Node/npm and a headless
# Chromium. Set CHROME to its binary if the default below (Playwright's cached
# headless shell) is not present.
set -eu
cd "$(dirname "$0")/.."
A=docs/assets

# Stage composite: the licensed theatre photograph with an added vocalist.
# Keep the same light grade and never upscale the generated source.
for W in 1448 800; do
  magick art/generated/stage-singer.png -resize "${W}x" \
    -level 1.5%,100% -modulate 100,105,100 \
    -strip -interlace Plane -quality 80 "$A/stage-singer-$W.jpg"
done

# Keep previous image URLs valid for browsers holding the older HTML. These
# compatibility sizes derive from the same current hero; new pages use above.
for W in 2000 1000; do
  magick "$A/stage-singer-1448.jpg" -resize "${W}x" \
    -strip -interlace Plane -quality 80 "$A/stage-$W.jpg"
done

# Conductor: an AI-generated image (art/generated/, see art/PHOTOGRAPHY.md).
# Resize and compress only; its grain and warm monochrome are kept as made.
for W in 1536 800; do
  magick art/generated/conductor.png -resize "${W}x" \
    -strip -interlace Plane -quality 82 "$A/conductor-$W.jpg"
done

# Beam mask for the optional dust effect: the spotlight haze is near white,
# so the green channel finds it while the red curtain stays dark. A soft
# window keeps it to the open air where the real beam is.
magick art/generated/stage-singer.png -resize 240x -channel G -separate +channel \
  -blur 0x1.5 -level 4%,45% \
  -fx "u*min(1,max(0,(0.4-i/w)/0.12))*min(1,max(0,(0.56-j/h)/0.14))" \
  -strip -depth 8 "$A/singer-beam.png"
cp "$A/singer-beam.png" "$A/stage-beam.png"

# Empty seat rows for the What's Next band: wide for desktop, square for phones.
magick art/photos/opera-interior.jpg -crop 2000x700+0+1967 +repage \
  -modulate 96,100,100 -strip -interlace Plane -quality 78 "$A/seats-wide.jpg"
magick art/photos/opera-interior.jpg -crop 700x700+600+1967 +repage -resize 900x \
  -modulate 96,100,100 -strip -interlace Plane -quality 78 "$A/seats-square.jpg"

# Archivo variable font (width and weight axes), Latin subset as WOFF.
pyftsubset art/fonts/Archivo-Variable.ttf \
  --unicodes="U+0020-007E,U+00A0-00FF,U+2010-2015,U+2018-201F,U+2026,U+2190-2197,U+2212" \
  --layout-features='kern,liga,calt,case,tnum' --name-IDs='*' \
  --flavor=woff --output-file="$A/fonts/archivo.woff"
cp art/fonts/OFL.txt "$A/fonts/OFL.txt"

# Social card: a headless-browser screenshot of art/social-card.html.
CHROME="${CHROME:-$(ls -d "$HOME"/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell 2>/dev/null | tail -1)}"
if [ -z "$CHROME" ] || [ ! -x "$CHROME" ]; then
  echo "No headless Chromium found. Set CHROME=/path/to/binary and rerun." >&2
  exit 1
fi
PROFILE="$(mktemp -d /tmp/vms-card-profile.XXXXXX)"
"$CHROME" --headless --disable-gpu --hide-scrollbars --no-first-run \
  --user-data-dir="$PROFILE" --force-device-scale-factor=1 \
  --allow-file-access-from-files \
  --window-size=1200,630 --virtual-time-budget=4000 \
  --screenshot="$PWD/$A/social-card.png" \
  "file://$PWD/art/social-card.html" >/dev/null 2>&1
rm -rf "$PROFILE"
# Flatten to opaque 8-bit RGB and strip metadata.
magick "$A/social-card.png" -alpha off -strip -define png:compression-level=9 "$A/social-card.png"
echo "wrote $A/social-card.png"

# Rebuild the optional Three.js subset from the pinned local r187 sources.
# esbuild is a build-time tool only; the page has no CDN dependency.
npm exec --yes --package=esbuild@0.28.2 -- esbuild art/three-exports.js \
  --bundle --minify --format=esm --target=es2020 --legal-comments=external \
  --outfile=docs/vendor/three.stage.min.js

# Returning visitors must load the styles, scripts and preview for this build.
python3 art/version-assets.py
