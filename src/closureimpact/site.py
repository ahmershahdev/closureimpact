from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement

from closureimpact.report import build_report

DOMAIN = "https://closureimpact.ahmershah.dev/"
SITEMAP_NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"
PUBLIC_DOCS = (
    "analysis-plan.md",
    "comparisons.md",
    "robustness.md",
    "results/psx-iqbal-day-2022.md",
    "limitations.md",
    "data.md",
    "market-panel.md",
    "multi-event-study.md",
    "case-studies.md",
    "benchmark.md",
    "verification.md",
)


def _write_finder_files(repo: Path, output: Path, report: Path) -> None:
    entries = [""] + sorted(
        page.parent.relative_to(output).as_posix() + "/" for page in report.rglob("index.html")
    )
    sitemap = Element("urlset", xmlns=SITEMAP_NAMESPACE)
    for path in entries:
        SubElement(SubElement(sitemap, "url"), "loc").text = DOMAIN + path
    ElementTree(sitemap).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)

    overview = (output / "llms.txt").read_text(encoding="utf-8")
    chapters = [(repo / "docs" / name).read_text(encoding="utf-8").strip() for name in PUBLIC_DOCS]
    long_form = overview.rstrip() + "\n\n---\n\n" + "\n\n---\n\n".join(chapters) + "\n"
    (output / "llms-full.txt").write_text(long_form, encoding="utf-8")
    (output / "llms-ful.txt").write_text(long_form, encoding="utf-8")


def build_site(repo: Path, output: Path, input_csv: Path | None = None) -> Path:
    report = build_report(repo, output, input_csv)
    output = report.parent.parent
    shutil.copytree(
        repo / "website", output, ignore=shutil.ignore_patterns("report-theme"), dirs_exist_ok=True
    )
    for name in ("logo.png", "favicon.png"):
        shutil.copyfile(repo / "app_assets" / name, output / "assets" / name)
    _write_finder_files(repo, output, report.parent)
    return output / "index.html"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the ClosureImpact portfolio and report")
    parser.add_argument("--output", type=Path, default=Path("build/site"))
    parser.add_argument("--psx-csv", type=Path)
    args = parser.parse_args()
    print(build_site(Path.cwd(), args.output, args.psx_csv))


if __name__ == "__main__":
    main()
