"""Закрытый перечень операций. Установщики и системные программы сюда не входят."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tool:
    operations: tuple[str, ...]
    kind: str = 'program'
    languages: tuple[str, ...] = ()


TOOLS = {
    'libreoffice': Tool(('document.to_pdf', 'document.to_docx', 'document.to_png')),
    'tesseract': Tool(('ocr.page', 'ocr.tessdata'), languages=('rus', 'eng')),
    'chrome-for-testing': Tool(('browser.session',)),
    'llama-cpp': Tool(('model.to_gguf',)),
    'ffmpeg': Tool(('media.probe', 'media.transcode')),
    'silero-models': Tool(('speech.synthesize',), 'resource'),
    'ollama': Tool(('model.chat', 'model.embed'), 'service'),
    'pgvector': Tool(('database.vector',), 'database'),
    'pg_trgm': Tool(('database.trigram',), 'database'),
}
