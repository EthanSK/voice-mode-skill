# Website assets

Opus 5.5 designed the modern page: a black-and-white programme layout set in Archivo, with colour coming only from the images. The later singer edit and matching social card were integrated by Codex. `photos/` contains two licensed Pexels photographs; `generated/` contains the generated conductor and the stage edit with a fictional vocalist. [PHOTOGRAPHY.md](PHOTOGRAPHY.md) records credits, licences, provenance, prompts, crops and treatments. `social-card.html` composes the card from the derived singer image and the same font. `docs/assets/favicon.svg` is its own editable source.

Run `sh art/build.sh` from the repository root to rebuild the stage, conductor and seat JPEGs, the dust mask, the font subset, the 1200×630 PNG social card and the optional Three.js bundle. This needs ImageMagick, Python 3, `pyftsubset` (fontTools), Node/npm and headless Chromium; `CHROME=/path/to/binary` selects Chromium. The browser build uses a temporary profile.

`fonts/Archivo-Variable.ttf` is Archivo by Hector Gatti and Omnibus-Type (version 2.001), from [google/fonts](https://github.com/google/fonts/tree/6c70c829f09ea345d3590406693220ea35c6553f/ofl/archivo) at commit `6c70c829f09ea345d3590406693220ea35c6553f` (`ofl/archivo/Archivo[wdth,wght].ttf`), under the SIL Open Font License 1.1 in `fonts/OFL.txt`. The build keeps both variable axes (width 62–125 %, weight 100–900) and a Latin subset, written as `docs/assets/fonts/archivo.woff` with a copy of the licence beside it.

`vendor/` contains Three.js r187 / npm 0.187.0 source, obtained from the official npm package. Its MIT licence is in `docs/vendor/THREE-LICENSE.txt`. `three-exports.js` selects the classes used by the dust effect; pinned esbuild 0.28.2 produces `docs/vendor/three.stage.min.js` and its notices. Only that 534 KB subset is loaded, dynamically and only when motion is allowed and WebGL is available. Original vendor sources, the full font and the image source files are outside the published `docs/` directory.

The site has no remote runtime fonts, scripts, tracking or media requests. Three.js adds a few faint dust motes inside the hero image’s spotlight beam, beside the singer; the image alone is the complete static scene.

The build finishes with `version-assets.py`, which derives CSS, script, favicon and social-image URL versions from their content. This keeps returning browsers and share previews from mixing a new page with previously cached assets. It updates only those version fields in the HTML; the maintained source files keep their normal names.
