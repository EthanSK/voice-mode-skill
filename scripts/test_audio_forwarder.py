"""Exercise the legacy entry point with inert sibling fixtures, never live audio."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).with_name('switch-output.py')

class ForwarderTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.skills = Path(self.temporary.name)
        self.shim = self.skills / 'voice-mode-skill/scripts/switch-output.py'
        self.shim.parent.mkdir(parents=True)
        shutil.copyfile(SOURCE, self.shim)

    def test_missing_optional_owner_fails_without_action(self):
        result = subprocess.run([sys.executable, str(self.shim), 'kitchen'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('not installed; no audio action attempted', result.stdout)

    def test_arguments_and_exit_status_reach_single_owner(self):
        owner = self.skills / 'switch-audio-output/scripts/switch-output.py'
        owner.parent.mkdir(parents=True)
        owner.write_text('import sys\nprint(repr(sys.argv[1:]))\nraise SystemExit(7)\n')
        result = subprocess.run([sys.executable, str(self.shim), 'Kitchen Speaker', '--dry-run'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 7)
        self.assertEqual(result.stdout.strip(), "['Kitchen Speaker', '--dry-run']")

if __name__ == '__main__':
    unittest.main()
