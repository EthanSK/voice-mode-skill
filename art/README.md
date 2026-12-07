# Website artwork

The original theatre artwork and social card are maintained here. Run `sh art/build.sh` from the repository to regenerate the SVG assets and the 1200×630 PNG. The script needs Python 3, headless Chromium (`CHROME=/path/to/binary` can select it), and optionally ImageMagick for PNG metadata stripping. It uses a disposable browser profile.

`build_art.py` is the editable SVG source. `social-card.html` is the editable social composition and reuses the website’s styles and SVGs. The generated files in `docs/assets/` are the published outputs.
