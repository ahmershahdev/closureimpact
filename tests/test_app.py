from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_explorer_displays_synthetic_and_published_results() -> None:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=120)
    assert not app.exception
    assert app.metric[0].value == "+28.5%"
    app.selectbox[0].select("Simulated donor shock").run(timeout=120)
    app.selectbox[1].select("Synthetic control").run(timeout=120)
    assert not app.exception
    assert app.metric[0].value == "+7.2%"
    assert "Failed checks" in "".join(str(item.value) for item in app.markdown)
    app.selectbox[0].select("PSX Iqbal Day 2022").run(timeout=120)
    assert not app.exception
    assert app.metric[0].value == "+39.4%"
    assert "Unavailable checks" in "".join(str(item.value) for item in app.markdown)
    assert app.get("download_button")[0].proto.ignore_rerun
