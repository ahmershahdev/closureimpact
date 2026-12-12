from __future__ import annotations

import gzip
import socket
import struct

import pytest

from closureimpact.data import uploads

CSV = b"date,volume\r\n2022-11-10,125\r\n"


def test_csv_and_gzip_are_equivalent() -> None:
    assert uploads.prepare_psx_upload("test.csv", CSV).read() == CSV
    packed = gzip.compress(CSV)
    assert uploads.prepare_psx_upload("test.csv.gz", packed).read() == CSV


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("test.pdf", CSV, "gzip-compressed"),
        ("test.csv", b"", "nonempty"),
        ("test.csv", b"x" * (uploads.UPLOAD_BYTES + 1), "256 KiB"),
        ("test.csv.gz", CSV, "not a gzip"),
        ("test.csv.gz", gzip.compress(CSV)[:-4], "corrupt"),
        (
            "test.csv.gz",
            gzip.compress(b" " * (uploads.CSV_BYTES + 1)),
            "decompressed CSV exceeds",
        ),
        ("test.csv", gzip.compress(CSV), "gzip-compressed"),
        ("test.csv", b"\x00\xffbinary fixture", "well-formed UTF-8"),
        ("test.csv", b"date,volume\n2022-11-10,1,2", "Each row"),
        ("test.csv", b"date,volume\n2022-11-10,-5", "nonnegative"),
        ("test.csv", b"date,volume\n2022-11-10,1e999", "finite"),
        ("test.csv", b"date,volume\n2022-11-10,example text", "nonnegative"),
        ("test.csv", b"date,volume\n", "observation"),
    ],
)
def test_rejects_invalid_uploads(name: str, content: bytes, message: str) -> None:
    with pytest.raises(uploads.UploadError, match=message):
        uploads.prepare_psx_upload(name, content)


class Scanner:
    def __init__(self, reply: list[bytes]) -> None:
        self.reply = iter(reply)
        self.received = bytearray()

    def __enter__(self) -> Scanner:
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def sendall(self, data: bytes) -> None:
        self.received.extend(data)

    def recv(self, _: int) -> bytes:
        return next(self.reply, b"")


def test_scanner_receives_decompressed_data(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = Scanner([b"stream: ", b"OK\0"])
    monkeypatch.setattr(socket, "create_connection", lambda *_, **__: fake)
    assert uploads.prepare_psx_upload("input.csv.gz", gzip.compress(CSV), "scanner").read() == CSV
    assert fake.received == b"zINSTREAM\0" + struct.pack("!I", len(CSV)) + CSV + b"\0" * 4


@pytest.mark.parametrize(
    ("reply", "message"),
    [
        (b"stream: Inert-Test-Signature FOUND\0", "scanner rejected"),
        (b"stream: communication ERROR\0", "could not verify"),
        (b"", "could not verify"),
    ],
)
def test_scan_fails_closed(reply: bytes, message: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "create_connection", lambda *_, **__: Scanner([reply]))
    with pytest.raises(uploads.UploadError, match=message):
        uploads.prepare_psx_upload("input.csv", CSV, "scanner")


def test_scan_connection_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable(*_: object, **__: object) -> None:
        raise OSError("connection unavailable")

    monkeypatch.setattr(socket, "create_connection", unavailable)
    with pytest.raises(uploads.UploadError, match="temporarily unavailable"):
        uploads.prepare_psx_upload("input.csv", CSV, "scanner")
