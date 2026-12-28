from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import tarfile
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import _bootstrap  # noqa: F401
import backup_database
from backup_snapshot import backup_lock, check_section, section_info, staging_directory
from db_backup_common import BackupError, dump_postgres, latest_snapshot_dir, read_manifest
from media_backup import archive_media, restore_media
from media_snapshot import check_media_tree
from project_layout import backups_dir


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.base = backups_dir(self.root)
        self.first = self.base / '2026-01-01_030000'
        self.first.mkdir(parents=True)
        (self.first / 'manifest.json').write_text('{"sections":[]}')
        self.src = self.root / 'media' / 'a'
        self.src.parent.mkdir()
        self.src.write_bytes(b'original')
        self.enterContext(patch('media_backup.resolve_media_dir', return_value=self.src.parent))
        self.enterContext(patch('backup_database.load_sql_sections', return_value=[
            dict(alias='default', name='db', engine='postgresql'),
        ]))
        self.enterContext(patch('backup_database.backup_keep_limit', return_value=1))
        self.enterContext(patch('backup_database.snapshot_stamp', return_value='2026-01-02_030000'))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.errors = self.enterContext(redirect_stderr(io.StringIO()))

    def backup(self, error=None, **kwargs):
        def dump(root, section, dest, **kw):
            dest.write_bytes(b'dump')
            if error:
                raise error
        with patch('backup_database.dump_section', side_effect=dump):
            return backup_database.run_backup(self.root, only_alias=None, **kwargs)

    def test_timeout_and_tool_failure_discard_only_current_stage(self):
        for exc in (subprocess.TimeoutExpired(['tool', 'secret'], 5), BackupError('failed'),
                    OSError('disk full')):
            self.assertEqual(self.backup(exc), 1)
            self.assertEqual(latest_snapshot_dir(self.root), self.first)
            self.assertEqual([p for p in self.base.iterdir() if p.is_dir()], [self.first])
        self.assertNotIn('secret', self.errors.getvalue())

    def test_media_and_manifest_failures_discard_dump(self):
        for key in ('archive_media', 'write_manifest'):
            with patch(f'backup_database.{key}', side_effect=OSError('full')):
                self.assertEqual(self.backup(), 1)
                self.assertEqual([p for p in self.base.iterdir() if p.is_dir()], [self.first])

    def test_exclusion_and_recovery_after_hard_stop(self):
        partial = self.base / ('.db-backup-' + 'f' * 32 + '.partial')
        partial.mkdir()
        unrelated = self.base / 'manual-recovery'
        unrelated.mkdir()
        with backup_lock(self.root):
            self.assertEqual(self.backup(), 1)
            self.assertTrue(partial.exists())
        self.assertEqual(self.backup(no_prune=True), 0)
        self.assertFalse(partial.exists())
        self.assertTrue(unrelated.exists())
        self.assertTrue(self.first.exists())
        new = latest_snapshot_dir(self.root)
        check_section(new, read_manifest(new)['sections'][0])
        (new / 'default.dump').write_bytes(b'bad')
        with self.assertRaises(BackupError):
            check_section(new, read_manifest(new)['sections'][0])

    def test_partial_never_visible_and_collision_keeps_original(self):
        with staging_directory(self.base, '2026-01-02_030000') as stage:
            (stage / 'manifest.json').write_text('{"sections":[]}')
            self.assertEqual(latest_snapshot_dir(self.root), self.first)
        with self.assertRaises(FileExistsError):
            with staging_directory(self.base, self.first.name):
                self.fail()

    def test_content_reuse_survives_pruning_without_link_to_live_files(self):
        other = self.src.with_name('b')
        other.write_bytes(b'original')
        archive_media(self.root, self.first)
        prev = self.first / 'media' / 'a'
        self.assertFalse(prev.samefile(self.src))
        inode = prev.stat().st_ino
        other.write_bytes(b'modified')
        self.assertEqual(self.backup(), 0)
        self.assertFalse(self.first.exists())
        new = latest_snapshot_dir(self.root)
        self.assertEqual((new / 'media' / 'a').stat().st_ino, inode)
        self.assertEqual((new / 'media' / 'b').read_bytes(), b'modified')
        self.src.write_bytes(b'tampered')
        self.assertEqual((new / 'media' / 'a').read_bytes(), b'original')
        info = read_manifest(new)['media']
        check_media_tree(new, info)
        (new / 'media' / 'a').write_bytes(b'bad')
        with self.assertRaises(BackupError):
            restore_media(self.root, new, info)
        self.assertEqual(self.src.read_bytes(), b'tampered')

    def test_no_space_keeps_previous(self):
        self.assertEqual(self.backup(reserve_gib=10**12), 1)
        self.assertEqual(latest_snapshot_dir(self.root), self.first)
        self.assertFalse(list(self.base.glob('*.partial')))

    def test_old_archive_compatibility(self):
        path = self.first / 'media.tar.gz'
        with tarfile.open(path, 'w:gz') as archive:
            archive.add(self.src, arcname='a')
        self.src.unlink()
        restore_media(self.root, self.first, dict(
            filename=path.name, present=True, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        self.assertEqual(self.src.read_bytes(), b'original')

    def test_unsafe_index_rejected(self):
        index = self.first / 'media.jsonl'
        index.write_text(json.dumps(['../../outside', '', 0]))
        with self.assertRaises(BackupError):
            check_media_tree(self.first, dict(sha256=hashlib.sha256(index.read_bytes()).hexdigest()))

    def test_pg_timeout_parallel_and_directory_digest(self):
        dest = self.first / 'default.dump'
        dest.mkdir()
        (dest / 'toc.dat').write_bytes(b'header')
        with patch.dict(os.environ, POSTGRES_BACKUP_TIMEOUT_SEC='18000', POSTGRES_BACKUP_JOBS='4'), \
             patch('db_backup_common.run_local_pg_tool') as run:
            run.return_value.returncode = 0
            dump_postgres(self.root, dict(name='db', alias='default'), dest, runtime='host')
            self.assertIn('-Fd', run.call_args.args[2])
            self.assertEqual(run.call_args.kwargs['timeout'], 18000)
        item = dict(filename=dest.name, **section_info(dest))
        check_section(self.first, item)
        (dest / 'data.dat').write_bytes(b'changed')
        with self.assertRaises(BackupError):
            check_section(self.first, item)

    def test_bad_media_prevents_database_overwrite(self):
        self.assertEqual(self.backup(), 0)
        new = latest_snapshot_dir(self.root)
        (new / 'media' / 'a').unlink()
        with patch('backup_database.restore_section') as restore:
            code = backup_database.run_restore(self.root, latest=True, from_path='', yes=True, only_alias=None)
        self.assertEqual(code, 1)
        restore.assert_not_called()

    def test_default_pg_dump_is_single_file_with_increased_timeout(self):
        dest = self.first / 'default.dump'
        dest.write_bytes(b'header')
        with patch('db_backup_common.read_env', side_effect=lambda _, default: default), \
             patch('db_backup_common.run_local_pg_tool') as run:
            run.return_value.returncode = 0
            dump_postgres(self.root, dict(name='db', alias='default'), dest, runtime='host')
            self.assertIn('-Fc', run.call_args.args[2])
            self.assertEqual(run.call_args.kwargs['timeout'], 43200)
