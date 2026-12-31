"""Deployment, routing and publication invariants, without Django or a live database."""

from dataclasses import replace
import os
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import Mock, patch

import _bootstrap  # noqa: F401
import yaml

from lifecycle.recipes import RECIPE_REGISTRY
from packages.installer import install_package, uninstall_package
from runtime_requirements.manifest import RuntimeRequirementsError
from runtime_requirements.plan import resolve_plan
from runtime_requirements.routing import routing_plan
from core.shared.tools import artifacts, events
from celery_balance.cluster import view_from_payload
from celery_balance.cluster_plan import plan_cluster
from celery_balance.constants import PLACEMENT_PRIMARY
from test_celery_cluster import _catalog, _spec, _settings, _node


class ToolsTests(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[3] / 'virtual_env/cache/tmp'
        base.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.module = self.root / 'modules' / 'demo'
        (self.module / 'api').mkdir(parents=True)
        (self.root / 'pyproject.toml').write_text('[tool.poetry]\n')
        self.packages = self.root / 'virtual_env/packages'
        self.packages.mkdir(parents=True)
        self.enterContext(patch.dict(os.environ, {'DISABLED_MODULES': '', 'ERGO_TOOLS_PHASE': '',
                          'MODULE_RUNTIME': 'monolith', 'ERGO_PROCESS_ROLE': '', 'PROCESS_MODULES': '',
                          'ERGO_TOOL_ROUTES': ''}))

    def manifest(self, tools):
        path = self.module / 'runtime_requirements.yaml'
        path.write_text(yaml.safe_dump(dict(schema_version=2, tools=tools)))

    def test_shared_extension_and_overlapping_extra_never_remove_postgres(self):
        data = self.packages / 'postgres' / 'data'
        data.mkdir(parents=True)
        marker = data / 'PG_VERSION'
        marker.write_text('18')
        (self.packages / 'test').mkdir()
        (self.module / 'packages.yaml').write_text('packages:\n  test: {kind: custom, installer: tool.py, extra_dirs: [postgres/data]}\n')
        for name in ('pgvector', 'postgres', 'test'):
            self.assertEqual(uninstall_package(self.root, name, purge_extra=True), 1)
            self.assertEqual(marker.read_text(), '18')
            self.assertTrue((self.packages / 'test').is_dir())

    def test_consumer_and_phase_block_destructive_operations(self):
        self.manifest(['ollama'])
        with patch('packages.installer._run_custom_installer') as installer:
            self.assertEqual(install_package(self.root, 'ollama', force=True), 1)
            installer.assert_not_called()
        self.assertEqual(uninstall_package(self.root, 'ollama'), 1)

    def test_operation_scope_and_queue_validation(self):
        for tool in ('postgres', {'name': 'libreoffice', 'operations': ['browser.session']},
                     {'name': 'tesseract', 'languages': ['abc']}, {'name': 'ollama', 'queues': ['bogus']},
                     {'name': 'ffmpeg', 'args': ['-h']}):
            self.manifest([tool])
            with self.assertRaises(RuntimeRequirementsError):
                resolve_plan(self.root)
        (self.module / 'task_footprint.yaml').write_text('tasks: [{queue: export}]\n')
        self.manifest([{'name': 'libreoffice', 'operations': ['document.to_pdf']},
                       {'name': 'tesseract', 'required': False}])
        self.assertEqual(routing_plan(self.root), ({'export': {'document.to_pdf'}}, {}))

    def test_preparation_order(self):
        for recipe in ('deploy-api', 'deploy-all'):
            names = [s.name for s in RECIPE_REGISTRY[recipe].steps]
            self.assertLess(names.index('runtime_requirements'), names.index('database_tools'))
            self.assertLess(names.index('backup_database'), names.index('database_tools'))
            self.assertLess(names.index('install_runtime_models'), names.index('migrate'))
        self.assertNotIn('runtime_requirements', [s.name for s in RECIPE_REGISTRY['deploy-client'].steps])

    def test_model_requires_verified_update_and_keeps_previous_tag(self):
        def stage(payload):
            path = self.packages / 'demo.gguf'
            path.write_bytes(b'GGUF' + (3).to_bytes(4, 'little') + payload * 32)
            return artifacts.stage(self.root, 'demo', 'custom', 'base', path, {'steps': 2})

        register = Mock()
        publish = lambda: artifacts.publish(self.root, 'demo', 'custom', 'base', register)
        stage(b'a')
        with self.assertRaises(ValueError):
            publish()
        register.assert_not_called()
        with patch.dict(os.environ, {'ERGO_TOOLS_PHASE': 'update'}):
            tag = publish()
            stage(b'a')
            self.assertEqual(publish(), tag)
            register.assert_called_once()
            stage(b'b').write_bytes(b'broken')
            with self.assertRaises(ValueError):
                publish()
            stage(b'c')
            register.side_effect = ValueError('failure')
            with self.assertRaises(ValueError):
                publish()
            self.assertEqual(artifacts.published(self.root, 'demo', 'custom'), tag)

    def test_legacy_node_cannot_take_a_restricted_queue(self):
        legacy = view_from_payload({'node_id': 'old', 'budget': {}})
        self.assertEqual(legacy.operations, ())
        a = _node('primary', primary=True)
        b = replace(_node('worker', primary=False), operations=('document.to_pdf',))
        def select(nodes, assignments):
            plans = plan_cluster(nodes, all_queues=['sample_q'], catalog=_catalog(_spec('sample_q', placement=PLACEMENT_PRIMARY)),
                                 settings=_settings(), depths={}, history={}, requirements={'sample_q': {'document.to_pdf'}},
                                 assignments=assignments)
            return [p.node_id for p in plans if p.queue_limits.get('sample_q')]
        self.assertEqual(select([a, b], {}), [])
        self.assertEqual(select([a, b], {'sample_q': 'worker'}), ['worker'])
        self.assertEqual(select([a], {'sample_q': 'worker'}), [])

    def test_offline_export_never_invokes_an_installing_library_method(self):
        from core.shared.tools import ToolError, gguf
        model = Mock()
        with patch.object(events, 'record'), self.assertRaises(ToolError):
            gguf.export(model, Mock(), module='demo', root=self.root)
        model.save_pretrained_gguf.assert_not_called()
        model.save_pretrained_merged.assert_not_called()

    def test_setup_snapshot_contains_consumer_and_actual_version(self):
        from core.shared.tools.inventory import save_snapshot
        self.manifest(['libreoffice'])
        save_snapshot(self.root, resolve_plan(self.root)['tools'],
                      {'libreoffice': {'status': 'ready', 'actual_version': '25.8.7.3'}})
        snapshot = json.loads((self.root / 'virtual_env/cache/tools/snapshot.json').read_text())
        self.assertEqual(snapshot['tools'][0]['consumers'][0]['module'], 'demo')
        self.assertEqual(snapshot['tools'][0]['actual_version'], '25.8.7.3')

    def test_event_does_not_log_untrusted_paths_or_urls(self):
        events.record('document.to_pdf', 'error', module='demo', reason='https://private/token', root=self.root)
        self.assertEqual(events.recent(self.root)[0]['reason'], '')
