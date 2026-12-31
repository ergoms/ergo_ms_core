"""Export with installed llama.cpp only. Automatic installation in library exporters is prohibited."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile

from core.deployment.project_layout import cache_tmp_dir, package_dir
from ._local import ROOT, ToolError, child_env, operation


def paths(folder):
    quantizer = folder / ('llama-quantize.exe' if os.name == 'nt' else 'llama-quantize')
    converter = folder / 'convert_hf_to_gguf.py'
    if any(not p.is_file() or p.is_symlink() for p in (converter, quantizer)):
        raise ToolError('tool_missing', 'Экспорт GGUF требует пакета llama-cpp при обновлении системы.')
    return converter, quantizer


def _run(args, work, timeout):
    env = child_env(work)
    env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1', PIP_NO_INDEX='1')
    try:
        subprocess.run(args, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=timeout, check=True)
    except subprocess.TimeoutExpired as exc:
        raise ToolError('timeout', 'Превышено время экспорта GGUF') from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise ToolError('tool_incompatible', 'Не удалось запустить локальный конвертер GGUF') from exc


def probe(folder):
    converter, quantizer = paths(folder)
    _run([sys.executable, '-B', str(converter), '--help'], folder.parent, 45)
    _run([str(quantizer), '--help'], folder.parent, 15)


def export(model, tokenizer, *, module, root=ROOT):
    """The merged checkpoint is temporary. Caller transfers ownership of GGUF to the artifact store."""
    with operation('model.to_gguf', 'llama-cpp', module, ''):
        converter, quantizer = paths(package_dir(root, 'llama-cpp'))
        parent = cache_tmp_dir(root)
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent, prefix='gguf-') as tmp:
            work = Path(tmp)
            merged = work / 'merged'
            model.save_pretrained_merged(str(merged), tokenizer, save_method='merged_16bit')
            raw, final = work / 'source.gguf', work / 'result.gguf'
            _run([sys.executable, '-B', str(converter), str(merged), '--outfile', str(raw), '--outtype', 'f16'],
                 work, 3600)
            _run([str(quantizer), str(raw), str(final), 'Q4_K_M'], work, 3600)
            if not final.is_file():
                raise ToolError('invalid_output', 'Конвертер не вернул GGUF')
            return final.replace(parent / (work.name + '.gguf'))
