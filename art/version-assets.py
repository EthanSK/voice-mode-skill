#!/usr/bin/env python3
"""Version HTML asset references from their bytes, without a runtime service."""
from pathlib import Path
import hashlib
import re

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / 'docs'
ASSETS = ('styles.css', 'site.js', 'stage-lights.js',
          'assets/favicon.svg', 'assets/social-card.png')

for page in ('index.html', '404.html'):
    path = DOCS / page
    text = path.read_text()
    for asset in ASSETS:
        version = hashlib.sha256((DOCS / asset).read_bytes()).hexdigest()[:12]
        pattern = re.escape(asset) + r'(?:\?v=[0-9a-f]+)?(?=")'
        text = re.sub(pattern, lambda _: f'{asset}?v={version}', text)
    path.write_text(text)
