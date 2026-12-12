# Pakistan Stock Exchange on Iqbal Day 2022

PSX closed on 9 November 2022 after announcing the closure one calendar day earlier.
[Exchange notice](https://dps.psx.com.pk/download/attachment/197606-1.pdf)

In the first three trading sessions after the closure, geometric mean Ready Market volume
was about 39.4% higher than predicted by the pre-event trend and weekday pattern.
The interval includes both lower and higher volume, so these observations leave the direction uncertain.
The comparison alone cannot isolate the effect of the closure from the broader holiday or
other news.

| Window | Reported contrast | 95% prediction interval |
| --- | ---: | ---: |
| 4, 7 and 8 November | 51.8% | -1.7% to 134.6% |
| 10, 11 and 14 November | 39.4% | -13.9% to 125.8% |

The baseline used 20 sessions. Its log-volume residual standard deviation was
0.249 and its lag-one residual correlation was 0.263.
The interval follows the model and assumptions in the [analysis plan](../analysis-plan.md).

## Reproduce the estimate

Supply an authorized local CSV with `date,volume` columns and positive Ready Market
share counts for every required trading session. The input used Ready Market counts when the report named the counter. For the other
sessions, it used the market-wide share count reported by Business Recorder or Dawn as a proxy.
Those figures were typically rounded to the nearest 100,000 shares. The links below cover
the reported observations, including values quoted for a preceding session.

```sh
uv sync --locked
uv run --locked python -m closureimpact /path/to/psx-ready.csv
```

- 7 October · [Business Recorder market report](https://www.brecorder.com/news/40202025)
- 10 October · [Dawn market report](https://www.dawn.com/news/1714361)
- 11 October · [Business Recorder market report](https://www.brecorder.com/news/40202684/)
- 12–13 October · [Business Recorder market report](https://www.brecorder.com/news/40203060)
- 14 October · [Business Recorder market report](https://www.brecorder.com/news/40203238)
- 17–18 October · [Business Recorder market report](https://www.brecorder.com/news/40203923)
- 19 October · [Dawn market report](https://www.dawn.com/news/1715931)
- 20–21 October · [Business Recorder market report](https://www.brecorder.com/news/40204445)
- 24 October · [Dawn market report](https://www.dawn.com/news/1716778)
- 25–26 October · [Business Recorder market report](https://www.brecorder.com/news/40205474)
- 27 October · [Dawn market report](https://www.dawn.com/news/1717236)
- 28 and 31 October · [Business Recorder market report](https://www.brecorder.com/news/40206350)
- 1 November · [Business Recorder market report](https://www.brecorder.com/news/40206577)
- 2–3 November · [Business Recorder market report](https://www.brecorder.com/news/40207000)
- 4 and 7 November · [Business Recorder market report](https://www.brecorder.com/news/40207655)
- 8 November · [Dawn market report](https://www.dawn.com/news/1719874)
- 10 November · [Dawn market report](https://www.dawn.com/news/1720277)
- 11 and 14 November · [Business Recorder market report](https://www.brecorder.com/news/40208845)
