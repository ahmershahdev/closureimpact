# Build an authorized market panel

ClosureImpact accepts authorized cash equities daily share counts for PSX, Saudi Exchange,
DFM and QSE. Read the [terms and sources](data.md). Keep volume exports, permission records,
and any vendor-supplied calendars outside the checkout. The software records the operator's
authorization declaration. The applicable agreement determines which analyses and aggregates
can be shared.

## Prepare the files

Use one volume CSV and one reviewed calendar CSV per exchange. Normalize the source segment
consistently across years. Preserve exchange-local dates.

| File | Header | Content |
| --- | --- | --- |
| Volume | `date,volume` | Nonnegative shares per date. Leave a row out when an observation is unavailable. |
| Calendar | `date,is_open` | One row for every calendar date in the manifest, including weekends, sorted ascending. Use 1 for open and 0 for closed. |
| Additional notices | `exchange,date,announced_on,reason,kind,source_url` | Optional, sourced closures for the declared markets and timeframe. |

Use the exchange's published dated calendar and amendments to reconcile sessions. The
packaged register contains selected notices across 2022–2026. Use the daily calendars for
complete session coverage and the notice register for the events selected for analysis.
Assign planned or surprise using the announcement and prior schedule. Notice length is
recorded separately. Supply a row per trading session lost in a multi-day closure.

Save a manifest beside the volume and calendar files, and use relative paths within that directory. TOML dates are unquoted.

```toml
start = 2022-01-01
end = 2026-12-31
closures = "reviewed-notices.csv"

[markets.QSE]
volume = "qse-volume.csv"
calendar = "qse-calendar.csv"
segment = "Cash equities"
unit = "shares"
source_url = "https://www.qe.com.qa/data-policy"
calendar_source_url = "https://www.qe.com.qa/web/guest/general-overview"
terms_url = "https://www.qe.com.qa/data-policy"
authorized = true
permission_reference = "Replace with the reference to your authorization"
```

Repeat the market table for `PSX`, `TADAWUL`, and `DFM` using their segment-specific exports.
Use a specific source link and calendar reference applicable to each export. Omit
`closures` when the packaged notices are sufficient. Set `authorized = true` once you
have permission to use the relevant files for the study.

```sh
uv run --locked python -m closureimpact.data.study /private/study.toml
```

The audit prints coverage, missing and zero-volume counts, provenance links, and SHA-256
fingerprints for both files. Scheduled sessions with missing volume remain missing, and
closed days remain distinct. Private permission references and daily observations stay
out of the audit. See [the analysis plan](analysis-plan.md) for interpretation.
