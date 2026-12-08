# Website assets

Fable 5.2 at medium designed the photographic page and social card. `photos/` contains the two licensed Pexels source photographs; [PHOTOGRAPHY.md](PHOTOGRAPHY.md) records credits, licence links and crop settings. `social-card.html` composes the card from the same derived photographs and page CSS. `docs/assets/favicon.svg` is its own editable source.

Run `sh art/build.sh` from the repository root to rebuild the two hero JPEGs, 1200×630 PNG social card and optional Three.js bundle. This needs ImageMagick, Node/npm and headless Chromium; `CHROME=/path/to/binary` selects Chromium. The browser build uses a temporary profile.

`vendor/` contains Three.js r187 / npm 0.187.0 source, obtained from the official npm package. Its MIT licence is in `docs/vendor/THREE-LICENSE.txt`. `three-exports.js` selects the classes used by the stage lights; pinned esbuild 0.28.2 produces `docs/vendor/three.stage.min.js` and its notices. Only that 534 KB subset is loaded, dynamically and only when motion is allowed and WebGL is available. Original vendor sources and photographic source files are outside the published `docs/` directory.

The site has no remote runtime fonts, scripts, tracking or media requests. Three.js adds slow light and dust accents behind content; the two photographs form the complete static scene.
