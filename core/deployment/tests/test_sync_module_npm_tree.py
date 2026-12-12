from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401

from project_layout import npm_exe  # noqa: E402

TREE_SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'sync-module-npm-tree.js'
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _run_tree_query(npm_root: Path, expression: str) -> str:
    node = npm_exe(PROJECT_ROOT).with_name('node.exe' if os.name == 'nt' else 'node')
    if not node.is_file():
        node = Path('node')
    script = (
        'import { pathToFileURL } from "node:url";\n'
        f'const mod = await import(pathToFileURL({json.dumps(str(TREE_SCRIPT))}).href);\n'
        f'const npmRoot = {json.dumps(str(npm_root))};\n'
        'const nodeModules = npmRoot + "/node_modules";\n'
        f'{expression}\n'
    )
    result = subprocess.run(
        [str(node), '--input-type=module', '-e', script],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr or result.stdout)
    return result.stdout.strip()


class SyncModuleNpmTreeTests(unittest.TestCase):
    def test_versions_and_scoped_overrides_are_checked_even_with_current_stamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'package.json').write_text(json.dumps({
                'dependencies': {'reader': '6.0.0', 'writer': '^4.0.0', 'other': '~1.2.0'},
                'overrides': {'writer': {'utils': {'matcher': '14.0.9'}, 'reader-zip': '0.12.5'}},
            }), encoding='utf-8')

            def put(name, version, *children):
                directory = root / 'node_modules' / name
                directory.mkdir(exist_ok=True, parents=True)
                (directory / 'package.json').write_text(json.dumps({
                    'name': directory.name, 'version': version, 'dependencies': dict.fromkeys(children, '*'),
                }), encoding='utf-8')

            def missing():
                return json.loads(_run_tree_query(root,
                    'console.log(JSON.stringify(mod.collectMissingCoreInstallSpecs(npmRoot, nodeModules)))'))

            put('reader', '5.7.0')
            put('writer', '4.4.0', 'archive', 'reader-zip')
            put('archive', '1.0.0', 'utils', 'zip')
            put('utils', '2.0.0', 'matcher')
            put('matcher', '14.0.9')
            put('zip', '4.0.0', 'utils')
            put('zip/node_modules/utils', '3.0.0', 'matcher')
            put('zip/node_modules/matcher', '7.2.3')
            put('reader-zip', '0.12.5')
            put('other', '1.2.9', 'utils')
            put('other/node_modules/utils', '2.0.0', 'matcher')
            put('other/node_modules/matcher', '7.2.3')
            _run_tree_query(root, 'mod.writeCoreTreeStamp(npmRoot, nodeModules)')
            self.assertEqual(missing(), ['reader@6.0.0', 'writer@^4.0.0'])
            self.assertEqual(_run_tree_query(root,
                'console.log(mod.isCoreTreeCurrent({npmRoot, nodeModules}))'), 'false')
            put('reader', '6.0.0')
            put('zip/node_modules/matcher', '14.0.9')
            self.assertEqual(missing(), [])
            (root / 'node_modules/reader-zip/package.json').unlink()
            self.assertEqual(missing(), ['writer@^4.0.0'])
            put('reader-zip', '0.10.14')
            self.assertEqual(missing(), ['writer@^4.0.0'])

    def test_prune_follows_nested_versions_and_keeps_their_hoisted_dependencies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            npm_root = Path(tmp)
            node_modules = npm_root / 'node_modules'
            packages = {
                'entry': {'shared': '2', '@scope/lib': '1'},
                'shared': {},
                'entry/node_modules/shared': {'process-nextick-args': '~2'},
                'entry/node_modules/@scope/lib': {'concat-map': '0.0.1'},
                '@scope/lib': {'unused': '1'},
                'process-nextick-args': {},
                'concat-map': {'entry': '1'},
                'unused': {},
            }
            for relative, dependencies in packages.items():
                directory = node_modules / relative
                directory.mkdir(parents=True, exist_ok=True)
                (directory / 'package.json').write_text(
                    json.dumps({'name': relative, 'version': '1.0.0', 'dependencies': dependencies}),
                    encoding='utf-8',
                )

            removed = json.loads(_run_tree_query(
                npm_root,
                'console.log(JSON.stringify(mod.pruneUnreachableTopLevelPackages('
                'nodeModules, new Set(["entry"]))))',
            ))
            self.assertEqual(sorted(removed), ['@scope/lib', 'shared', 'unused'])
            self.assertTrue((node_modules / 'process-nextick-args/package.json').is_file())
            self.assertTrue((node_modules / 'concat-map/package.json').is_file())
            self.assertTrue((node_modules / 'entry/node_modules/@scope/lib/package.json').is_file())

    def test_invalid_manifest_aborts_pruning_before_any_removal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            npm_root = Path(tmp)
            node_modules = npm_root / 'node_modules'
            entry = node_modules / 'entry'
            unused = node_modules / 'unused'
            entry.mkdir(parents=True)
            unused.mkdir()
            (entry / 'package.json').write_text('{invalid', encoding='utf-8')
            with self.assertRaisesRegex(AssertionError, 'SyntaxError'):
                _run_tree_query(npm_root, 'mod.pruneUnreachableTopLevelPackages('
                                'nodeModules, new Set(["entry"]))')
            self.assertTrue(unused.is_dir())

    def test_missing_core_specs_skip_installed_and_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            npm_root = Path(tmp)
            workspace = npm_root / 'client'
            workspace.mkdir()
            (workspace / 'package.json').write_text(
                json.dumps({'name': '@ergo-ms/core-client', 'version': '3.0.0'}),
                encoding='utf-8',
            )
            (npm_root / 'package.json').write_text(
                json.dumps({
                    'name': 'ergo-ms',
                    'workspaces': ['./client'],
                    'dependencies': {
                        'vue': '^3.5.41',
                        'docx-preview': '^0.3.7',
                        'pdfjs-dist': '^5.4.296',
                    },
                }),
                encoding='utf-8',
            )
            vue_dir = npm_root / 'node_modules' / 'vue'
            vue_dir.mkdir(parents=True)
            (vue_dir / 'package.json').write_text(
                json.dumps({'name': 'vue', 'version': '3.5.42'}),
                encoding='utf-8',
            )
            (npm_root / 'node_modules' / '@ergo-ms' / 'core-client').mkdir(parents=True)

            specs = json.loads(_run_tree_query(
                npm_root,
                'console.log(JSON.stringify(mod.collectMissingCoreInstallSpecs(npmRoot, nodeModules)))',
            ))
            self.assertEqual(
                sorted(specs),
                ['docx-preview@^0.3.7', 'pdfjs-dist@^5.4.296'],
            )

    def test_missing_core_specs_detects_partial_directory_despite_current_stamp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            npm_root = Path(tmp)
            (npm_root / 'package.json').write_text(json.dumps({
                'name': 'fixture', 'dependencies': {'@vuepic/vue-datepicker': '^14.0.0'},
            }), encoding='utf-8')
            (npm_root / 'package-lock.json').write_text('{"lockfileVersion":3}\n', encoding='utf-8')
            incomplete = npm_root / 'node_modules/@vuepic/vue-datepicker'
            incomplete.mkdir(parents=True)
            (incomplete / 'partial.js').write_text('// interrupted installation\n', encoding='utf-8')
            result = json.loads(_run_tree_query(npm_root,
                'mod.writeCoreTreeStamp(npmRoot, nodeModules);'
                'console.log(JSON.stringify({missing: mod.collectMissingCoreInstallSpecs(npmRoot, nodeModules),'
                'current: mod.isCoreTreeCurrent({npmRoot, nodeModules})}))'))
            self.assertEqual(result['missing'], ['@vuepic/vue-datepicker@^14.0.0'])
            self.assertFalse(result['current'])

    def test_core_tree_current_is_false_when_only_stamp_drifts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            npm_root = Path(tmp)
            (npm_root / 'package.json').write_text(
                json.dumps({'name': 'ergo-ms', 'dependencies': {'vue': '^3.5.41'}}),
                encoding='utf-8',
            )
            (npm_root / 'package-lock.json').write_text('{"lockfileVersion":3}\n', encoding='utf-8')
            vue_dir = npm_root / 'node_modules' / 'vue'
            vue_dir.mkdir(parents=True)
            (vue_dir / 'package.json').write_text(
                json.dumps({'name': 'vue', 'version': '3.5.42'}),
                encoding='utf-8',
            )
            (npm_root / 'node_modules' / '.ergo-core-tree-ok').write_text('stale\n', encoding='utf-8')

            current = _run_tree_query(
                npm_root,
                'console.log(String(mod.isCoreTreeCurrent({ npmRoot, nodeModules })))',
            )
            missing = json.loads(_run_tree_query(
                npm_root,
                'console.log(JSON.stringify(mod.collectMissingCoreInstallSpecs(npmRoot, nodeModules)))',
            ))
            self.assertEqual(current, 'false')
            self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
