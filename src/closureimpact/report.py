from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from mkdocs.commands.build import build
from mkdocs.config import load_config

from closureimpact.benchmark import SCENARIOS, build_benchmark
from closureimpact.robustness import demo_results, psx_results


def plot_estimates(results: pd.DataFrame, output: Path) -> None:
    figure = Figure(figsize=(10, max(2.2, 0.56 * len(results) + 1.6)), layout="constrained")
    FigureCanvasAgg(figure)
    ax = figure.subplots()
    positions = list(range(len(results)))
    colors = {"failed": "#ac3e43", "inconclusive": "#775600", "passed": "#235aac"}
    labels = []
    for position, row in enumerate(results.to_dict(orient="records")):
        effect, lower, upper = (
            row[key]
            for key in (
                "effect_percent",
                "lower_95_percent",
                "upper_95_percent",
            )
        )
        status = row["check_status"]
        ax.errorbar(
            effect,
            position,
            xerr=[[effect - lower], [upper - effect]],
            fmt="o",
            color=colors[status],
            capsize=4,
        )
        labels.append(f"{row['case']} · {row['method']} · {status}")
    ax.set_yticks(positions, labels)
    ax.invert_yaxis()
    ax.axvline(0, linestyle="--", color="#7b8595", linewidth=1)
    ax.set_xlabel("Volume difference from forecast (%)")
    ax.set_title("Estimates and 95% prediction intervals")
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=140, metadata={"Software": "ClosureImpact"})


def _section(title: str, results: pd.DataFrame, name: str, assets: Path) -> str:
    plot_estimates(results, assets / f"{name}.png")
    results.to_csv(assets / f"{name}.csv", index=False)
    return (
        f"## {title}\n\n"
        f"![Forest plot of estimates. See the CSV for exact values.](figures/{name}.png)\n\n"
        f"[Download estimates, intervals and check flags](figures/{name}.csv)\n\n"
    )


def _configure_report_scripts(report: Path) -> None:
    path = report / "search" / "main.js"
    script = path.read_text(encoding="utf-8")
    event = 'search_input.addEventListener("keyup", doSearch);'
    initial_query = "var term = getSearchTermFromLocation();"
    if event not in script or initial_query not in script:
        raise RuntimeError("Review the MkDocs search integration after upgrading MkDocs.")
    script = script.replace(event, 'search_input.addEventListener("input", doSearch);')
    script = script.replace(
        initial_query,
        "var term = getSearchTermFromLocation() || (search_input && search_input.value);",
    )
    path.write_text(script, encoding="utf-8")

    path = report / "js" / "base.js"
    script = path.read_text(encoding="utf-8")
    shortcut_target = ".navbar a[rel="
    if script.count(shortcut_target) != 2:
        raise RuntimeError("Review the MkDocs chapter shortcuts after upgrading MkDocs.")
    path.write_text(script.replace(shortcut_target, "a[rel="), encoding="utf-8")


def build_report(repo: Path, output: Path, input_csv: Path | None = None) -> Path:
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="closureimpact-report-") as temporary:
        source = Path(temporary) / "docs"
        shutil.copytree(repo / "docs", source)
        (source / "assets").mkdir(exist_ok=True)
        for name in ("favicon.png", "logo.png"):
            shutil.copyfile(repo / "app_assets" / name, source / "assets" / name)
        report = (
            "The simulations use known effects. The donor shock tests whether a comparison "
            "market can distort the estimate. Each plot carries the diagnostic status, "
            "and each CSV includes adjusted probabilities and individual check flags.\n\n"
        )
        report += _section("Simulated estimates", demo_results(), "simulations", source / "figures")
        if input_csv is not None:
            report += _section("PSX Iqbal Day", psx_results(input_csv), "psx", source / "figures")
        report += (
            "Read the [published PSX case study](results/psx-iqbal-day-2022.md) and the "
            "[analysis plan](analysis-plan.md) for the real-data sources and study windows.\n"
        )
        (source / "index.md").write_text(report, encoding="utf-8")
        benchmark = source / "benchmark"
        build_benchmark(benchmark, replications=2)
        case_studies = source / "case-studies.md"
        with case_studies.open("a", encoding="utf-8") as page:
            page.write("\n## Download the benchmark preview\n\n")
            page.write("The preview uses two replications per scenario starting at seed 817.\n\n")
            for scenario in SCENARIOS:
                label = scenario.name.replace("-", " ").capitalize()
                page.write(f"- [{label}](benchmark/cases/{scenario.name}.md)\n")
            page.write(
                "\n[Observations](benchmark/observations.csv) "
                "· [Known effects](benchmark/truth.csv) "
                "· [Predictions](benchmark/predictions.csv) · [Scores](benchmark/scores.csv) "
                "· [Manifest](benchmark/manifest.json)\n"
            )
        config = load_config(
            config_file=str(repo / "mkdocs.yml"),
            docs_dir=str(source),
            site_dir=str(output / "report"),
        )
        build(config)
    _configure_report_scripts(output / "report")
    return output / "report" / "index.html"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the ClosureImpact research report")
    parser.add_argument("--output", type=Path, default=Path("build/site"))
    parser.add_argument("--psx-csv", type=Path, help="Authorized local Ready Market share counts")
    args = parser.parse_args()
    print(build_report(Path.cwd(), args.output, args.psx_csv))


if __name__ == "__main__":
    main()
