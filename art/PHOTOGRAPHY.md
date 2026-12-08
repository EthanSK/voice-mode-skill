# Photography and images

The site uses two licensed photograph sources, a generated edit of the stage photograph and a generated conductor image. None of them is labelled as, or presented as, the Royal Albert Hall or any other named venue, and no venue endorses this site.

## Photographs

Both photographs are from Pexels under the [Pexels license](https://www.pexels.com/license/), which allows free website use and editing. Attribution is optional; the site footer credits both photographers.

| Source file | Photographer | Source | Used |
| --- | --- | --- | --- |
| `art/photos/theater-stage.jpg` (2400 × 1800) | Monica Silvestre | <https://www.pexels.com/photo/people-at-theater-713149/> | Base for the singer hero composite |
| `art/photos/opera-interior.jpg` (2000 × 2667) | Sheyda Nedaii | <https://www.pexels.com/photo/elegant-empty-opera-house-interior-view-29582807/> | Empty seat rows in the What’s Next band |

## AI-generated image

`art/generated/conductor.png` (1536 × 1024, SHA-256 `6f08f6f5bec83fca6be37731915d76443c0e20c529bd9bd5db07f8ff37b96eaa`) is not a photograph. It was generated for this site with the image generation tool built into Codex on 8 December 2026. It shows an invented conductor, not a real person, performance or venue. The file is kept byte-for-byte as generated, so its embedded C2PA content credentials stay intact. Signed by OpenAI, they record it as created by `gpt-image` with the digital source type “trained algorithmic media”. The source record retains this provenance; the site omits visible image-generation captions at the owner’s request.

Prompt used:

> Use case: photoreal editorial website image. Create an original, naturally photographic close-up of an anonymous middle-aged male classical orchestra conductor in the middle of an intense performance. His face dominates the composition, visibly perspiring: real small beads and trails of sweat on forehead, temple and cheek, slightly damp swept-back hair, intense concentration. Include his raised conducting hand and a thin baton clearly enough to read immediately as conducting, with anatomically natural hands; just enough out-of-focus orchestra/music-stand context behind him. Tight landscape 3:2 framing, suitable for responsive cropping. Classic opera-house concert photography, vintage editorial / 35mm concert-film atmosphere: natural film grain, deep textured blacks, gentle highlight rolloff, restrained warm black-and-white tonality, dramatic practical stage side-light, shallow depth of field. The moment must feel candid and real, not posed. No famous or identifiable real person. No glossy golden styling, no gilded graphics, no fake plastic skin, no 3D rendering or illustration, no text, logo, watermark or border. Keep the face, sweat and baton convincingly photographic.

## Generated stage composite

`art/generated/stage-singer.png` (1448 × 1086, SHA-256 `d142c5dd55818f9f652e4ef85b5e385fc172c0a32c2f1d0050570044c1e68a59`) was made with Codex’s built-in image generation tool on 8 December 2026, using `art/photos/theater-stage.jpg` as the edit target. The fictional vocalist was added to Monica Silvestre’s licensed stage photograph; this is an edited composite, not evidence of an actual performance. The original generated PNG is retained byte-for-byte with its embedded provenance. The Pexels source photograph remains under its own license and is still credited. No metered API or FAL account was used.

Prompt used:

> Use case: precise-object-edit / photographic compositing. Edit the provided theatre-stage photograph for the Voice Mode Skill website hero. Keep the existing red velvet curtains, practical overhead white spotlight, dark left theatre wing, audience silhouettes and candid professional concert-photography aesthetic. Add ONE anonymous adult solo vocalist visibly singing live on the stage, naturally integrated at the correct physical scale and perspective, located about 46% across the frame so the performer survives a portrait-like crop of the left three quarters. The singer is the clear focal point amid the curtains, mouth open in mid-note and holding a handheld microphone, wearing restrained black formal performance clothes, expressive but natural posture. Face and upper body must be visibly lit by the warm-white stage light, with believable skin texture and anatomy; full body or knees-up behind the existing foreground audience. Classic concert-film texture, restrained color, authentic live-performance moment. Preserve the photograph's composition, lighting mood and audience; no glossy gold styling, no synthetic-looking stage, no text, branding, captions or borders. The fictional singer must not resemble an identifiable famous person. Landscape 4:3 composition, high-resolution output. This is an edit target, not just a style reference: change only what is necessary to add the singer convincingly.

## Treatment

The page loads derived files, not the originals. `sh art/build.sh` regenerates all of them with ImageMagick. The treatments are deliberately light. The edited stage keeps the photographic theatre composition; the conductor’s grain and warm monochrome are kept as generated.

**`docs/assets/stage-singer-1448.jpg`** (1448 × 1086) and **`stage-singer-800.jpg`** (800 × 600) from `stage-singer.png`

- Resize only, no crop. Black point lifted 1.5 %, saturation +5 %. Progressive JPEG, quality 80.
- CSS (`.hero__photo img`): `object-fit: cover`, anchored at the left edge and 62 % down on wide screens, so the spotlight rig and beam sit beside the title; 30 % / 55 % on phones. A short left-edge mask fades the photo into the black text column.

**`docs/assets/singer-beam.png`** (240 × 180, greyscale) from `stage-singer.png`

- The optional dust effect’s brightness map. The spotlight haze is near white, so the green channel finds it while the red curtain stays dark.
- Resize to 240 px, take the green channel, blur σ 1.5, levels 4 %–45 %, then multiply by a soft window that keeps the left 40 % and upper 56 % of the frame, confining the effect to the beam beside the vocalist rather than the face.
- `stage-lights.js` maps it through the same cover crop as the photo, so dust only appears in the real beam at every screen size.

The former `stage-2000.jpg`, `stage-1000.jpg` and `stage-beam.png` URLs remain as generated compatibility assets for browsers holding older HTML or scripts. The build derives them from the current singer image and mask; they have no separate editable source. Current pages use the native-resolution singer filenames above.

**`docs/assets/conductor-1536.jpg`** (1536 × 1024) and **`conductor-800.jpg`** (800 × 533) from `conductor.png`

- Resize only, no crop or colour change; metadata stripped. Progressive JPEG, quality 82.
- CSS (`.spread__photo`): opens “Instructions for Voice Mode”. On wider screens the whole 3:2 frame sits left of the heading and runs off the left edge of the screen, so the conductor looks and points towards the text. On phones it is full width at 4:3, cropped from the left edge only, which keeps the face, sweat, hand and baton tip.

**`docs/assets/seats-wide.jpg`** (2000 × 700) and **`seats-square.jpg`** (900 × 900) from `opera-interior.jpg`

- Crops: 2000 × 700 at +0+1967 (the full width of the empty stalls rows) and 700 × 700 at +600+1967 resized to 900 px for phones. The balconies and ceiling are cropped out.
- Brightness −4 %. Progressive JPEG, quality 78.
- CSS (`.encore`): full-bleed `object-fit: cover` behind a dark gradient that keeps the text side near black. A `<picture>` element serves the square crop below 700 px.

## Social card

`docs/assets/social-card.png` (1200 × 630) is a headless-browser screenshot of `art/social-card.html`. It uses `stage-singer-1448.jpg` on the left, positioned 44 % across / 48 % down and fading into black on the right, with the title beside it in the same Archivo font. It has no WebGL layer.
