from __future__ import annotations

import errno
from importlib.util import find_spec
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import _bootstrap  # noqa: F401

from core.shared.tools import ToolError, _local, browser, documents, events, ocr
from project_layout import cache_tmp_dir, ensure_dir, package_dir


class LocalToolsTest(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory(prefix='document_tools_', dir=ensure_dir(cache_tmp_dir(_local.ROOT)))
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        for owner in (_local, documents, ocr, browser):
            self.enterContext(patch.object(owner, 'ROOT', self.root))
        self.log = self.enterContext(patch.object(events, 'record'))

    def _file(self, relative, data=b'1' * 2048):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(0o755)
        return path

    def _office(self):
        folder = package_dir(self.root, 'libreoffice')
        self._file(folder / 'program' / ('soffice.exe' if os.name == 'nt' else 'soffice'))
        for family in ('Sans', 'Serif'):
            self._file(folder / 'share/fonts/truetype' / f'Liberation{family}-Regular.ttf')

    def _dictionaries(self):
        directory = package_dir(self.root, 'tesseract') / 'tessdata'
        for lang in ('rus', 'eng'):
            self._file(directory / f'{lang}.traineddata', struct.pack('<iqq', 2, 20, 1200) + b'x' * 2048)
        return directory

    def test_missing_office_ignores_path_and_keeps_old_result(self):
        self._file(package_dir(self.root, 'libreoffice') / 'soffice.exe', b'')
        original = self._file('report.docx')
        old = self._file('pdf/report.pdf', b'previous')
        with patch.object(documents, '_run') as run, self.assertRaises(ToolError) as error:
            documents.to_pdf([original], output_dir=old.parent)
        self.assertEqual(error.exception.code, 'tool_missing')
        run.assert_not_called()
        self.assertEqual(old.read_bytes(), b'previous')
        self.assertNotIn(str(original), str(self.log.call_args))

    def test_batch_preserves_order_bookmarks_and_isolated_profiles(self):
        self._office()
        files = [self._file(name) for name in ('Том 2.docx', 'Том 1.docx')]
        profiles = []
        before = os.environ.copy()

        def convert(args, work, env, *, timeout):
            profiles.append(work)
            self.assertIn(f'-env:UserInstallation={(work / "profile").as_uri()}', args)
            self.assertIn('ExportBookmarks', args[args.index('--convert-to') + 1])
            self.assertEqual(env['TMP'], str(work))
            self.assertEqual(args[-2:], ['0.docx', '1.docx'])
            output = Path(args[args.index('--outdir') + 1])
            for index in (1, 0):
                (output / f'{index}.pdf').write_bytes(str(index).encode())

        with patch.object(documents, '_run', side_effect=convert), patch.object(documents, '_validate'):
            for _ in range(2):
                paths = documents.to_pdf(files, output_dir=self.root, bookmarks=True)
                self.assertEqual(paths, [path.with_suffix('.pdf') for path in files])
                self.assertEqual([path.read_bytes() for path in paths], [b'0', b'1'])
        self.assertEqual(len(set(profiles)), 2)
        self.assertFalse(any(path.exists() for path in profiles))
        self.assertEqual(before, dict(os.environ))

    def test_batch_never_publishes_partial_or_invalid_output(self):
        self._office()
        files = [self._file(name) for name in ('a.docx', 'b.docx')]
        old = self._file('pdf/a.pdf', b'original')

        def incomplete(args, *unused, **kwargs):
            (Path(args[args.index('--outdir') + 1]) / '0.pdf').write_bytes(b'new')

        def invalid(args, *unused, **kwargs):
            incomplete(args)
            (Path(args[args.index('--outdir') + 1]) / '1.pdf').touch()

        for convert in (incomplete, invalid):
            with patch.object(documents, '_run', side_effect=convert), self.assertRaises(ToolError) as error:
                documents.to_pdf(files, output_dir=old.parent)
            self.assertIn(error.exception.code, ('invalid_output', 'resource_missing'))
            self.assertEqual(list(old.parent.iterdir()), [old])
            self.assertEqual(old.read_bytes(), b'original')

    def test_publish_restores_existing_files_after_rename_error(self):
        first = self._file('new/1.pdf', b'new')
        old = self._file('1.pdf', b'previous')
        with self.assertRaises(OSError):
            documents._publish([first, first.parent / 'missing.pdf'], [old, self.root / '2.pdf'], first.parent)
        self.assertEqual(old.read_bytes(), b'previous')

    def test_partial_cross_device_copy_is_rolled_back(self):
        source = self._file('new/report.pdf', b'new')
        dest = self._file('report.pdf', b'previous')
        copy = shutil.copy2

        def partial(path, target):
            if path == source:
                target.write_bytes(b'partial')
                raise OSError(errno.ENOSPC, 'full')
            return copy(path, target)

        with patch.object(Path, 'replace', side_effect=OSError(errno.EXDEV, 'device')), patch.object(
            shutil, 'copy2', side_effect=partial,
        ), self.assertRaises(OSError):
            documents._publish([source], [dest], source.parent)
        self.assertEqual(dest.read_bytes(), b'previous')

    def test_lock_wait_is_bounded_and_timeout_stops_the_process(self):
        self._office()
        source = self._file('sample.docx')
        with patch.object(documents, 'exclusive_file_lock', side_effect=TimeoutError), patch.object(
            _local.subprocess, 'Popen',
        ) as popen, self.assertRaises(ToolError) as error:
            documents.to_pdf([source], output_dir=self.root, timeout=1)
        self.assertEqual(error.exception.code, 'timeout')
        popen.assert_not_called()
        with patch.object(_local.subprocess, 'Popen') as popen, patch.object(_local, '_stop') as stop:
            process = popen.return_value.__enter__.return_value
            process.communicate.side_effect = subprocess.TimeoutExpired('office', 1)
            with self.assertRaises(ToolError) as error:
                documents.to_pdf([source], output_dir=self.root, timeout=1)
            self.assertEqual(error.exception.code, 'timeout')
            stop.assert_called_once_with(process)
            self.assertFalse(popen.call_args.kwargs['cwd'].exists())

    def test_missing_fonts_do_not_launch_a_conversion(self):
        self._office()
        (documents.font_directory() / 'LiberationSerif-Regular.ttf').write_bytes(b'')
        with patch.object(documents, '_run') as convert, self.assertRaises(ToolError) as error:
            documents.to_pdf([self._file('words.docx')], output_dir=self.root)
        self.assertEqual(error.exception.code, 'resource_missing')
        convert.assert_not_called()

    def test_refuses_ambiguous_names_and_unrestricted_arguments(self):
        files = [self._file('one/file.docx'), self._file('two/FILE.docx')]
        with patch.object(documents, '_run') as run:
            for paths in (files, [self._file('unknown.txt')], []):
                with self.assertRaises(ToolError) as error:
                    documents.to_pdf(paths, output_dir=self.root)
                self.assertEqual(error.exception.code, 'invalid_input')
            with self.assertRaises(ToolError):
                documents.to_png(files[0], output_dir=self.root, width='--help', height=10)
            run.assert_not_called()

    def test_tessdata_can_be_used_without_binary_and_checks_only_requested_languages(self):
        data = self._dictionaries()
        with patch.object(ocr, '_run') as run:
            self.assertEqual(ocr.tessdata(), data)
            (data / 'eng.traineddata').write_bytes(b'incomplete')
            self.assertEqual(ocr.tessdata(('rus',)), data)
            with self.assertRaises(ToolError) as error:
                ocr.tessdata()
            self.assertEqual(error.exception.code, 'resource_missing')
            with self.assertRaises(ToolError):
                ocr.tessdata(('../invalid',))
            run.assert_not_called()

    def test_ocr_uses_both_languages_and_local_environment(self):
        data = self._dictionaries()
        package = data.parent
        binary = self._file(package / ('tesseract.exe' if os.name == 'nt' else 'bin/tesseract'))
        self.assertEqual(ocr.tesseract_path(), binary)
        image = Mock(width=128, height=64)
        image.save.side_effect = lambda target, **kwargs: target.write(b'png')
        before = os.environ.copy()
        with patch.object(ocr, '_run', return_value=b'word') as run:
            self.assertEqual(ocr.page(image, single_character=True, characters='AB'), 'word')
            args, work, env = run.call_args.args
            self.assertIn('rus+eng', args)
            self.assertIn('tessedit_char_whitelist=AB', args)
            self.assertEqual(env['TESSDATA_PREFIX'], str(data))
            self.assertFalse(work.exists())
            self.assertEqual(run.call_args.kwargs['data'], b'png')
            with self.assertRaises(ToolError):
                ocr.page(image, characters='--help')
            run.assert_called_once()
        self.assertEqual(before, dict(os.environ))
        binary.write_bytes(b'placeholder')
        with self.assertRaises(ToolError):
            ocr.tesseract_path()

    def test_browser_refuses_driver_mismatch(self):
        with patch.object(browser, '_windows_version', return_value='151.0.10.1'), patch.object(
            browser, '_run', side_effect=lambda args, *unused: (
                b'ChromeDriver 152.0.10.1' if args[0] == 'driver' else b'Chrome 151.0.10.1'
            ),
        ), self.assertRaises(ToolError) as error:
            browser._check_pair('chrome', 'driver', self.root, {})
        self.assertEqual(error.exception.code, 'tool_incompatible')

    @unittest.skipUnless(os.name == 'posix', 'Библиотеки Linux')
    def test_browser_supplies_local_shared_libraries_to_the_child_only(self):
        chrome = self._file('chrome/chrome')
        library = self._file(package_dir(self.root, 'alsa') / 'lib/libasound.so.2')
        before = os.environ.copy()
        env = browser._environment(self.root, chrome, self.root)
        self.assertIn(str(library.parent), env['LD_LIBRARY_PATH'].split(os.pathsep))
        self.assertEqual(before, dict(os.environ))

    def test_browser_closes_after_consumer_error_and_after_failed_start(self):
        chrome = self._file('chrome')
        before = os.environ.copy()
        instance = Mock()
        with patch.object(browser, 'chrome_paths', return_value=(chrome, chrome)), patch.object(
            browser, '_check_pair', return_value='152.1.1.2',
        ), patch.object(browser, '_start', side_effect=[instance, ToolError('execution_failed', 'start')]) as start:
            with self.assertRaisesRegex(ValueError, 'consumer'):
                with browser.session(proxy_env='direct') as driver:
                    self.assertIs(driver, instance)
                    profile = start.call_args.args[2]
                    profile.mkdir()
                    self.assertEqual(start.call_args.args[3]['NO_PROXY'], '*')
                    raise ValueError('consumer')
            instance.quit.assert_called_once_with()
            self.assertFalse(profile.parent.exists())
            with self.assertRaises(ToolError):
                with browser.session():
                    self.fail('unexpected session')
            self.assertNotEqual(profile, start.call_args.args[2])
            self.assertFalse(start.call_args.args[2].parent.exists())
        self.assertEqual(before, dict(os.environ))

    @unittest.skipUnless(find_spec('selenium'), 'Нет Selenium')
    def test_browser_rejects_profile_and_binary_override(self):
        from selenium.webdriver import ChromeOptions

        for argument in ('--user-data-dir=outside', '--load-extension=outside'):
            options = ChromeOptions()
            options.add_argument(argument)
            with self.assertRaises(ToolError):
                browser._options(options, 'chrome', self.root)
        with self.assertRaises(ToolError):
            options = ChromeOptions()
            options.binary_location = 'outside'
            browser._options(options, 'chrome', self.root)
