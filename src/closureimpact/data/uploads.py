from __future__ import annotations

import csv
import gzip
import math
import re
import socket
from io import BytesIO, StringIO
from struct import pack
from zlib import error as CompressionError

UPLOAD_BYTES = 256 * 1024
CSV_BYTES = 512 * 1024
GZIP_MAGIC = b"\x1f\x8b"
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
SCAN_PORT = 3310


class UploadError(ValueError):
    pass


def _unpack(name: str, content: bytes) -> bytes:
    if not content or len(content) > UPLOAD_BYTES:
        raise UploadError("Upload a nonempty file no larger than 256 KiB.")
    lower = name.lower()
    if lower.endswith(".csv.gz"):
        if not content.startswith(GZIP_MAGIC):
            raise UploadError("This file is not a gzip-compressed CSV.")
        try:
            with gzip.GzipFile(fileobj=BytesIO(content)) as stream:
                decoded = stream.read(CSV_BYTES + 1)
        except (OSError, EOFError, CompressionError) as error:
            raise UploadError("The gzip file is incomplete or corrupt.") from error
        if len(decoded) > CSV_BYTES:
            raise UploadError("The decompressed CSV exceeds 512 KiB.")
        if not decoded:
            raise UploadError("The compressed CSV is empty.")
        return decoded
    if not lower.endswith(".csv") or content.startswith(GZIP_MAGIC):
        raise UploadError("Upload a CSV or a gzip-compressed .csv.gz file.")
    return content


def _scan(content: bytes, host: str) -> None:
    try:
        with socket.create_connection((host, SCAN_PORT), timeout=3) as connection:
            connection.sendall(b"zINSTREAM\0")
            connection.sendall(pack("!I", len(content)) + content + b"\0\0\0\0")
            response = bytearray()
            while len(response) < 512 and b"\0" not in response:
                fragment = connection.recv(512 - len(response))
                if not fragment:
                    break
                response.extend(fragment)
    except OSError as error:
        raise UploadError(
            "The malware scanner is temporarily unavailable. Try again later."
        ) from error
    if response == b"stream: OK\0":
        return
    if response.endswith(b" FOUND\0"):
        raise UploadError("The malware scanner rejected this file.")
    raise UploadError("The malware scanner could not verify this file.")


def _validate_csv(content: bytes) -> None:
    try:
        reader = csv.reader(StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
        if next(reader, None) != ["date", "volume"]:
            raise UploadError("Use a UTF-8 CSV with the columns date,volume.")
        rows = 0
        for row in reader:
            if not row:
                continue
            if len(row) != 2 or not DATE.fullmatch(row[0]):
                raise UploadError("Each row must contain a YYYY-MM-DD date and one volume.")
            value = row[1].strip()
            if len(value) > 40 or not NUMBER.fullmatch(value):
                raise UploadError("Volume must be a finite, nonnegative number.")
            volume = float(value)
            if not math.isfinite(volume) or volume < 0:
                raise UploadError("Volume must be a finite, nonnegative number.")
            rows += 1
        if not rows:
            raise UploadError("The CSV must contain at least one observation.")
    except (UnicodeDecodeError, csv.Error) as error:
        raise UploadError("This file is not a well-formed UTF-8 CSV.") from error


def prepare_psx_upload(name: str, content: bytes, scanner_host: str | None = None) -> BytesIO:
    decoded = _unpack(name, content)
    if scanner_host:
        _scan(decoded, scanner_host)
    _validate_csv(decoded)
    return BytesIO(decoded)
