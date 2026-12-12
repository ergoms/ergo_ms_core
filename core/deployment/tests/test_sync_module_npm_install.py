"""Offline npm regression: staging must preserve the core dependency graph."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest

import _bootstrap  # noqa: F401

from project_layout import npm_exe  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = 'core/deployment/scripts/sync-module-npm-deps.js'
FILES = (
    SCRIPT,
    'core/deployment/scripts/sync-module-npm-tree.js',
    'core/deployment/scripts/run_npm_spawn.js',
    'core/client/scripts/lib/parse-disabled-modules.js',
    'core/client/scripts/lib/module-env.js',
)


class SyncModuleNpmInstallTests(unittest.TestCase):
    def test_lock_keeps_registry_packages_and_rejects_missing_core_entry(self):
        node = npm_exe(PROJECT_ROOT).with_name('node.exe' if os.name == 'nt' else 'node')
        if not node.is_file():
            self.skipTest('Portable Node.js is required for the lock test')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = root / 'core/deployment/scripts'
            scripts.mkdir(parents=True)
            (root / 'package.json').write_text('{"type":"module"}', encoding='utf-8')
            for name in ('sanitize-package-lock.js', 'validate_npm_lock.js'):
                shutil.copyfile(PROJECT_ROOT / 'core/deployment/scripts' / name, scripts / name)
            workspace = root / 'virtual_env/npm'
            workspace.mkdir(parents=True)
            (workspace / 'package.json').write_text(
                json.dumps({'dependencies': {'reader': '1.0.0'}}), encoding='utf-8')
            lock = workspace / 'package-lock.json'
            entries = {
                '': {'workspaces': ['../../core/client', '../../modules/fixture/client']},
                'node_modules/reader': {'version': '1.0.0'},
                'node_modules/reader/node_modules/child': {'version': '2.0.0'},
                'node_modules/link': {'resolved': '../../modules/fixture/client'},
                '../../modules/fixture/client': {},
            }
            lock.write_text(json.dumps({'packages': entries}), encoding='utf-8')

            def execute(name):
                return subprocess.run([str(node), str(scripts / name)], cwd=root, capture_output=True,
                                      encoding='utf-8', timeout=20)

            self.assertEqual(execute('sanitize-package-lock.js').returncode, 0)
            data = json.loads(lock.read_text(encoding='utf-8'))
            self.assertEqual(set(data['packages']), {'', 'node_modules/reader',
                                                      'node_modules/reader/node_modules/child'})
            self.assertEqual(execute('validate_npm_lock.js').returncode, 0)
            del data['packages']['node_modules/reader']
            lock.write_text(json.dumps(data), encoding='utf-8')
            result = execute('validate_npm_lock.js')
            self.assertEqual(result.returncode, 1)
            self.assertIn('reader', result.stderr)

    def test_module_install_preserves_core_transitives_and_repeat_is_offline(self):
        npm = npm_exe(PROJECT_ROOT)
        node = npm.parent / ('node.exe' if os.name == 'nt' else 'node')
        if not node.is_file():
            self.skipTest('Portable Node.js is required for the offline npm integration test')

        for module_name in ('module-entry', '@fixture/module-entry'):
            with self.subTest(module_name=module_name), tempfile.TemporaryDirectory(prefix='npm staging ') as tmp:
                root = Path(tmp)
                for relative in FILES:
                    target = root / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(PROJECT_ROOT / relative, target)
                (root / 'package.json').write_text('{"type":"module"}', encoding='utf-8')
                npm_root = root / 'virtual_env/npm'
                npm_root.mkdir(parents=True)

                def package(name, version, files, dependencies=None, exports=None):
                    archive = root / (name.replace('/', '-') + '-' + version + '.tgz')
                    manifest = {'name': name, 'version': version, 'main': 'index.cjs'}
                    if dependencies:
                        manifest['dependencies'] = dependencies
                    if exports:
                        manifest['exports'] = exports
                    with tarfile.open(archive, 'w:gz') as stream:
                        for filename, value in {'package.json': json.dumps(manifest), **files}.items():
                            data = value.encode('utf-8')
                            member = tarfile.TarInfo('package/' + filename)
                            member.size = len(data)
                            stream.addfile(member, io.BytesIO(data))
                    return 'file:' + archive.as_posix()

                old = package('shared', '1.0.0', {'index.cjs': "module.exports = 'module'"},
                              exports={'.': './index.cjs'})
                new = package('shared', '2.0.0', {'decode.cjs': "module.exports = 'core'"},
                              exports={'./decode': './decode.cjs'})
                core = package('core-entry', '1.0.0', {'index.cjs': "module.exports = require('shared/decode')"},
                               {'shared': new})
                module = package(module_name, '1.0.0', {'index.cjs': "module.exports = require('shared')"},
                                 {'shared': new})
                manifest = {'name': 'fixture', 'private': True, 'dependencies': {'core-entry': core},
                            'overrides': {module_name: {'shared': old}}}
                (npm_root / 'package.json').write_text(json.dumps(manifest), encoding='utf-8')
                environment = {**os.environ, 'PATH': str(node.parent) + os.pathsep + os.environ.get('PATH', ''),
                               'DISABLED_MODULES': '', 'npm_config_offline': 'true',
                               'npm_config_registry': 'http://127.0.0.1:9',
                               'npm_config_cache': str(root / 'virtual_env/cache/npm')}

                def run(*args):
                    result = subprocess.run([str(node), *args], cwd=root, env=environment,
                                            capture_output=True, text=True, timeout=90)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    return result.stdout

                # A real local-only lock, kept unchanged by both install:all calls.
                spawn = (root / 'core/deployment/scripts/run_npm_spawn.js').as_uri()
                run('--input-type=module', '-e',
                    f'import {{runNpm}} from {json.dumps(spawn)};'
                    'const result=runNpm(["install","--package-lock-only","--ignore-scripts",'
                    '"--no-audit","--no-fund"],{cwd:"virtual_env/npm"});'
                    'process.exit(result.status ?? 1)')
                lock = (npm_root / 'package-lock.json').read_bytes()
                run(SCRIPT, '--install-all')
                shared = npm_root / 'node_modules/shared/package.json'
                core_shared = shared.read_bytes()
                consumer = root / 'modules/consumer/client'
                consumer.mkdir(parents=True)
                (consumer / 'package.json').write_text(
                    json.dumps({'dependencies': {module_name: module, 'core-entry': '^1.0.0'}}),
                    encoding='utf-8',
                )

                run(SCRIPT, '--install-all')
                self.assertEqual(shared.read_bytes(), core_shared, 'Module staging replaced a core transitive')
                require = (
                    'const {createRequire}=require("node:module");'
                    'const r=createRequire(process.cwd()+"/virtual_env/npm/package.json");'
                    f'console.log(JSON.stringify([r("core-entry"),r({json.dumps(module_name)})]));'
                )
                self.assertEqual(json.loads(run('-e', require)), ['core', 'module'])
                # Offline: the module's range cannot be fetched from the registry.
                # Updating the shared name must leave the core package intact.
                run(SCRIPT, '--update', 'core-entry')
                self.assertEqual(json.loads(run('-e', require)), ['core', 'module'])
                self.assertEqual((npm_root / 'package-lock.json').read_bytes(), lock)
                # A directory left by an interrupted install must not count as
                # a usable dependency. Repair it without replacing core packages.
                module_manifest = npm_root / 'node_modules' / module_name / 'package.json'
                module_manifest.unlink()
                check = subprocess.run([str(node), SCRIPT, '--check'], cwd=root, env=environment,
                                       capture_output=True, text=True, timeout=90)
                self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
                run(SCRIPT, '--install-all')
                self.assertTrue(module_manifest.is_file())
                self.assertEqual(shared.read_bytes(), core_shared)
                self.assertEqual(json.loads(run('-e', require)), ['core', 'module'])
                self.assertEqual((npm_root / 'package-lock.json').read_bytes(), lock)
                before = {p.relative_to(npm_root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
                          for p in (npm_root / 'node_modules').rglob('*')
                          if p.is_file() and not p.name.startswith('.ergo-')}
                output = run(SCRIPT, '--install-all')
                after = {p.relative_to(npm_root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
                         for p in (npm_root / 'node_modules').rglob('*')
                         if p.is_file() and not p.name.startswith('.ergo-')}
                self.assertEqual(before, after)
                self.assertNotIn('staging (', output)
                self.assertEqual((npm_root / 'package-lock.json').read_bytes(), lock)

                # The core stamp still matches. Neither --check nor install:all
                # may accept a stale transitive dependency solely on that basis.
                manifest['overrides']['core-entry'] = {'shared': '2.0.0'}
                (npm_root / 'package.json').write_text(json.dumps(manifest), encoding='utf-8')
                run(SCRIPT, '--check')
                shared.write_text(json.dumps({'name': 'shared', 'version': '1.0.0'}), encoding='utf-8')
                check = subprocess.run([str(node), SCRIPT, '--check'], cwd=root, env=environment,
                                       capture_output=True, encoding='utf-8', timeout=20)
                self.assertEqual(check.returncode, 1)
                self.assertIn('core-entry', check.stderr)
                stamp = npm_root / 'node_modules/.ergo-core-tree-ok'
                stamp.write_text('previous', encoding='utf-8')
                failed = subprocess.run([str(node), SCRIPT, '--install-all'], cwd=root, env=environment,
                                        capture_output=True, encoding='utf-8', timeout=40)
                self.assertNotEqual(failed.returncode, 0)
                self.assertEqual(stamp.read_text(encoding='utf-8'), 'previous')
                self.assertEqual((npm_root / 'package-lock.json').read_bytes(), lock)


if __name__ == '__main__':
    unittest.main()
