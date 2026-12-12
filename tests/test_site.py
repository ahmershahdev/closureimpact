import json
import re
from pathlib import Path
from xml.etree.ElementTree import fromstring

from closureimpact.site import DOMAIN, SITEMAP_NAMESPACE, build_site


def test_portfolio_contains_public_metadata_and_media(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[1]
    path = build_site(repo, tmp_path)
    homepage = path.read_text(encoding="utf-8")
    assert f'rel="canonical" href="{DOMAIN}"' in homepage
    assert f'property="og:url" content="{DOMAIN}"' in homepage
    assert 'name="twitter:card" content="summary_large_image"' in homepage
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', homepage, re.S)
    assert match
    schema = json.loads(match[1])
    assert schema["@graph"][0]["url"] == DOMAIN
    assert schema["@graph"][1]["@type"] == "SoftwareSourceCode"
    assert schema["@graph"][1]["author"]["@id"] == schema["@graph"][2]["@id"]
    assert schema["@graph"][2]["url"] == "https://ahmershah.dev/"
    assert schema["@graph"][2]["email"] == "mailto:support@ahmershah.dev"

    sitemap = fromstring((tmp_path / "sitemap.xml").read_bytes())
    links = [loc.text for loc in sitemap.iter(f"{{{SITEMAP_NAMESPACE}}}loc")]
    assert DOMAIN in links
    assert DOMAIN + "report/limitations/" in links
    assert DOMAIN + "report/verification/" in links
    report = (tmp_path / "report" / "limitations" / "index.html").read_text(encoding="utf-8")
    assert f'rel="canonical" href="{DOMAIN}report/limitations/"' in report
    assert "scrollbar-width: thin" in report
    assert 'class="dropdown-item"' in report
    for page in (homepage, report):
        assert 'href="https://ahmershah.dev/"' in page
        assert 'href="mailto:support@ahmershah.dev"' in page
        assert "&copy; 2026 Syed Ahmer Shah" in page
        assert f'property="og:image" content="{DOMAIN}assets/social.png"' in page
        assert f'name="twitter:image" content="{DOMAIN}assets/social.png"' in page
    assert f'property="og:url" content="{DOMAIN}report/limitations/"' in report
    assert "https://github.com/ahmershahdev/closureimpact/edit/main/docs/limitations.md" in report
    assert 'class="fa fa-search" aria-hidden="true"' in report
    search = (tmp_path / "report" / "search" / "main.js").read_text(encoding="utf-8")
    assert 'search_input.addEventListener("input", doSearch);' in search
    assert "getSearchTermFromLocation() || (search_input && search_input.value)" in search
    assert len(links) == len(set(links))
    for link in links:
        assert link and link.startswith(DOMAIN)
        assert (tmp_path / link.removeprefix(DOMAIN) / "index.html").is_file()
    assert DOMAIN + "sitemap.xml" in (tmp_path / "robots.txt").read_text(encoding="utf-8")
    assert (tmp_path / "llms.txt").read_text(encoding="utf-8").startswith("# ClosureImpact")
    full = (tmp_path / "llms-full.txt").read_text(encoding="utf-8")
    assert "A wide range leaves the direction uncertain" in full
    assert "mailto:support@ahmershah.dev" in full
    assert "# Verification guide" in full
    assert DOMAIN + "report/verification/" in full
    assert "https://github.com/ahmershahdev/closureimpact/wiki" in full
    assert full == (tmp_path / "llms-ful.txt").read_text(encoding="utf-8")
    for name in ("logo.png", "favicon.png", "social.png", "explorer.png", "psx-case.png"):
        assert (tmp_path / "assets" / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    video = (tmp_path / "assets" / "walkthrough.mp4").read_bytes()
    assert video[4:8] == b"ftyp"
    assert (
        (tmp_path / "assets" / "walkthrough.vtt").read_text(encoding="utf-8").startswith("WEBVTT")
    )


def test_readme_gallery_uses_repository_images() -> None:
    repo = Path(__file__).resolve().parents[1]
    readme = (repo / "README.md").read_text(encoding="utf-8")
    assert '<img src="app_assets/logo.png"' in readme
    gallery = readme.split("## Screenshots", 1)[1].split("## Architecture", 1)[0]
    rows = re.findall(r"<tr>(.*?)</tr>", gallery, re.S)
    assert [len(re.findall(r"<td[ >]", row)) for row in rows] == [2, 2]
    for name in ("portfolio", "report", "explorer", "mobile"):
        path = f"docs/screenshots/{name}.png"
        assert f'src="{path}"' in gallery
        assert (repo / path).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
