#!/usr/bin/env python3
"""Version HTML asset references from their bytes, without a runtime service."""
from pathlib import Path
import hashlib
import re

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / 'docs'
ASSETS = ('styles.css', 'site.js', 'stage-lights.js',
          'assets/favicon.svg', 'assets/social-card.png',
          'assets/stage-singer-1448.jpg', 'assets/stage-singer-800.jpg')

# Version the image-dependent mask before hashing the script that loads it.
script = DOCS / 'stage-lights.js'
mask = 'assets/singer-beam.png'
version = hashlib.sha256((DOCS / mask).read_bytes()).hexdigest()[:12]
text = re.sub(re.escape(mask) + r'''(?:\?v=[0-9a-f]+)?(?=['"])''',
              lambda _: f'{mask}?v={version}', script.read_text())
script.write_text(text)

for page in ('index.html', '404.html'):
    path = DOCS / page
    text = path.read_text()
    for asset in ASSETS:
        version = hashlib.sha256((DOCS / asset).read_bytes()).hexdigest()[:12]
        # A srcset URL ends with whitespace before its width descriptor.
        pattern = re.escape(asset) + r'(?:\?v=[0-9a-f]+)?(?=["\s])'
        text = re.sub(pattern, lambda _: f'{asset}?v={version}', text)
    path.write_text(text)
