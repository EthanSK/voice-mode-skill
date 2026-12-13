#!/usr/bin/env python3
"""Check the reusable package without invoking live audio, apps, or chat tools."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
paths = [ROOT / name for name in tracked if name]
patterns = {
    'credential': re.compile(r'(?:gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)'),
    'personal home path': re.compile(r'/U[s]ers/[^/\s]+/'),
    'Bluetooth address': re.compile(r'\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b', re.I),
}
problems = []
for path in paths:
    if not path.is_file():
        problems.append(f'Missing tracked file: {path.relative_to(ROOT)}')
        continue
    # Social preview images are tracked too; scan their readable metadata without
    # assuming every public asset is UTF-8 text.
    text = path.read_bytes().decode('utf-8', errors='replace')
    for category, pattern in patterns.items():
        matches = pattern.findall(text)
        if category == 'Bluetooth address':
            # Locally administered, synthetic test identities only.
            matches = [value for value in matches if not value.lower().startswith(('02-', '02:'))]
        if matches:
            problems.append(f'{path.relative_to(ROOT)}: {category} ({len(matches)} matches; values omitted)')
    if path.suffix == '.md':
        for target in re.findall(r'\]\(([^\s)]+)(?:\s+[^)]*)?\)', text):
            if target.startswith(('http:', 'https:', '#', '/', '../')):
                continue  # External and optional installed companion references.
            target = target.split('#', 1)[0]
            if target and not (path.parent / target).exists():
                problems.append(f'{path.relative_to(ROOT)}: missing local reference {target}')
assert not problems, '\n'.join(problems)
assert (ROOT / 'SKILL.md').read_text().startswith('---\nname: voice-mode-skill\n')
assert 'If you’re not Ethan, read [adaptation instructions](references/setup.md)' in (ROOT / 'SKILL.md').read_text()
assert not (ROOT / 'user-preferences.md').exists(), 'Private preference router must stay outside the public package'
subprocess.run([sys.executable, '-B', 'scripts/test_voice_startup.py'], cwd=ROOT, check=True)
subprocess.run(['node', '--test', 'scripts/test-voice-startup.cjs'], cwd=ROOT, check=True)
print(f'Validated {len(paths)} tracked files; no live actions performed.')
