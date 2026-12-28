"""Формат тела страницы в core_parsed_page."""

from backports import zstd

# Прежние страницы — текст без NUL в начале. Версию проверяем до распаковки.
_SIGNATURE = b'\x00ERGOZ'
_TAG = _SIGNATURE + b'\x01'
HEADER_SIZE = len(_TAG) + 18  # максимальный размер заголовка кадра Zstandard
_OPTIONS = {
    zstd.CompressionParameter.compression_level: 9,
    zstd.CompressionParameter.content_size_flag: 1,
    zstd.CompressionParameter.checksum_flag: 1,
}


def is_encoded(data: bytes) -> bool:
    if data.startswith(_TAG):
        return True
    if data.startswith(_SIGNATURE):
        raise ValueError('Неизвестная версия формата страницы')
    return False


def encode_page(body: bytes) -> bytes:
    return _TAG + zstd.compress(body, options=_OPTIONS)


def decoded_size(header: bytes, stored_size: int) -> int:
    if not is_encoded(header):
        return stored_size
    size = zstd.get_frame_info(header[len(_TAG):]).decompressed_size
    if size is None or size > 1_073_741_823:
        raise ValueError('Недопустимый размер страницы PostgreSQL')
    return size


def decode_page(data: bytes) -> bytes:
    if not is_encoded(data):
        return data
    expected = decoded_size(data[:HEADER_SIZE], len(data))
    decoder = zstd.ZstdDecompressor()
    body = decoder.decompress(memoryview(data)[len(_TAG):], max_length=expected + 1)
    if not decoder.eof or decoder.unused_data or len(body) != expected:
        raise ValueError('Повреждённое тело страницы Zstandard')
    return body
