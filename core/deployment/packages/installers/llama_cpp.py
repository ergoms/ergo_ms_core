"""Install a release operator's verified llama.cpp bundle, without building code in a worker."""

import argparse
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / 'core/deployment')]

from core.shared.tools.gguf import paths, probe  # noqa: E402
from packages.archive import download_verified, extract_archive, publish_package  # noqa: E402
from project_layout import cache_downloads_dir, cache_tmp_dir, ensure_dir, package_dir  # noqa: E402
from runtime_requirements.phase import require_installation  # noqa: E402


def main():
    require_installation()
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    checksum = os.getenv('ERGO_LLAMA_CPP_SHA256', '').lower()
    url = os.getenv('ERGO_LLAMA_CPP_ARCHIVE', '')
    if not re.fullmatch('[a-f0-9]{64}', checksum) or not url.startswith(('https://', 'file://')):
        parser.error('Для llama-cpp нужны ERGO_LLAMA_CPP_ARCHIVE и ERGO_LLAMA_CPP_SHA256')
    dest = ensure_dir(cache_downloads_dir(root)) / f'llama-cpp-{checksum}.zip'
    archive = download_verified(url, dest, sha256=checksum, archive_type='zip', refresh=args.force)
    with tempfile.TemporaryDirectory(dir=ensure_dir(cache_tmp_dir(root))) as work:
        staged = Path(work) / 'bundle'
        extract_archive(archive, staged, 'zip')
        _, quantizer = paths(staged)
        if os.name != 'nt':
            quantizer.chmod(0o755)
        probe(staged)
        (staged / 'VERSION').write_text(checksum, encoding='ascii')
        publish_package(root, staged, package_dir(root, 'llama-cpp'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
