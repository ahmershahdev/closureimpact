import csv
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date as Date
from enum import StrEnum
from importlib.resources import files
from urllib.parse import urlparse


class Exchange(StrEnum):
    DFM = "DFM"
    PSX = "PSX"
    QSE = "QSE"
    TADAWUL = "TADAWUL"


class ClosureKind(StrEnum):
    PLANNED = "planned"
    SURPRISE = "surprise"


@dataclass(frozen=True, slots=True)
class Closure:
    exchange: Exchange
    date: Date
    announced_on: Date
    reason: str
    kind: ClosureKind
    source_url: str

    def __post_init__(self) -> None:
        if self.announced_on > self.date:
            raise ValueError("Announcement cannot be after the closure")
        if not self.reason.strip():
            raise ValueError("Closure reason is required")
        source = urlparse(self.source_url)
        if source.scheme != "https" or not source.hostname:
            raise ValueError("Closure needs a public HTTPS source")

    @property
    def notice_days(self) -> int:
        return (self.date - self.announced_on).days


def read_closures(source: Iterable[str]) -> tuple[Closure, ...]:
    reader = csv.DictReader(source)
    required = {"exchange", "date", "announced_on", "reason", "kind", "source_url"}
    if reader.fieldnames is None or set(reader.fieldnames) != required:
        raise ValueError("Unexpected closure register columns")
    closures = [
        Closure(
            Exchange(row["exchange"]),
            Date.fromisoformat(row["date"]),
            Date.fromisoformat(row["announced_on"]),
            row["reason"],
            ClosureKind(row["kind"]),
            row["source_url"],
        )
        for row in reader
    ]
    keys = {(event.exchange, event.date) for event in closures}
    if len(keys) != len(closures):
        raise ValueError("Multiple closure records for the same exchange and date")
    return tuple(sorted(closures, key=lambda event: (event.exchange, event.date)))


def load_register(exchange: Exchange) -> tuple[Closure, ...]:
    resource = files(__package__).joinpath(f"{exchange.value.lower()}.csv")
    with resource.open(encoding="utf-8") as source:
        closures = read_closures(source)
    if any(event.exchange != exchange for event in closures):
        raise ValueError(f"Register contains an exchange other than {exchange}")
    return closures
