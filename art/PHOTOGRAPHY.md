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

`art/generated/stage-singer.png` (1448 × 1086, SHA-256 `0b6d07f66eeb0210bb368a5cb35bc3792709d59eb7e3cb5532b7b847c652d15a`) was made with Codex’s built-in image generation tool on 8 December 2026. The initial stage edit used `art/photos/theater-stage.jpg`; the final edit replaced the anonymous vocalist with a depiction of Ethan, at his explicit request, using his existing portrait as the likeness reference. This is an imagined performance, not a photograph of an actual event. The reference portrait itself is not included in this repository. The original generated PNG is retained byte-for-byte with its embedded provenance. Monica Silvestre’s underlying Pexels photograph remains under its own license and is still credited. No metered API or FAL account was used.

Final edit prompt used:

> Use case: identity-preserving photographic edit. Image 1 is the EDIT TARGET: the current singer on a red-curtain theatre stage. Image 2 is the LIKENESS REFERENCE: Ethan, the user, who explicitly asked to replace the singer with himself. Replace ONLY the female singer with Ethan as a naturally proportioned adult male solo singer, keeping the same approximate stage position, performer size, microphone gesture and expressive live singing moment. Preserve Ethan's recognizable face from image 2: short dark curly hair, natural dark eyebrows, brown eyes, face shape, nose, short beard and moustache. Adapt his expression into singing mid-note with a naturally open mouth; do not simply paste the smiling cutout. Dress him in understated black performance clothes, a black shirt and trousers, with realistic anatomy and natural posture. Relight his likeness convincingly to the existing warm-white stage light. Keep all other scene elements as closely as possible: red velvet curtains, spotlight and haze, dark left wing, drummer, audience silhouettes, classic photographic texture and 4:3 framing. The result must look like coherent professional concert photography with real skin texture, not a face sticker, cartoon, glossy render or waxy retouch. Do not change the theatre composition or add any text, logos or captions. Preserve the spotlight area to the left of the singer for the site's subtle dust effect. High-resolution landscape 4:3 image.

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
