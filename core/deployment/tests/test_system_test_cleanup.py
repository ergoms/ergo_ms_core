from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import yaml

import _bootstrap  # noqa: F401

from lifecycle.context import DeploymentContext, HostPlatform  # noqa: E402
from lifecycle.steps.host_steps import (  # noqa: E402
    GitSubmoduleUpdateStep,
    HostCliInstallStep,
    HostExecutionPolicyStep,
)
from project_layout import npm_root_dir  # noqa: E402
from system_test.docker_env import DockerEnvironment  # noqa: E402
from system_test.os_services_env import OsServicesEnvironment  # noqa: E402
from system_test.worktree_env import HostWorktreeEnvironment  # noqa: E402


class SystemEnvironmentCleanupTests(unittest.TestCase):
    environments = (HostWorktreeEnvironment, DockerEnvironment, OsServicesEnvironment)

    @unittest.skipIf(os.name == 'nt', 'Linux systemd')
    def test_service_list_excludes_production_and_other_runs(self) -> None:
        script = '''
            source linux/lib/core.sh
            source linux/lib/postgres.sh
            _ergo_env_value() { echo ergo_ms_postgres; }
            _postgres_portable_enabled() { return 0; }
            is_nginx_enabled() { return 1; }
            is_redis_enabled() { return 1; }
            is_search_enabled() { return 1; }
            host_profile_wants() { return 1; }
            host_profile_core_units() { echo ergo_st_test_api_dev; }
            list_module_host_units() { echo ergo_ms_worker; echo ergo_st_other_worker; }
            _postgres_init_service_config /tmp
            echo "$POSTGRES_SERVICE_NAME"
            generate_units_list /tmp
            ERGO_SERVICE_PREFIX=ergo_ms postgres_service_name /tmp
        '''
        result = subprocess.run(
            ['bash', '-c', script], cwd=_bootstrap.DEPLOYMENT_DIR,
            env={**os.environ, 'ERGO_SERVICE_PREFIX': 'ergo_st_test'},
            text=True, capture_output=True, check=True,
        )
        self.assertEqual(result.stdout.split(), [
            'ergo_st_test_postgres', 'ergo_st_test_postgres.service', 'ergo_st_test_api_dev.service', 'ergo_ms_postgres',
        ])

    def test_host_setup_uses_local_sources_and_leaves_global_cli_alone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            env = HostWorktreeEnvironment(workspace, workspace / 'run', 'ergo_st_host')
            env.tree_root.mkdir(parents=True)
            env._create_tree = env._link_workspace_checkouts
            with self.assertRaisesRegex(RuntimeError, 'core/api'):
                env.provision()
            for file in ('api/commands/__main__.py', 'client/package.json', 'media_api/src/media_server/manage.py'):
                source = workspace / 'core' / file
                source.parent.mkdir(parents=True)
                source.touch()
            (workspace / 'core/api/.git').touch()
            env._write_throwaway_config = Mock()
            env.run_ergoms = Mock(return_value=subprocess.CompletedProcess([], 0))
            env.provision()
            self.assertTrue((env.tree_root / 'core/api/commands/__main__.py').is_file())
            self.assertFalse((env.tree_root / 'core/api/.git').exists())
            setup = GitSubmoduleUpdateStep(remote=False)
            with patch.dict(os.environ, env.run_ergoms.call_args.kwargs['env']):
                for root, should_run in ((workspace, True), (env.tree_root, False)):
                    ctx = DeploymentContext.create(root, runtime='host', raw_env={})
                    ctx.platform = HostPlatform.WIN32
                    self.assertEqual(setup.should_run(ctx), should_run)
                    self.assertEqual(HostCliInstallStep().should_run(ctx), should_run)
                    self.assertEqual(HostExecutionPolicyStep().should_run(ctx), should_run)
                    self.assertTrue(GitSubmoduleUpdateStep(remote=True).should_run(ctx))
                    ctx.options['force'] = True
                    self.assertTrue(setup.should_run(ctx))

    def test_overlay_copies_current_npm_manifests_without_installed_packages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            env = HostWorktreeEnvironment(workspace, workspace / 'run', 'ergo_st_manifest')
            (workspace / 'core/deployment').mkdir(parents=True)
            (env.tree_root / 'core').mkdir(parents=True)
            source = npm_root_dir(workspace)
            (source / 'node_modules').mkdir(parents=True)
            for name in ('package.json', 'package-lock.json'):
                (source / name).write_text('{}', encoding='utf-8')
            env._overlay_workspace_deployment()
            self.assertEqual(
                {p.name for p in npm_root_dir(env.tree_root).iterdir()},
                {'package.json', 'package-lock.json'},
            )

    def test_host_download_cache_is_owned_by_the_test_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            caches = ('downloads', 'poetry/artifacts', 'npm/_cacache')
            for name in caches:
                source = workspace / 'virtual_env/cache' / name
                source.mkdir(parents=True)
                (source / 'runtime.zip').write_bytes(b'archive')
            env = HostWorktreeEnvironment(workspace, workspace / 'run', 'ergo_st_cache')
            env.tree_root.mkdir(parents=True)
            env._link_download_cache()
            for name in caches:
                source = workspace / 'virtual_env/cache' / name
                target = env.tree_root / 'virtual_env/cache' / name
                self.assertNotEqual(source.resolve(), target.resolve())
                (target / 'runtime.zip').unlink()
                self.assertEqual((source / 'runtime.zip').read_bytes(), b'archive')

    def test_host_database_config_uses_the_loader_wrapper_and_private_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            env = HostWorktreeEnvironment(workspace, workspace / 'run', 'ergo_st_database')
            env.tree_root.mkdir(parents=True)
            with patch('system_test.worktree_env.pick_scenario_ports', return_value={'api': 18000, 'client': 18001}):
                env._write_throwaway_config()
            document = yaml.safe_load((env.tree_root / 'databases.yaml').read_text(encoding='utf-8'))
            database = document['databases']['default']
            self.assertEqual(database['engine'], 'sqlite')
            self.assertEqual(Path(database['name']), env.run_dir / 'scenario.sqlite3')

    @patch('scenario_test.ports.host_tcp_port_available', return_value=True)
    def test_parallel_setups_reserve_ports_until_teardown(self, available) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            host = HostWorktreeEnvironment(workspace, workspace / 'first', 'ergo_st_host')
            docker = DockerEnvironment(workspace, workspace / 'second', 'ergo_st_docker')
            retry = HostWorktreeEnvironment(workspace, workspace / 'third', 'ergo_st_retry')
            for env in (host, docker, retry):
                env.tree_root.mkdir(parents=True)
                env.run_ergoms = Mock(return_value=subprocess.CompletedProcess([], 0))
                env._force_remove_prefix_containers = Mock()
            try:
                host._write_throwaway_config()
                docker._write_throwaway_config()
                self.assertNotEqual(host.http_base(), docker.http_base())
                self.assertNotEqual(host.client_base(), docker.client_base())
                host.teardown()
                retry._write_throwaway_config()
                self.assertEqual(host.http_base(), retry.http_base())
                self.assertEqual(host.client_base(), retry.client_base())
            finally:
                for env in (host, docker, retry):
                    env.teardown()

    def test_docker_seed_does_not_skip_lock_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            env = DockerEnvironment(workspace, workspace / 'run', 'ergo_st_lock')
            env.tree_root.mkdir(parents=True)
            with patch('system_test.docker_env.pick_scenario_ports', return_value={'api': 18000, 'client': 18001}):
                env._write_throwaway_config()
            config = (env.tree_root / '.env').read_text(encoding='utf-8')
            self.assertNotIn('ERGO_SKIP_PYTHON_INSTALL', config)

    def test_teardown_before_provision_does_not_run_workspace_commands(self) -> None:
        self.check_unconfigured_tree(create_tree=False)

    def test_teardown_after_partial_copy_does_not_run_workspace_commands(self) -> None:
        self.check_unconfigured_tree(create_tree=True)

    def check_unconfigured_tree(self, *, create_tree: bool) -> None:
        for kind in self.environments:
            with self.subTest(kind=kind.kind), tempfile.TemporaryDirectory() as tmp:
                workspace = Path(tmp)
                env = kind(workspace, workspace / 'run', 'ergo_st_cleanup')
                if create_tree:
                    env.tree_root.mkdir(parents=True)
                env.run_ergoms = Mock(return_value=subprocess.CompletedProcess([], 0))
                env._force_remove_prefix_containers = Mock()
                env.teardown()
                env.run_ergoms.assert_not_called()
                env._force_remove_prefix_containers.assert_not_called()

    def test_configured_cleanup_runs_only_inside_test_tree(self) -> None:
        for kind in self.environments:
            with self.subTest(kind=kind.kind), tempfile.TemporaryDirectory() as tmp:
                workspace = Path(tmp)
                env = kind(workspace, workspace / 'run', 'ergo_st_cleanup')
                env.tree_root.mkdir(parents=True)
                ports = {'api': 18000, 'client': 18001}
                with patch('system_test.worktree_env.pick_scenario_ports', return_value=ports), \
                        patch('system_test.docker_env.pick_scenario_ports', return_value=ports):
                    env._write_throwaway_config()
                env._force_remove_prefix_containers = Mock()
                with patch('system_test.environment.subprocess.run',
                           return_value=subprocess.CompletedProcess([], 0)) as run:
                    env.teardown()
                self.assertGreater(run.call_count, 0)
                for call in run.call_args_list:
                    self.assertEqual(call.kwargs['cwd'], str(env.tree_root))
                    self.assertEqual(call.kwargs['env']['ERGO_SERVICE_PREFIX'], env.prefix)


if __name__ == '__main__':
    unittest.main()
