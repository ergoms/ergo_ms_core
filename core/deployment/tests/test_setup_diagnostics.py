"""Проверки вывода установки и планирования нескольких задач одной очереди."""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import _bootstrap  # noqa: F401

from celery_balance.footprint_loader import load_footprints, resolve_footprint
from cli_session_log import prepare_session_log
from postgres_common import print_db_access_summary


class SetupOutputTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'linux', 'Linux only')
    def test_stop_keeps_its_log_pipe_and_isolated_test_session(self):
        services = Path(__file__).resolve().parents[1] / 'linux/lib/services.sh'
        for cmd, expected in (
            ('tee -a /work/ergo/logs/ergoms.log', 0),
            ('/usr/bin/tee -a /work/ergo/custom.log', 0),
            ('python /work/ergo/core/deployment/scripts/run_system_test.py --suite install', 0),
            ('python /work/ergo/core/api/scripts/start_celery_worker.py', 1),
        ):
            with self.subTest(cmd=cmd):
                result = subprocess.run(
                    ['bash', '-c', 'source "$1"; _cmdline_is_keep_alive "$2"', 'test', str(services), cmd],
                    check=False,
                )
                self.assertEqual(result.returncode, expected)

    def test_summary_never_prints_the_database_password(self):
        access = dict(name='example_db', host='localhost', user='operator', password='hidden-value')
        output = io.StringIO()
        with patch('postgres_common.load_db_defaults', return_value=access), redirect_stdout(output):
            print_db_access_summary(Path('.'), port=5433)
        self.assertIn('example_db', output.getvalue())
        self.assertNotIn('hidden-value', output.getvalue())

    @unittest.skipUnless(os.name == 'posix', 'Unix permissions')
    def test_setup_log_private_on_creation_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'setup.log'
            with patch('cli_session_log.log_file_path', return_value=path):
                for command in ('setup', 'setup-full'):
                    self.assertEqual(prepare_session_log(command, Path(tmp)), path)
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                    path.chmod(0o664)
            self.assertEqual(path.read_text().count('ergoms '), 2)


    @unittest.skipUnless(os.name == 'posix', 'Unix permissions')
    def test_worker_configuration_private_and_hosts_rewritten(self):
        from swarm_runtime import prepare_worker_files

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'databases.yaml').write_text('default: {host: localhost, password: value}\n')
            dotenv, databases = prepare_worker_files(root, 'manager')
            self.assertIn('host: manager', databases.read_text())
            self.assertIn('password: value', databases.read_text())
            for path in (dotenv, databases):
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)


class SharedQueueTests(unittest.TestCase):
    def test_patterns_share_a_queue_budget_in_either_order(self):
        patterns = [
            '  - {queue: q, pattern: sample.index, cpu_units: 2, max_parallel: 1, ram_mb: 1024}',
            '  - {queue: q, pattern: sample.load, cpu_units: 1, max_parallel: 2, ram_mb: 512}',
            '  - {queue: q, pattern: "sample.*", class: heavy, gpu_required: true, vram_mb: 4096, max_parallel: 1}',
        ]
        for order in (patterns, list(reversed(patterns))):
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / 'modules' / 'sample'
                (folder / 'api').mkdir(parents=True)
                (folder / 'task_footprint.yaml').write_text(
                    'module: sample\ntasks:\n' + '\n'.join(order), encoding='utf-8',
                )
                warnings = io.StringIO()
                with redirect_stderr(warnings):
                    catalog = load_footprints(tmp)
                self.assertEqual(warnings.getvalue(), '')
                self.assertEqual(len(catalog.tasks), 3)
                plan = resolve_footprint('q', catalog)
                self.assertEqual((plan.ram_mb, plan.cpu_units, plan.max_parallel), (1024, 2, 2))
                self.assertEqual((plan.task_class, plan.gpu_required, plan.vram_mb), ('heavy', True, 4096))
                tasks = {item.pattern: item for item in catalog.tasks}
                self.assertEqual(tasks['sample.index'].max_parallel, 1)
                self.assertEqual(tasks['sample.load'].max_parallel, 2)
                self.assertTrue(tasks['sample.*'].gpu_required)

class DockerTestNetworkTests(unittest.TestCase):
    def test_explicit_subnet_overrides_only_temporary_compose_network(self):
        import yaml
        from system_test.docker_env import configure_test_subnet

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'docker-compose.yml'
            source = 'networks: {ergo_net: {driver: bridge}}\nservices: {api: {image: sample}}\n'
            path.write_text(source)
            configure_test_subnet(path, '')
            self.assertEqual(path.read_text(), source)
            with self.assertRaises(ValueError):
                configure_test_subnet(path, '0.0.0.0/0')
            configure_test_subnet(path, '192.168.155.0/24')
            data = yaml.safe_load(path.read_text())
            self.assertEqual(data['services'], {'api': {'image': 'sample'}})
            network = data['networks']['ergo_net']
            self.assertEqual(network['driver'], 'bridge')
            self.assertEqual(network['ipam']['config'], [{'subnet': '192.168.155.0/24'}])
