from __future__ import annotations

import io
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

import _bootstrap  # noqa: F401

from lifecycle.host.privilege import (  # noqa: E402
    CLIENT_BUILD_ARTIFACT_RELATIVE,
    RUNTIME_ARTIFACT_RELATIVE,
    drop_to_project_owner,
    project_owner_ids,
    restore_project_ownership,
)


class RuntimeArtifactOwnershipTests(unittest.TestCase):
    def test_client_build_and_logs_are_in_restore_lists(self) -> None:
        for relative in (
            'core/client/dist',
            'virtual_env/client-remotes',
            'virtual_env/cache',
            'logs',
        ):
            self.assertIn(relative, RUNTIME_ARTIFACT_RELATIVE)
            self.assertIn(relative, CLIENT_BUILD_ARTIFACT_RELATIVE)

    def test_restore_is_noop_when_owner_matches(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            logs = root / 'logs'
            logs.mkdir()
            (logs / 'api.log').write_text('ok', encoding='utf-8')
            self.assertTrue(restore_project_ownership(root, logs))
            uid, _gid = project_owner_ids(root)
            self.assertEqual((logs / 'api.log').stat().st_uid, uid)

    @unittest.skipUnless(os.name == 'posix', 'Unix permissions')
    def test_chown_race_requires_rechecking_the_actual_owner(self) -> None:
        module = 'lifecycle.host.privilege'
        for still_foreign in (False, True):
            with self.subTest(still_foreign=still_foreign), tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                output = io.StringIO()
                with (
                    patch(f'{module}.project_owner_ids', return_value=(1000, 1000)),
                    patch(f'{module}.is_root', return_value=False),
                    patch(f'{module}.shutil.which', return_value='/usr/bin/sudo'),
                    patch(f'{module}._tree_has_foreign_owner', side_effect=[True, still_foreign]),
                    patch(f'{module}.subprocess.run', return_value=subprocess.CompletedProcess(
                        [], 1, stderr='chown: missing temporary file',
                    )),
                    redirect_stderr(output),
                ):
                    self.assertEqual(restore_project_ownership(root, root), not still_foreign)
                self.assertEqual(bool(output.getvalue()), still_foreign)

    def test_drop_is_noop_when_not_root(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            self.assertFalse(drop_to_project_owner(Path(raw)))


if __name__ == '__main__':
    unittest.main()
