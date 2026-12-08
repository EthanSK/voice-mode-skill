# Photography

All photographs are from Pexels under the [Pexels license](https://www.pexels.com/license/), which allows free website use and editing. Attribution is optional; the site footer credits the two photographers whose photos are shown.

None of these photographs is labelled as, or presented as, the Royal Albert Hall or any other named venue, and no venue endorses this site.

| Source file | Photographer | Source | Used |
| --- | --- | --- | --- |
| `art/photos/red-curtains.jpg` | Stephen Leonardi | <https://www.pexels.com/photo/red-theater-curtain-drapes-on-stage-35962860/> | Yes: hero curtains and social card |
| `art/photos/opera-interior.jpg` | Sheyda Nedaii | <https://www.pexels.com/photo/elegant-empty-opera-house-interior-view-29582807/> | Yes: hero background and social card |

## Treatment

The page loads two derived files, not the originals. `sh art/build.sh` regenerates both with ImageMagick.

**`docs/assets/hero-curtain.jpg`** (640 × 1200) from `red-curtains.jpg`

- Crop: 800 × 1500 at +140+30, the brighter left-centre folds, top of the drape to just above the hem.
- Resize to 640 px wide. No blur, no colour change: the velvet stays as photographed.
- CSS (`.stage__curtain`): shown as a full-height panel on each side of the hero, `background-size: cover`, anchored to the top. The right panel is the same crop mirrored. Dark gradients shade the wall edge, the inner edge and the bottom, where it fades into the page.

**`docs/assets/hero-interior.jpg`** (1800 × 1170) from `opera-interior.jpg`

- Crop: 2000 × 1300 at +0+520, the side box with its swags and the three balcony tiers with their lamps. The ceiling and the stalls seats are cropped out.
- Resize to 1800 px wide, Gaussian blur σ 5.
- Bloom: pixels above 80 % brightness are blurred (σ 22), tinted amber and screened back over the photo, so the real balcony lamps glow like out-of-focus lights.
- Tone: saturation +18 %, brightness −4 %, 6 % amber colourise.
- CSS (`.stage__hall`, `.stage__light`): `background-size: cover`, positioned at 42 % vertically. Over it sit a warm radial light from the top, a dark radial shade behind the text, and a fade to the page colour at the bottom.

## Social card

`docs/assets/social-card.png` (1200 × 630) is a headless-browser screenshot of `art/social-card.html`, which reuses the same two derived photos and the site's stage CSS. It has no WebGL layer.
