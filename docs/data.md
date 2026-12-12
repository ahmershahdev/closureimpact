# Market data and terms

Reviewed 2026-12-12. Closure notices provide calendar facts and dates. Keep market observations, vendor
exports and transcriptions outside the checkout. The repository uses synthetic fixtures in tests.

| Exchange or provider | Daily volume availability | Use in ClosureImpact |
| --- | --- | --- |
| PSX | The Ready Market is the target. The public portal lists daily downloads and PSX offers licensed end-of-day data. | The portal restricts systematic retrieval and the exchange requires rights for dissemination of its feeds. Use authorized local files. No automated exchange access. [Downloads and portal terms](https://dps.psx.com.pk/downloads) · [PSX data services and notice](https://www.psx.com.pk/psx/product-and-services/data-services-vending) |
| Business Recorder | Public daily market reports quote Ready Market share counts. | Limited portions may be consulted for noncommercial analysis. Privately transcribe individual reported counts when needed and publish only statistical aggregates and links. [Terms](https://www.brecorder.com/term-of-use/) |
| Dawn | Public daily reports quote total PSX share counts. | Consult for noncommercial research. Publish study aggregates and source links. [Terms](https://www.dawn.com/terms/) |
| Karandaaz | The portal lists daily PSX turnover. | Its terms restrict compiling data and creating derivative works without written permission. No project source. [Dataset and terms](https://portal.karandaaz.com.pk/dataset/trading_volume/1902) |
| Saudi Exchange | Historical reports include traded share counts and traded values. | Use authorized local files. The legal notice restricts reproduction and dissemination of index data. [Historical reports](https://www.saudiexchange.sa/wps/portal/saudiexchange/newsandreports/reports-publications/historical-reports) · [Legal notice](https://www.saudiexchange.sa/wps/portal/saudiexchange/hidden/legal_notice?locale=en) |
| DFM | The public historical data page offers exports within its stated range and directs older requests to eServices. | Use authorized local files within the applicable export terms. Market Watch identifies the data as exchange or supplier property. [Historical data](https://www.dfm.ae/the-exchange/statistics-reports/historical-data) · [Market Watch terms](https://marketwatch.dfm.ae/en/) |
| QSE | End-of-day volume and historical products are listed under the market data policy. | Obtain permission under the market data agreement for the intended use. [QSE data policy](https://www.qe.com.qa/data-policy) |

Keep analysis reproducible with source links, session coverage, the exact volume definition and the
analysis command. A public export link alone does not establish redistribution rights.

## Local loader format

Use `closureimpact.data.loader_for(exchange).load(path)` for PSX, Tadawul, DFM or QSE.
Normalize an authorized export to `date,volume` with local dates in YYYY-MM-DD format and
one row per date. Volume is the exchange-wide share count for the cash equities market.
Use the Saudi Exchange Main Market and the DFM securities market. Preserve the export
provenance and segment alongside the local file. The packaged registers cover selected
closures, and calendar alignment requires a verified schedule for the study window.

For a multi-year study, [validate a local market panel](market-panel.md) first.

## Align calendars and currencies

The panel keeps exchange closure status and unavailable observations in separate matrices.
Supply reviewed closures for the whole analysis window alongside the selected registered
events. The Saudi Exchange and QSE trade Sunday through Thursday. PSX and present-day DFM trade
Monday through Friday. DFM switched to those hours at the start of 2022.
[Saudi Exchange trading schedule](https://www.saudiexchange.sa/wps/portal/saudiexchange/rules-guidance/capital-market-overview/trading-cycle-and-times/) ·
[DFM schedule change](https://feeds.dfm.ae/documents/2021/Dec/30/ff3314b0-7307-4ec0-bd54-e5bff11a50f7/DFM_PR_E_New%20working%20week_08_12_2021.pdf)

Both comparison estimators use dates shared by the target and donors that stayed open on
the closure date. A missing observation on an eligible session remains missing. Share
counts have no currency. For traded-value analysis, use exchange-specific daily rates
expressed as units of the chosen common currency per unit of local currency. Missing rates
block conversion of the affected observation.
