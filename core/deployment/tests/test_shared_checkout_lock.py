import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

if sys.platform.startswith('linux'):
    import fcntl

LIB = Path(__file__).resolve().parents[1] / 'linux' / 'lib' / 'cli.sh'


@unittest.skipUnless(sys.platform.startswith('linux') and shutil.which('flock'), 'Linux flock')
class SharedCheckoutLockTest(unittest.TestCase):
    def run_cli(self, root, *args):
        return subprocess.run(
            ['bash', '-euc', '''
                source "$0"
                write_ergoms_message() { echo "$1" >&2; }
                lock_project_change "$@"
                echo allowed
            ''', str(LIB), str(root), *args],
            capture_output=True, text=True, timeout=5,
        )

    def test_conflicts_and_independent_operations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            other = root / 'other'
            other.mkdir()
            fd = os.open(root, os.O_RDONLY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                for args in [
                    ('migrate-all',), ('db-migrate',), ('client-build-remote',),
                    ('build-all',), ('install-deps',), ('python-install',), ('setup-full',),
                    ('deploy-all',), ('api', 'migrate'), ('npm', 'run', 'build'),
                    ('npm', 'install'), ('example:poetry', 'install'), ('docker-migrate',),
                ]:
                    with self.subTest(args=args):
                        result = self.run_cli(root, *args)
                        self.assertEqual(result.returncode, 75, result.stderr)
                        self.assertIn('cli_project_busy', result.stderr)
                        self.assertNotIn('allowed', result.stdout)
                for args in [('status',), ('help',), ('api', 'check'), ('npm', 'run', 'dev')]:
                    self.assertEqual(self.run_cli(root, *args).returncode, 0)
                self.assertEqual(self.run_cli(other, 'db-migrate').returncode, 0)
            finally:
                os.close(fd)
            self.assertEqual(self.run_cli(root, 'db-migrate').returncode, 0)

    def test_nested_command_shares_lock(self):
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                ['bash', '-euc', '''
                    source "$0"
                    lock_project_change "$1" setup
                    bash -euc 'source "$0"; lock_project_change "$1" client-build' "$0" "$1"
                ''', str(LIB), root],
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
