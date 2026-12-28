"""Проверки ранней установки без доступа к сети и конфигурации хоста."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import _bootstrap  # noqa: F401

import install_meilisearch
import install_redis
import postgres_common
from celery_balance.cache import read_cache_payload
from celery_balance.constants import SIGNATURE_SEPARATOR
from postgres_output import decode_pg_output
from yaml_documents import as_string_list
from database_sections import parse_database_section
from download_cache import download_with_curl


class InstallerHelperTests(unittest.TestCase):
    def test_string_list_preserves_order_and_ignores_non_strings(self):
        self.assertEqual(as_string_list(' command '), ['command'])
        self.assertEqual(as_string_list((' b ', 0, '', 'a', 'b')), ['b', 'a', 'b'])
        self.assertEqual(as_string_list({'command': 1}), [])

    def test_queue_and_schedule_cache_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'data.bin'
            self.assertIsNone(read_cache_payload(path))
            for suffix in (b'', SIGNATURE_SEPARATOR + b'test'):
                path.write_bytes(b'{"items": [1]}' + suffix)
                self.assertEqual(read_cache_payload(path), {'items': [1]})
            for payload in (b'', b'invalid', bytes([255])):
                path.write_bytes(payload)
                self.assertIsNone(read_cache_payload(path))

    def test_postgres_cli_output(self):
        self.assertEqual(decode_pg_output(None), '')
        for encoding in ('utf-8', 'cp1251'):
            self.assertEqual(decode_pg_output('Ошибка'.encode(encoding)), 'Ошибка')

    def test_redis_credentials_are_not_taken_from_the_default_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(install_redis.load_redis_password(root), '')
            self.assertEqual(install_redis.load_redis_user(root), '')
            (root / 'databases.yaml').write_text(
                'databases:\n  default:\n    password: other\n  redis:\n    user: worker\n    password: " a:b "',
                encoding='utf-8',
            )
            self.assertEqual(install_redis.load_redis_password(root), 'a:b')
            self.assertEqual(install_redis.load_redis_user(root), 'worker')

    def test_selects_database_without_reading_neighbor_values(self) -> None:
        text = """databases:
  default:
    name: db
    port: 5432
  redis:
    # quoted values
    host: "test:port"
    port: '6379'
  another:
    port: 1
"""
        self.assertEqual(parse_database_section(text, 'default'), {'name': 'db', 'port': '5432'})
        self.assertEqual(parse_database_section(text, 'redis'), {'host': 'test:port', 'port': '6379'})
        self.assertEqual(parse_database_section(text, 'missing'), {})

    @patch('download_cache.shutil.which', return_value='curl')
    @patch('download_cache.subprocess.run')
    def test_curl_requires_success_and_complete_file(self, run, which) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'new folder' / 'package'
            url = 'https://example.invalid/archive'
            run.return_value = subprocess.CompletedProcess([], 0)
            self.assertFalse(download_with_curl(url, dest, user_agent='test'))
            dest.write_bytes(b'x' * 1023)
            self.assertFalse(download_with_curl(url, dest, user_agent='test'))
            dest.write_bytes(b'x' * 1024)
            self.assertTrue(download_with_curl(url, dest, user_agent='test'))
            self.assertEqual(run.call_args.args[0], [
                'curl', '-L', '--fail', '--retry', '3', '--retry-delay', '2',
                '-A', 'test', '-o', str(dest), url,
            ])
            run.return_value = subprocess.CompletedProcess([], 1)
            self.assertFalse(download_with_curl(url, dest, user_agent='test'))
            run.side_effect = OSError()
            self.assertFalse(download_with_curl(url, dest, user_agent='test'))
            which.return_value = None
            self.assertFalse(download_with_curl(url, dest, user_agent='test'))

    def test_each_installer_passes_its_user_agent_to_curl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            target = Path(tmp) / 'archive'
            url = 'https://example.invalid/package'
            for module in (install_meilisearch, install_redis, postgres_common):
                with self.subTest(module=module.__name__), \
                        patch.object(module, '_download_once', side_effect=OSError()), \
                        patch.object(module, 'download_with_curl', return_value=True) as fallback:
                    module._download(url, target)
                    fallback.assert_called_once_with(url, target, user_agent=module.DOWNLOAD_USER_AGENT)
