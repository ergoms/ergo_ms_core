from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

import _bootstrap  # noqa: F401

from packages.installers import ffmpeg, silero_models, video_models, vosk
from packages.installer import is_installed
from packages.registry import get_package
from project_layout import cache_tmp_dir, ensure_dir, package_dir
from runtime_requirements.phase import PHASE
from core.shared.tools import events, video
from core.shared.tools import video_models as speech


class VideoToolTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix='video_tools_', dir=ensure_dir(cache_tmp_dir(video.ROOT)))
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        log = patch.object(events, 'record')
        self.log = log.start()
        self.addCleanup(log.stop)

    def test_marker_alone_is_not_an_installation(self):
        spec = get_package(self.root, 'ffmpeg')
        encoder, probe = video.binary_paths(self.root)
        encoder.parent.mkdir(parents=True)
        encoder.write_bytes(b'ffmpeg')
        encoder.chmod(0o755)
        self.assertFalse(is_installed(self.root, spec))
        with patch.object(subprocess, 'run') as command, self.assertRaises(video.VideoToolError):
            video.check_ffmpeg(self.root)
        command.assert_not_called()
        probe.write_bytes(b'ffprobe')
        self.assertTrue(is_installed(self.root, spec))

    def test_wrong_version_or_missing_capability_is_not_ready(self):
        pair = video.binary_paths(self.root)
        pair[0].parent.mkdir(parents=True)
        for binary in pair:
            binary.write_bytes(b'binary')
            binary.chmod(0o755)
        with patch.object(video, '_run', side_effect=[
            b'ffmpeg version n8.1.1 ', b'ffprobe version n8.1.2 ',
        ]), self.assertRaises(video.VideoToolError) as error:
            video.check_ffmpeg(self.root)
        self.assertEqual(error.exception.code, 'version_mismatch')
        with patch.object(video, '_run', side_effect=[
            b'ffmpeg version n8.1.1 ', b'ffprobe version n8.1.1 ', b' A... aac ',
        ]), self.assertRaises(video.VideoToolError) as error:
            video.check_ffmpeg(self.root)
        self.assertEqual(error.exception.code, 'resource_missing')

    def test_publish_keeps_other_files_and_restores_pair_on_failure(self):
        paths = video.binary_paths(self.root)
        paths[0].parent.mkdir(parents=True)
        vendor = package_dir(self.root, 'ffmpeg') / 'other' / 'weights'
        vendor.parent.mkdir()
        vendor.write_bytes(b'data')
        payload = self.root / 'payload'
        (payload / 'bin').mkdir(parents=True)
        for path in paths:
            (payload / 'bin' / path.name).write_bytes(b'new')
            path.write_bytes(b'original')
        with patch.object(ffmpeg, '_check_files'), patch.object(ffmpeg, 'check_ffmpeg', side_effect=OSError):
            with self.assertRaises(OSError):
                ffmpeg._publish(self.root, payload)
        self.assertEqual([path.read_bytes() for path in paths], [b'original'] * 2)
        with patch.object(ffmpeg, '_check_files'), patch.object(ffmpeg, 'check_ffmpeg'):
            ffmpeg._publish(self.root, payload)
        self.assertEqual([path.read_bytes() for path in paths], [b'new'] * 2)
        self.assertEqual(vendor.read_bytes(), b'data')

    def test_installers_refuse_runtime_even_with_force(self):
        with patch.dict(os.environ, {PHASE: ''}):
            for installer in (ffmpeg.install, silero_models.install, vosk.install):
                with self.subTest(installer=installer), self.assertRaises(SystemExit):
                    installer(self.root, force=True)
            with self.assertRaises(SystemExit):
                video_models.run(self.root, 'install', 'fr_v3_fr', force=True)
        self.assertFalse(list(self.root.iterdir()))

    def test_voice_errors_do_not_record_text_or_speaker(self):
        with self.assertRaises(video.VideoToolError):
            speech.synthesize(None, ' ', language='fr', speaker='private-voice', module='example', job_id='job-1')
        self.assertEqual(self.log.call_args.args, ('speech.synthesize', 'error'))
        self.assertEqual(self.log.call_args.kwargs['reason'], 'invalid_input')
        self.assertNotIn('private-voice', str(self.log.call_args))

    def test_empty_markers_are_not_weights(self):
        name = speech.voice_name('fr')
        voice = speech.model_path(self.root, name)
        voice.parent.mkdir(parents=True)
        (voice.parent / 'config.json').write_text('{}')
        (voice.parent / '.ready').touch()
        with patch.object(speech, 'record'), patch.object(speech, '_read_voice') as read:
            with self.assertRaises(FileNotFoundError):
                speech.load_voice('fr', root=self.root)
            read.assert_not_called()
        self.assertFalse(video_models._record(self.root, name, {})['ready'])
        for directory in ('am', 'graph', 'ivector', 'conf'):
            (speech.model_path(self.root, speech.VOSK_MODEL) / directory).mkdir(parents=True)
        self.assertFalse(video_models._record(self.root, speech.VOSK_MODEL, {})['ready'])
        with self.assertRaises(ValueError):
            speech.model_path(self.root, '../escape')

    def test_missing_models_and_disabled_modules_do_not_trigger_download(self):
        module = self.root / 'modules' / 'example'
        (module / 'api').mkdir(parents=True)
        (module / 'api/apps.py').touch()
        (module / 'runtime_requirements.yaml').write_text(
            'module: example\nschema_version: 2\nmodels:\n  - {provider: speech, name: fr_v3_fr}\n',
            encoding='utf-8',
        )
        with patch.dict(os.environ, {'DISABLED_MODULES': '', 'MODULE_RUNTIME': 'monolith'}), \
                patch.object(video_models, 'download_verified') as download:
            models = video_models.run(self.root, 'list')['models']
            self.assertEqual(len(models), 1)
            self.assertFalse(models[0]['ready'])
            self.assertEqual(models[0]['source_module'], 'example')
            with patch.dict(os.environ, {'DISABLED_MODULES': 'example'}):
                self.assertEqual(video_models.run(self.root, 'list'), {'models': []})
            download.assert_not_called()

    def test_legacy_voice_is_copied_only_during_setup(self):
        name = speech.voice_name('fr')
        legacy = speech.legacy_voice(self.root, name)
        legacy.parent.mkdir(parents=True)
        legacy.write_bytes(b'known fixture')
        digest = hashlib.sha256(legacy.read_bytes()).hexdigest()
        with patch.dict(speech.VOICE_HASHES, {name: digest}), \
                patch.object(video_models, '_read_voice') as read, \
                patch.object(video_models, 'download_verified') as download:
            self.assertEqual(video_models._record(self.root, name, {})['reason'], 'model_migration_required')
            with patch.dict(os.environ, {PHASE: 'setup'}):
                video_models._install_voice(self.root, name)
                video_models._install_voice(self.root, name)
            download.assert_not_called()
            read.assert_called_once()
            self.assertTrue(video_models._record(self.root, name, {})['ready'])
            self.assertEqual(legacy.read_bytes(), b'known fixture')

    def test_unsafe_parameters_and_failed_output_leave_previous_result(self):
        source = self.root / 'input.mp4'
        source.touch()
        output = self.root / 'prior.mp4'
        output.write_bytes(b'prior')
        with patch.object(video, 'check_ffmpeg', return_value='8.1'), patch.object(video, '_run') as run:
            with self.assertRaises(video.VideoToolError):
                video.mix_audio(source, output, original_volume='1,anull')
            with self.assertRaises(video.VideoToolError):
                video.probe('https://invalid.invalid/file.mp4')
            run.assert_not_called()
            run.side_effect = video.VideoToolError('timeout', 'timeout')
            with self.assertRaises(video.VideoToolError):
                video.mix_audio(source, output, original_volume=0.5)
            self.assertEqual(output.read_bytes(), b'prior')
            self.assertEqual(self.log.call_args.kwargs['reason'], 'timeout')
            self.assertNotIn(str(source), str(self.log.call_args_list))

    @unittest.skipUnless(all(path.is_file() for path in video.binary_paths()), 'Нет локальной поставки FFmpeg')
    def test_local_clip_metadata_audio_subtitles_and_mix(self):
        clip = self.root / 'тестовый ролик.mp4'
        subprocess.run(
            [str(video.binary_paths()[0]), '-nostdin', '-loglevel', 'error', '-f', 'lavfi',
             '-i', 'color=black:s=128x96:r=10:d=1', '-f', 'lavfi', '-i', 'anullsrc=d=1',
             '-c:v', 'libx264', '-c:a', 'aac', str(clip)],
            check=True, timeout=30,
        )
        metadata = video.probe(clip)
        self.assertEqual(metadata['streams'][0]['width'], 128)
        self.assertAlmostEqual(float(metadata['format']['duration']), 1.0, places=1)
        audio = self.root / 'mono.wav'
        video.extract_audio(clip, audio)
        with wave.open(str(audio)) as track:
            self.assertEqual((track.getnchannels(), track.getframerate(), track.getsampwidth()), (1, 44100, 2))
        text = self.root / "l'été, 1.srt"
        text.write_text('1\n00:00:00,000 --> 00:00:00,900\nBonjour\n\n', encoding='utf-8')
        subtitled = self.root / 'subtitled.mp4'
        video.burn_subtitles(clip, text, subtitled, style={'FontSize': 24, 'PrimaryColour': '&HFFFFFF&'})
        mixed = self.root / 'mixed.mp4'
        video.mix_audio(subtitled, mixed, original_volume=0.4, overlay=audio, overlay_volume=0.6)
        result = video.probe(mixed)
        self.assertEqual([s['codec_name'] for s in result['streams']], ['h264', 'aac'])
        self.assertAlmostEqual(float(result['format']['duration']), 1.0, places=1)
