from __future__ import annotations

import argparse
import asyncio
import base64
import csv
import gzip
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from playwright.async_api import Browser, Page, Route, TimeoutError, async_playwright, expect

PSX = "PSX Iqbal Day 2022"
EVENT = "Event study"
DID = "Difference-in-differences"
SYNTHETIC = "Synthetic control"
EFFECTS = {
    "Simulated rebound": {EVENT: "+28.5%", DID: "+21.7%", SYNTHETIC: "+21.7%"},
    "Simulated donor shock": {EVENT: "+28.5%", DID: "+2.2%", SYNTHETIC: "+7.2%"},
}
UPLOADED_EFFECTS = ("-28.1%", "-1.2%", "+25.7%")
EICAR = (
    "WDVPIVAlQEFQWzRcUFpYNTQoUF4pN0NDKTd9JEVJQ0FSLVNUQU5EQVJELUFOVElWSVJVUy1URVNULUZJTEUhJEgrSCo="
)


def fixture(shift: int) -> bytes:
    output = StringIO()
    rows = csv.writer(output, lineterminator="\n")
    rows.writerow(["date", "volume"])
    start = date(2022, 10, 7)
    closed = date(2022, 11, 9)
    for offset in range(39):
        day = start + timedelta(days=offset)
        if day.weekday() < 5 and day != closed:
            volume = 250_000 + (offset * 17_013 % 58_009)
            rows.writerow([day.isoformat(), volume + (shift if day > closed else 0)])
    return output.getvalue().encode("utf-8")


async def get_page(page: Page, path: str) -> None:
    wait_until = "commit" if path == "/explorer/" else "domcontentloaded"
    response = await page.goto(path, wait_until=wait_until)
    assert response and response.ok, path


async def assert_responsive(page: Page) -> None:
    assert await page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


async def portfolio(page: Page, output: Path | None = None) -> None:
    await get_page(page, "/")
    await expect(page.get_by_role("heading", level=1)).to_contain_text("Where does trading go")
    await expect(page.get_by_role("link", name="Syed Ahmer Shah")).to_have_attribute(
        "href", "https://ahmershah.dev/"
    )
    await expect(page.get_by_role("link", name="support@ahmershah.dev")).to_have_attribute(
        "href", "mailto:support@ahmershah.dev"
    )
    await page.get_by_role("link", name="Methods").click()
    await expect(page.get_by_role("heading", name="Synthetic control")).to_be_visible()
    await page.get_by_role("link", name="Walkthrough", exact=True).click()
    await expect(page.locator("video")).to_be_visible()
    assert await page.locator("video").evaluate(
        "(v) => v.readyState > 0 || new Promise(resolve => "
        "{v.addEventListener('loadedmetadata', () => resolve(true), {once:true}); "
        "setTimeout(() => resolve(false), 15000)})"
    )
    await assert_responsive(page)
    if output:
        await page.evaluate("window.scrollTo(0, 0)")
        await page.screenshot(path=output / "portfolio.png", full_page=False, animations="disabled")


async def report(page: Page, output: Path | None = None) -> None:
    query_entered = asyncio.Event()

    async def defer_index(route: Route) -> None:
        await query_entered.wait()
        await route.continue_()

    await page.route("**/search/search_index.json", defer_index, times=1)
    try:
        await get_page(page, "/report/")
        await expect(page.get_by_role("heading", level=1)).to_contain_text(
            "Market closures and trading volume"
        )
        toggler = page.get_by_role("button", name="Toggle navigation")
        if await toggler.is_visible():
            await toggler.click()
        await page.get_by_role("link", name="Search", exact=True).click()
        search = page.locator("#mkdocs-search-query")
        await search.fill("Iqbal")
    finally:
        query_entered.set()
    await expect(page.locator("#mkdocs-search-results")).to_contain_text("Iqbal")
    await search.press("Escape")
    await assert_responsive(page)
    for path in (
        "analysis-plan/",
        "limitations/",
        "market-panel/",
        "multi-event-study/",
        "case-studies/",
        "benchmark/",
        "benchmark/cases/donor-shock/",
        "results/psx-iqbal-day-2022/",
        "benchmark/observations.csv",
        "benchmark/truth.csv",
        "benchmark/predictions.csv",
        "benchmark/scores.csv",
        "benchmark/manifest.json",
        "figures/simulations.png",
        "figures/simulations.csv",
    ):
        response = await page.request.get("/report/" + path)
        assert response.ok, path
    await get_page(page, "/report/case-studies/")
    await expect(page.get_by_role("heading", name="Reproducible case studies")).to_be_visible()
    await page.get_by_role("link", name="Donor shock", exact=True).click()
    await expect(page.get_by_role("heading", name="Donor shock", exact=True)).to_be_visible()
    if output:
        await get_page(page, "/report/case-studies/")
        await page.screenshot(path=output / "report.png", full_page=False, animations="disabled")


async def select(page: Page, label: str, value: str) -> None:
    field = page.get_by_test_id("stSelectbox").filter(has_text=label)
    combobox = field.get_by_role("combobox")
    option = page.get_by_role("option", name=value, exact=True)
    if await combobox.get_attribute("aria-expanded") != "true":
        await combobox.press("ArrowDown")
    try:
        await option.click(timeout=5000)
    except TimeoutError:
        if await combobox.get_attribute("aria-expanded") != "true":
            await combobox.press("ArrowDown")
        await option.click()
    await expect(combobox).to_have_value(value)
    await expect(combobox).to_have_attribute("aria-expanded", "false")


async def upload(page: Page, name: str, data: bytes) -> None:
    await page.locator('input[type="file"]').set_input_files(
        {"name": name, "mimeType": "application/octet-stream", "buffer": data}
    )


async def download(page: Page, case: str, expected_effect: str | None = None) -> None:
    await expect(page.get_by_role("img", name="Running...")).not_to_be_visible()
    async with page.expect_download() as event:
        await page.get_by_role("button", name="Download case results").click()
    file = await (await event.value).path()
    assert file is not None
    records = list(csv.DictReader(file.read_text(encoding="utf-8").splitlines()))
    assert {row["case"] for row in records} == {case}, "The download must match the selected case."
    if expected_effect is not None:
        assert f"{float(records[0]['effect_percent']):+.1f}%" == expected_effect


async def explorer(page: Page, user: int, output: Path, upload_request: list[str]) -> str:
    await get_page(page, "/explorer/")
    await expect(page.get_by_role("heading", level=1)).to_contain_text(
        "What happens when", timeout=120000
    )
    metric = page.get_by_test_id("stMetricValue").first
    await expect(metric).to_have_text(re.compile(r"^[+-][0-9.]+%$"))
    for case in (
        ("Simulated donor shock", "Simulated rebound")
        if user == 2
        else ("Simulated rebound", "Simulated donor shock")
    ):
        await select(page, "Closure", case)
        methods = (SYNTHETIC, EVENT, DID) if user == 1 else (DID, SYNTHETIC, EVENT)
        for method in methods:
            await select(page, "Estimator", method)
            await expect(metric).to_have_text(EFFECTS[case][method])
        await download(page, case)
    if user == 0:
        await page.get_by_test_id("stMain").evaluate("(main) => { main.scrollTop = 0; }")
        await page.screenshot(path=output / "explorer.png", full_page=False, animations="disabled")
    await select(page, "Closure", PSX)
    await expect(page.get_by_text("Showing the published estimate", exact=False)).to_be_visible()
    published = await metric.inner_text()
    await download(page, PSX)
    if user == 2:
        failures = [
            ("invalid.csv", b"date,volume\n2022-11-10,not-a-number", "finite, nonnegative"),
            ("binary.csv", b"\xff\x00inert fixture", "well-formed UTF-8"),
            ("corrupt.csv.gz", gzip.compress(fixture(0))[:-4], "incomplete or corrupt"),
            (
                "too-large.csv.gz",
                gzip.compress(b" " * (512 * 1024 + 1)),
                "decompressed CSV exceeds",
            ),
            ("scanner-test.csv", base64.b64decode(EICAR), "malware scanner rejected"),
        ]
        for name, content, error in failures:
            await upload(page, name, content)
            await expect(page.get_by_text(error, exact=False)).to_be_visible()
            await expect(metric).to_have_text(published)
    clean = fixture((user - 1) * 75_000)
    name = "study.csv.gz" if user == 1 else "study.csv"
    async with page.expect_request(
        lambda req: "/upload_file/" in req.url and req.method in {"PUT", "POST"}
    ) as captured:
        await upload(page, name, gzip.compress(clean) if user == 1 else clean)
    request = await captured.value
    upload_request[:] = [request.method, request.url]
    await expect(page.get_by_text("Showing the estimate recomputed", exact=False)).to_be_visible()
    expected_effect = UPLOADED_EFFECTS[user]
    await expect(metric).to_have_text(expected_effect)
    result = await metric.inner_text()
    await download(page, PSX, expected_effect)
    if user == 1:
        await assert_responsive(page)
        await page.screenshot(path=output / "mobile.png", full_page=False, animations="disabled")
    await page.get_by_role("button", name=f"Remove {name}", exact=True).click()
    await expect(page.get_by_text("Showing the published estimate", exact=False)).to_be_visible()
    await expect(metric).to_have_text(published)
    return result


async def person(browser: Browser, base: str, user: int, output: Path, uploads: list[str]) -> str:
    sizes = [(1440, 1000), (390, 844), (1050, 920)]
    width, height = sizes[user]
    context = await browser.new_context(
        base_url=base,
        viewport={"width": width, "height": height},
        accept_downloads=True,
        is_mobile=user == 1,
        has_touch=user == 1,
    )

    origin = re.escape(urlsplit(base).netloc)
    await context.route(re.compile(rf"^https?://(?!{origin}(?:/|$))"), lambda route: route.abort())
    page = await context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "console",
        lambda event: (
            errors.append(event.text)
            if event.type == "error" and "Content Security Policy" in event.text
            else None
        ),
    )
    page.set_default_timeout(45000)
    try:
        if user == 0:
            await portfolio(page, output)
            result = await explorer(page, user, output, uploads)
            await report(page)
        elif user == 1:
            result = await explorer(page, user, output, uploads)
            await report(page)
            await portfolio(page)
        else:
            await report(page, output)
            await portfolio(page)
            result = await explorer(page, user, output, uploads)
        assert not errors, errors
        print(f"Browser session {user + 1} completed its workflows.", flush=True)
        return result
    finally:
        await context.close()


def request(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    method: str = "GET",
) -> tuple[int, dict[str, str], bytes]:
    try:
        with urlopen(
            Request(url, headers=headers or {}, data=data, method=method), timeout=8
        ) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except HTTPError as error:
        return error.code, dict(error.headers.items()), error.read()


def gateway_checks(base: str, uploads: list[str]) -> None:
    nonces = []
    for _ in range(2):
        status, headers, content = request(base)
        assert status == 200
        nonce = re.search(r"'nonce-([0-9a-f]{32})'", headers["Content-Security-Policy"])
        assert nonce and f'nonce="{nonce[1]}"'.encode() in content
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert headers["Cache-Control"] == "no-store"
        nonces.append(nonce[1])
    assert nonces[0] != nonces[1]
    status, headers, _ = request(base + "assets/site.css")
    assert status == 200 and headers["Cache-Control"] == "public, max-age=3600"
    assert request(base + "assets/site.css", headers={"If-None-Match": headers["ETag"]})[0] == 304
    assert request(base + "explorer/")[1]["Cache-Control"] == "no-store"
    assert request(base, headers={"Host": "unrecognized.invalid"})[0] == 421
    status, _, social = request(base + "assets/social.png")
    assert status == 200 and social.startswith(b"\x89PNG\r\n\x1a\n")
    assert int.from_bytes(social[16:20], "big") == 1200
    assert int.from_bytes(social[20:24], "big") == 630
    status, headers, body = request(base + "llms-full.txt", headers={"Accept-Encoding": "gzip"})
    assert status == 200 and headers["Content-Encoding"] == "gzip"
    assert b"# ClosureImpact" in gzip.decompress(body)
    for path in ("robots.txt", "sitemap.xml", "llms.txt", "llms-ful.txt"):
        assert request(base + path)[0] == 200
    assert request(base + ".env")[0] == 404
    assert request(base + "unknown-page")[0] == 404
    method, url = uploads
    assert urlsplit(url).netloc == urlsplit(base).netloc
    assert request(url, data=b"", method=method)[0] == 403
    print(
        "Verified fresh CSP nonces, XSRF rejection, static caching, gzip, and metadata endpoints."
    )


def burst(base: str) -> None:
    health = base + "explorer/_stcore/health"

    def fetch(_: int) -> tuple[int, float]:
        start = time.perf_counter()
        status = request(health)[0]
        return status, time.perf_counter() - start

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(fetch, range(180)))
    statuses = Counter(code for code, _ in results)
    assert set(statuses) == {200, 429}, statuses
    times = sorted(duration for code, duration in results if code == 200)
    p95 = 1000 * times[int(len(times) * 0.95)]
    time.sleep(1)
    assert request(health)[0] == 200
    print(f"180-request burst: {dict(statuses)}. Accepted p95: {p95:.1f} ms.")


async def review(base: str, output: Path, channel: str | None) -> None:
    expect.set_options(timeout=45000)
    uploads: list[list[str]] = [[], [], []]
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel=channel)
        try:
            warmup = await browser.new_page(base_url=base)
            origin = re.escape(urlsplit(base).netloc)
            await warmup.route(
                re.compile(rf"^https?://(?!{origin}(?:/|$))"), lambda route: route.abort()
            )
            print("Warming the explorer before the concurrent browser sessions.", flush=True)
            try:
                await get_page(warmup, "/explorer/")
                await expect(warmup.get_by_test_id("stMetricValue").first).to_be_visible(
                    timeout=120000
                )
            finally:
                await warmup.close()
            estimates = await asyncio.gather(
                *(person(browser, base, user, output, uploads[user]) for user in range(3)),
                return_exceptions=True,
            )
            for user, result in enumerate(estimates, 1):
                if isinstance(result, BaseException):
                    print(
                        f"Browser session {user} failed: {type(result).__name__} {result}",
                        flush=True,
                    )
            for result in estimates:
                if isinstance(result, BaseException):
                    raise result
        finally:
            await browser.close()
    assert len(set(estimates)) == 3, estimates
    print("Three isolated browser sessions passed with distinct uploaded-data results.")
    gateway_checks(base, uploads[0])
    burst(base)


def main() -> None:
    parser = argparse.ArgumentParser(description="Exercise the local Docker preview")
    parser.add_argument("--base", default="http://127.0.0.1:8080/")
    parser.add_argument("--channel", choices=["chrome", "msedge"])
    args = parser.parse_args()
    parsed = urlsplit(args.base)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost"}
        or parsed.path not in {"", "/"}
        or parsed.username
        or parsed.query
        or parsed.fragment
    ):
        parser.error("Use a loopback HTTP origin for local testing.")
    repo = Path(__file__).resolve().parents[1]
    output = (repo / "build" / "qa").resolve()
    if not output.is_relative_to(repo):
        parser.error("The screenshot directory must stay within the repository.")
    for name in ("portfolio.png", "report.png", "explorer.png", "mobile.png"):
        if (output / name).is_symlink():
            parser.error(f"The screenshot path must be a regular file: {name}")
    output.mkdir(parents=True, exist_ok=True)
    asyncio.run(review(args.base.rstrip("/") + "/", output, args.channel))


if __name__ == "__main__":
    main()
