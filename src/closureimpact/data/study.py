from __future__ import annotations

import argparse
import json
import tomllib
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from closureimpact.closures import Closure, Exchange, load_register, read_closures
from closureimpact.data import loader_for
from closureimpact.data.panel import MarketPanel


@dataclass(frozen=True, slots=True)
class StudyPanel:
    panel: MarketPanel
    events: tuple[Closure, ...]
    provenance: dict[str, dict[str, str | int]]


def _text(table: dict[str, object], field: str) -> str:
    value = table.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Set {field} in the study manifest")
    return value.strip()


def _source(table: dict[str, object], field: str) -> str:
    value = _text(table, field)
    url = urlparse(value)
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise ValueError(f"Use a public HTTPS link without credentials for {field}")
    return value


def _calendar(raw: bytes, dates: pd.DatetimeIndex) -> pd.Series[bool]:
    rows = pd.read_csv(BytesIO(raw), dtype=str)
    if list(rows.columns) != ["date", "is_open"] or not rows["is_open"].isin(["0", "1"]).all():
        raise ValueError("Use calendar columns date,is_open with 0 or 1")
    if rows["date"].tolist() != dates.strftime("%Y-%m-%d").tolist():
        raise ValueError("Each calendar must cover every manifest date once, in order")
    return pd.Series(rows["is_open"].eq("1").to_numpy(), index=dates)


def _local_file(root: Path, name: str, extension: str) -> Path:
    relative = Path(name)
    if relative.anchor or ".." in relative.parts or relative.suffix.lower() != extension:
        raise ValueError(f"Use a relative {extension} file inside the study directory")
    resolved = (root / relative).resolve(strict=True)
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise ValueError("Study files must stay inside the study directory")
    return resolved


def load_study(path: Path) -> StudyPanel:
    root = path.parent.resolve(strict=True)
    with _local_file(root, path.name, ".toml").open("rb") as stream:
        manifest = tomllib.load(stream)
    start, end = manifest.get("start"), manifest.get("end")
    if type(start) is not date or type(end) is not date or start > end:
        raise ValueError("Set valid start and end local dates in the study manifest")
    dates = pd.date_range(start, end, name="date")
    entries = manifest.get("markets")
    if not isinstance(entries, dict) or not entries or not set(entries) <= set(Exchange):
        raise ValueError("Supply market tables for PSX, TADAWUL, DFM or QSE")
    schedule = pd.DataFrame(index=dates)
    volume = pd.DataFrame(index=dates)
    provenance: dict[str, dict[str, str | int]] = {}
    published = {
        (event.exchange, event.date): event
        for market in entries
        for event in load_register(Exchange(market))
        if start <= event.date <= end
    }
    if "closures" in manifest:
        raw = _local_file(root, _text(manifest, "closures"), ".csv").read_bytes()
        for event in read_closures(raw.decode("utf-8-sig").splitlines()):
            if event.exchange not in entries or not start <= event.date <= end:
                raise ValueError(
                    "Local closure records must belong to the declared markets and dates"
                )
            key = (event.exchange, event.date)
            if key in published and published[key] != event:
                raise ValueError(f"Local closure conflicts with the published notice for {key}")
            published[key] = event

    for market, settings in sorted(entries.items()):
        if not isinstance(settings, dict) or settings.get("authorized") is not True:
            raise ValueError(f"{market} requires an explicit authorization declaration")
        _text(settings, "permission_reference")
        source = _source(settings, "source_url")
        calendar_source = _source(settings, "calendar_source_url")
        terms = _source(settings, "terms_url")
        segment = _text(settings, "segment")
        if settings.get("unit") != "shares":
            raise ValueError(f"{market} must use daily shares for one cash equities market segment")
        calendar_raw = _local_file(root, _text(settings, "calendar"), ".csv").read_bytes()
        volume_raw = _local_file(root, _text(settings, "volume"), ".csv").read_bytes()
        calendar = _calendar(calendar_raw, dates)
        observations = loader_for(Exchange(market)).load(BytesIO(volume_raw)).reindex(dates)
        closed_dates = [pd.Timestamp(day) for exchange, day in published if exchange == market]
        if calendar.loc[closed_dates].any():
            raise ValueError(f"{market} calendar marks a reviewed closure open")
        if (observations.fillna(0).gt(0) & ~calendar).any():
            raise ValueError(f"{market} has positive volume on a closed date")
        schedule[market] = calendar
        volume[market] = observations.where(calendar)
        provenance[market] = {
            "source_url": source,
            "terms_url": terms,
            "calendar_source_url": calendar_source,
            "segment": segment,
            "unit": "shares",
            "volume_sha256": sha256(volume_raw).hexdigest(),
            "calendar_sha256": sha256(calendar_raw).hexdigest(),
            "open_sessions": int(calendar.sum()),
            "missing_sessions": int((calendar & observations.isna()).sum()),
            "zero_volume_sessions": int((calendar & observations.eq(0)).sum()),
        }

    events = tuple(sorted(published.values(), key=lambda row: (row.date, row.exchange)))
    return StudyPanel(MarketPanel(volume, schedule), events, provenance)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate an authorized local market data manifest"
    )
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        study = load_study(args.manifest)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    summary = {
        "start": study.panel.volume.index[0].date().isoformat(),
        "end": study.panel.volume.index[-1].date().isoformat(),
        "reviewed_closure_days": len(study.events),
        "markets": study.provenance,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
