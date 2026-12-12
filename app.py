from __future__ import annotations

import base64
from html import escape
from os import getenv
from pathlib import Path

import pandas as pd
import streamlit as st

from closureimpact.data.uploads import prepare_psx_upload
from closureimpact.robustness import demo_results, psx_results

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "app_assets"
CASE_PSX = "PSX Iqbal Day 2022"
CASES = ("Simulated rebound", "Simulated donor shock", CASE_PSX)
REPO = "https://github.com/ahmershahdev/closureimpact"


@st.cache_data(show_spinner=False)
def simulation_table() -> pd.DataFrame:
    return demo_results()


def published_psx() -> pd.DataFrame:
    return pd.read_json(ASSETS / "psx-estimate.json", orient="records")


def hero() -> None:
    logo = base64.b64encode((ASSETS / "logo.png").read_bytes()).decode("ascii")
    st.html(
        '<div class="study-brand"><img width="44" height="44" alt="" '
        f'src="data:image/png;base64,{logo}"><span>Closure<strong>Impact</strong></span></div>'
        '<h1 class="study-title">What happens when <em>markets close?</em></h1>'
        '<p class="study-intro">Compare trading volume with its forecast, and check whether the '
        "data supports the estimate.</p>"
    )


def display_checks(status: str, failed: str, unavailable: str) -> None:
    status = status if status in {"passed", "failed", "inconclusive"} else "inconclusive"
    st.subheader("Robustness checks")
    st.html(
        f'<span class="study-badge {status}"><i aria-hidden="true"></i>'
        f"{escape(status.title())}</span>"
    )
    if failed:
        st.write(f"Failed checks · {failed}")
    if unavailable:
        st.write(f"Unavailable checks · {unavailable}")
    st.caption("A low p-value can coexist with a failed robustness check.")


def main() -> None:
    st.set_page_config(
        page_title="ClosureImpact · Market closure explorer",
        page_icon=str(ASSETS / "favicon.png"),
        layout="wide",
    )
    st.html(ASSETS / "app.css")
    hero()

    first, second = st.columns(2)
    with first:
        case = st.selectbox("Closure", CASES)
    if case == CASE_PSX:
        table = published_psx()
        upload = st.file_uploader(
            "Recompute from an authorized PSX CSV",
            type=["csv", "gz"],
            help="Use a UTF-8 CSV or .csv.gz up to 256 KiB. Gzip files may expand to 512 KiB.",
        )
        recomputed = False
        if upload is not None:
            try:
                validated = prepare_psx_upload(
                    upload.name, upload.getvalue(), getenv("CLOSUREIMPACT_CLAMD_HOST")
                )
                table = psx_results(validated)
                recomputed = True
            except (OSError, ValueError) as error:
                st.error(str(error))
            except ArithmeticError:
                st.error("The uploaded data could not produce a stable estimate.")
        if recomputed:
            st.caption("Showing the estimate recomputed from your uploaded data.")
        else:
            st.caption("Showing the published estimate for the closure on 9 November 2022.")
    else:
        demo = simulation_table()
        table = demo.loc[demo["case"].eq(case)]
        st.caption("Simulated data · known post-closure effect of 22.1%.")
    with second:
        method = st.selectbox("Estimator", table["method"].tolist())

    row = table.loc[table["method"].eq(method)].iloc[0]
    first, second, third = st.columns(3)
    first.metric("Estimated difference", f"{row['effect_percent']:+.1f}%")
    second.metric(
        "95% prediction interval",
        f"{row['lower_95_percent']:+.1f}% to {row['upper_95_percent']:+.1f}%",
    )
    third.metric("Holm p-value", f"{row['holm_p_value']:.3g}")

    st.subheader("Comparison group")
    if method == "Event study":
        st.write("Earlier sessions on the same market establish the trend and weekday baseline.")
    else:
        st.write("Simulated Dubai Financial Market and Saudi Exchange series.")
        if case == "Simulated donor shock":
            st.caption(
                "In this simulation, Saudi Exchange experiences a separate shock after closure."
            )
    display_checks(
        str(row["check_status"]), str(row["failed_checks"]), str(row["unavailable_checks"])
    )
    st.download_button(
        "Download case results",
        table.to_csv(index=False),
        file_name="closureimpact-results.csv",
        mime="text/csv",
        on_click="ignore",
    )
    st.markdown(
        f"[Analysis plan]({REPO}/blob/main/docs/analysis-plan.md) · "
        f"[Robustness results]({REPO}/blob/main/docs/robustness.md) · "
        "[Maintainer website](https://ahmershah.dev/) · "
        "[Support email](mailto:support@ahmershah.dev)"
    )


if __name__ == "__main__":
    main()
