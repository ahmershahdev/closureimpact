from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date
from functools import partial
from itertools import groupby
from math import expm1
from pathlib import Path

import pandas as pd

from closureimpact._paths import data_file, output_directory
from closureimpact.checks.multiple import holm_adjust
from closureimpact.checks.placebos import leave_one_donor_out
from closureimpact.checks.results import ResultInput, results_table
from closureimpact.closures import Closure
from closureimpact.closures.notice import notice_band, summarize_notice_groups
from closureimpact.data.study import StudyPanel, load_study
from closureimpact.estimators.comparison import DifferenceInDifferences
from closureimpact.estimators.event_study import forecast_contrast
from closureimpact.estimators.synthetic import SyntheticControl

BASELINE = 40
HORIZONS = (3, 10)
MARGIN = max(HORIZONS)


@dataclass(frozen=True, slots=True)
class Episode:
    notice: Closure
    days: tuple[date, ...]

    @property
    def name(self) -> str:
        return f"{self.notice.exchange}-{self.days[0].isoformat()}"


@dataclass(frozen=True, slots=True)
class StudyResults:
    episodes: pd.DataFrame
    comparisons: pd.DataFrame
    spillovers: pd.DataFrame
    notice_groups: pd.DataFrame
    unavailable: pd.DataFrame


def _episodes(study: StudyPanel) -> list[Episode]:
    def identity(event: Closure) -> tuple[str, str, str, date, str]:
        return event.exchange, event.kind, event.reason, event.announced_on, event.source_url

    episodes: list[Episode] = []
    for _, records in groupby(sorted(study.events, key=identity), key=identity):
        notice, *remaining = sorted(records, key=lambda row: row.date)
        days = [notice.date]
        schedule = study.panel.scheduled[notice.exchange]
        for event in remaining:
            if schedule.loc[days[-1].isoformat() : event.date.isoformat()].any():
                episodes.append(Episode(notice, tuple(days)))
                notice, days = event, []
            days.append(event.date)
        episodes.append(Episode(notice, tuple(days)))
    return sorted(episodes, key=lambda row: (row.days[0], row.notice.exchange))


def _pack(dates: pd.DatetimeIndex, episode: Episode) -> tuple[pd.DatetimeIndex, ...]:
    before = dates[dates < pd.Timestamp(episode.days[0])]
    after = dates[dates > pd.Timestamp(episode.days[-1])][:MARGIN]
    baseline, pre = before[-(BASELINE + MARGIN) : -MARGIN], before[-MARGIN:]
    if (len(baseline), len(pre), len(after)) != (BASELINE, MARGIN, MARGIN):
        raise ValueError("Insufficient shared sessions for the fixed baseline and both horizons")
    return baseline, pre, after


def _ready_donors(study: StudyPanel, episode: Episode) -> list[str]:
    schedule = study.panel.scheduled
    return [
        market
        for market in schedule.columns
        if market != episode.notice.exchange
        and schedule.loc[list(pd.to_datetime(episode.days)), market].all()
    ]


def _spillovers(
    study: StudyPanel, episodes: list[Episode]
) -> tuple[pd.DataFrame, dict[str, bool | None]]:
    output: list[dict[str, object]] = []
    probabilities: dict[tuple[str, str], float] = {}
    for episode in episodes:
        for market in _ready_donors(study, episode):
            panel = study.panel
            series = panel.volume.loc[panel.scheduled[market], market]
            before = series.loc[series.index < pd.Timestamp(episode.days[0])]
            baseline = before.iloc[-(BASELINE + MARGIN) : -MARGIN]
            during = series.loc[list(pd.to_datetime(episode.days))]
            row: dict[str, object] = {"case": episode.name, "donor": market}
            try:
                if len(baseline) != BASELINE:
                    raise ValueError("Insufficient donor baseline")
                estimate = forecast_contrast(baseline, during)
                low, high = estimate.interval()
                effect = estimate.log_effect
                probabilities[episode.name, market] = estimate.p_value()
                row.update(
                    effect_percent=100 * expm1(effect),
                    lower_95_percent=100 * expm1(low),
                    upper_95_percent=100 * expm1(high),
                    status="estimated",
                )
            except ValueError as error:
                row["status"] = str(error)
            output.append(row)
    corrected = holm_adjust(probabilities)
    checks = {}
    for episode in episodes:
        p_values = [p for (case, _), p in corrected.items() if case == episode.name]
        expected = len(_ready_donors(study, episode))
        checks[episode.name] = (
            False
            if any(p <= 0.05 for p in p_values)
            else True
            if expected > 0 and len(p_values) == expected
            else None
        )
    for row in output:
        row["holm_p_value"] = corrected.get((str(row["case"]), str(row["donor"])))
    return pd.DataFrame(
        output,
        columns=[
            "case",
            "donor",
            "effect_percent",
            "lower_95_percent",
            "upper_95_percent",
            "status",
            "holm_p_value",
        ],
    ), checks


def _comparison_dates(
    study: StudyPanel, episode: Episode, episodes: list[Episode], donors: list[str]
) -> tuple[pd.DatetimeIndex, ...]:
    notice = episode.notice
    if not donors:
        raise ValueError("No comparison exchange was open for every recorded closure day")
    target = notice.exchange.value
    index = study.panel.scheduled.index
    if not isinstance(index, pd.DatetimeIndex):
        raise ValueError("Study schedules must be indexed by local dates")
    common = index[study.panel.scheduled[[target, *donors]].all(axis=1)]
    baseline, pre, post = _pack(common, episode)
    if any(
        other.name != episode.name
        and other.notice.exchange == notice.exchange
        and other.days[0] <= post[-1].date()
        and other.days[-1] >= baseline[0].date()
        for other in episodes
    ):
        raise ValueError("Another reviewed target closure overlaps the study window")
    return baseline, pre, post


def analyze(study: StudyPanel) -> StudyResults:
    episodes = _episodes(study)
    spillovers, spillover_checks = _spillovers(study, episodes)
    estimates: list[ResultInput] = []
    unavailable: list[dict[str, str | int]] = []
    groups: list[dict[str, str | float | int]] = []
    by_model: dict[tuple[str, int], dict[Closure, float]] = {}
    episode_rows = []
    for episode in episodes:
        notice = episode.notice
        target = notice.exchange.value
        donors = _ready_donors(study, episode)
        episode_rows.append(
            {
                "case": episode.name,
                "exchange": notice.exchange,
                "first_closed": notice.date,
                "last_closed": episode.days[-1],
                "closed_sessions": len(episode.days),
                "announced_on": notice.announced_on,
                "kind": notice.kind,
                "notice_days": notice.notice_days,
                "notice_band": notice_band(notice),
                "reason": notice.reason,
                "source_url": notice.source_url,
                "donors": ", ".join(donors),
            }
        )
        try:
            baseline, pre, post = _comparison_dates(study, episode, episodes, donors)
        except ValueError as error:
            unavailable.append(
                {"case": episode.name, "method": "all", "horizon": 0, "reason": str(error)}
            )
            continue

        for horizon in HORIZONS:
            selected = baseline.append(pre[-horizon:]).append(post[:horizon])
            volumes = study.panel.volume.loc[selected, [target, *donors]]
            for model, factory in (
                ("difference-in-differences", DifferenceInDifferences),
                ("synthetic-control", SyntheticControl),
            ):
                method = f"{model}/{horizon}"
                try:
                    configured = partial(factory, baseline_sessions=BASELINE, window=horizon)
                    fitted = configured().fit(volumes[target], notice.date, donors=volumes[donors])
                    diagnostics = fitted.diagnostics()
                    try:
                        removed = leave_one_donor_out(
                            configured, volumes[target], notice.date, volumes[donors]
                        )
                    except ValueError:
                        removed = {}
                    checks: dict[str, bool | None] = {
                        "closure-day donor anomalies": spillover_checks[episode.name],
                        "leave one donor out": (
                            max(abs(value - fitted.effect()) for value in removed.values()) <= 0.10
                            if removed
                            else None
                        ),
                    }
                    if isinstance(fitted, DifferenceInDifferences):
                        checks["pre-trend"] = diagnostics["pretrend_p_value"] >= 0.05
                    else:
                        checks["held-out donor fit"] = diagnostics["calibration_rmse"] <= 0.10
                    estimates.append(
                        ResultInput(
                            episode.name,
                            method,
                            fitted.effect(),
                            fitted.interval(),
                            fitted.p_value(),
                            checks,
                        )
                    )
                    by_model.setdefault((model, horizon), {})[notice] = fitted.effect()
                except ValueError as error:
                    unavailable.append(
                        {
                            "case": episode.name,
                            "method": model,
                            "horizon": horizon,
                            "reason": str(error),
                        }
                    )

    for (method, horizon), effects in by_model.items():
        for group in summarize_notice_groups(effects):
            groups.append(
                {
                    "method": method,
                    "horizon": horizon,
                    "kind": group.kind,
                    "notice_band": group.notice,
                    "episodes": group.closures,
                    "geometric_mean_effect_percent": 100 * expm1(group.mean_log_effect),
                }
            )
    comparisons = results_table(estimates)
    methods = comparisons["method"].astype("string")
    comparisons["horizon"] = methods.str.rsplit("/", n=1).str[-1].astype(int)
    comparisons["method"] = methods.str.split("/").str[0]
    return StudyResults(
        pd.DataFrame(
            episode_rows,
            columns=[
                "case",
                "exchange",
                "first_closed",
                "last_closed",
                "closed_sessions",
                "announced_on",
                "kind",
                "notice_days",
                "notice_band",
                "reason",
                "source_url",
                "donors",
            ],
        ),
        comparisons,
        spillovers,
        pd.DataFrame(
            groups,
            columns=[
                "method",
                "horizon",
                "kind",
                "notice_band",
                "episodes",
                "geometric_mean_effect_percent",
            ],
        ),
        pd.DataFrame(unavailable, columns=["case", "method", "horizon", "reason"]),
    )


def write_study(study: StudyPanel, output: Path) -> StudyResults:
    results = analyze(study)
    output = output_directory(output)
    for name, table in (
        ("episodes", results.episodes),
        ("comparisons", results.comparisons),
        ("spillovers", results.spillovers),
        ("notice-groups", results.notice_groups),
        ("unavailable", results.unavailable),
    ):
        table.to_csv(data_file(output, f"{name}.csv", ".csv", exists=False), index=False)
    data_file(output, "provenance.json", ".json", exists=False).write_text(
        json.dumps(study.provenance, indent=2) + "\n", encoding="utf-8"
    )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare planned and surprise closure episodes")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        results = write_study(load_study(args.manifest), args.output)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"{len(results.episodes)} episodes and {len(results.comparisons)} fitted comparisons")


if __name__ == "__main__":
    main()
