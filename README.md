# ctv-planner-it

🇬🇧 English · [🇮🇹 Italiano](README.it.md)

[![status: v0.1 under review](https://img.shields.io/badge/status-v0.1%20under%20review-yellow))](#future-work)
[![tests](https://github.com/elenasorrentino10/ctv-planner-it/actions/workflows/tests.yml/badge.svg)](https://github.com/elenasorrentino10/ctv-planner-it/actions/workflows/tests.yml)
[![demo](https://img.shields.io/badge/demo-live-0969da)](https://elenasorrentino10.github.io/ctv-planner-it/)
[![license: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

> **Status: v0.1, under review.** Code, tests and docs are complete for this version; a final review of sources and assumptions is in progress.

> A calculator that estimates how many people a Connected TV (CTV) campaign reaches in Italy, how often and at what cost, following the metrics of the FCP-Asso TV guidelines.

**[▶ Try the live demo](https://elenasorrentino10.github.io/ctv-planner-it/)** — the page is in Italian and all its data is invented.

![Demo page](docs/screenshot.png)

*The demo page with invented data (seed 42).*

## The problem

CTV ads are bought and sold in **impressions**, the number of times an ad is served. The Italian TV market, however, plans in **gross contacts**: people in front of the screen. A connected TV is often watched by several people at once. This project makes the steps from impressions to contacts, reach, frequency and cost transparent, with readable and tested formulas.

## How it works

| Step | Formula | Where |
|---|---|---|
| Co-viewing factor | average audience (AMR) of individuals ÷ AMR of households, both in homes with a connected smart TV. Computed per publisher and per semester | `coviewing_factor` |
| Reference co-viewing | mean of the last rolling year, i.e. the last **2 semesters**, as in the FCP-Asso TV method. The window can be changed | `coviewing_rolling`, `coviewing_current` |
| Gross contacts | impressions × co-viewing factor | `gross_contacts` |
| Reach and frequency | exposure distribution from a **declared model**: negative binomial (NBD, shape *k*) or Poisson. Reach = 1 − P(0 exposures); frequency = mean ÷ reach | `exposure_pmf`, `reach_share` |
| Frequency cap | the ad server stops at *cap* impressions per device and serves the extra impressions to other devices. The model finds the mean *m′* such that E[min(N, cap)] = impressions ÷ device universe | `solve_capped_mean`, `capped_pmf` |
| CPM vs cost per thousand contacts | CPM = cost ÷ impressions × 1000; CPMC = cost ÷ contacts × 1000 (= CPM ÷ co-viewing) | `cpm_vs_cpmc` |
| Cross-publisher duplication | Sainsbury formula: R = 1 − ∏(1 − rᵢ), with publishers treated as independent | `combined_reach` |

There are two levels. **Devices** are where the ad server applies the cap. **Individuals** are obtained by spreading gross contacts over the individuals universe.

The same logic exists twice: `planner.py` (library and command line) and `planner.js` (used by `index.html`). A test checks that both give the same numbers, and GitHub Actions runs every test on each push.

## Declared limits

- **Invented data.** The demo's co-viewing series, impressions, CPMs and universe sizes are generated with a fixed seed (`demo_data(seed=42)`). They are not Auditel data and not real rate cards.
- **Model estimates, not measurements.** Reach and frequency depend on the chosen model and on *k*. Without panel data *k* cannot be estimated, so it is an assumption to change.
- **Impressions, not legitimate streams.** Auditel computes gross contacts on *legitimate streams* (at least 300 ms of actual viewing), which are usually fewer than impressions. This tool starts from impressions.
- **Cap on devices only.** The cap is not carried over to individuals, so individual frequency has no ceiling.
- **Simple duplication.** Sainsbury assumes publishers are independent. Real audiences are usually correlated, so the combined reach tends to be overstated.
- **No breakdowns** by target, daypart or region.

## Run it

Requires Python 3.10+ and nothing else (tested on 3.10 and 3.14).

```bash
python planner.py                    # report on the demo data
python planner.py --json             # results as JSON
python planner.py --dump-demo > my_plan.json
python planner.py --input my_plan.json
python -m unittest discover -s tests -v
```

**Demo page:** open `index.html` in a browser (no server needed) or use the [live demo](https://elenasorrentino10.github.io/ctv-planner-it/). You can change the universes, the model, *k*, the publishers, the caps and the co-viewing series, and the results update instantly. The Python/JS parity test needs Node.js and is skipped if Node is missing.

## Future work

- Cross-publisher duplication with correlation, for example the multivariate NBD (Danaher, 2007).
- Gross contacts computed on legitimate streams instead of impressions.
- Cap carried over to individuals, and reach by target.
- Import and export of the plan as CSV.
- A "how to read the results" section with a guided example.
- A visual comparison between NBD and Poisson, to show how much the choice of *k* matters.

## Sources

All sources are public and were consulted on 29 November 2026.

1. FCP-Asso TV, *Metriche & KPI misurati — Stima contatti lordi: il calcolo del co-viewing* (extract of the Guida FCP Advanced TV, January 2025 update). On p. 1: co-viewing = AMR of individuals ÷ AMR of households with a connected smart TV, Live+VOSDAL, 6:00–25:59, per network/publisher. On p. 2: the factor is computed per semester, and the reference is the mean of the last rolling year (2 semesters), updated every semester. [PDF](https://www.fcponline.it/wp-content/uploads/2025/01/Co-viewing-FCP-S1-2025.pdf)
2. FCP-Asso TV, *Linee guida Programmatic Connected TV* (2022). On p. 7: impressions, unique browsers, frequency and gross contacts as defined in the Guida Advanced TV. On p. 8: *Individual Impressions = impressions × Auditel coviewing factor*. [PDF](https://www.fcponline.it/wp-content/uploads/2021/10/PROGRAMMATIC-GUIDELINES_-FCP-ASSOTV_14072022b.pdf)
3. FCP-Asso TV, *Advanced TV: evoluzione, punti di forza e nuove opportunità*, Advanced TV Conference 2025. It confirms the standard metric set, says broadcasters manage the frequency cap, and names Auditel as the third-party tracking solution. [PDF](https://eventi.engage.it/allegati/presentazione-fcp_advanced-tv-conference-2025_2003.pdf)
4. FCP-Asso TV, documents page, with the Guida Advanced TV and the semester co-viewing reports. [page](https://www.fcponline.it/fcp-assotv-documenti/)
5. Auditel, *Tracciamento CUSV*: gross contacts are legitimate streams multiplied by a co-viewing factor. [page](https://www.auditel.it/tracciamento-cusv/)
6. Nielsen Italia, *What is co-viewing and why you should care* (2024). [page](https://www.nielsen.com/it/insights/2024/what-is-coviewing-and-why-you-should-care/)
7. Danaher, P. J. (2007). *Modeling Page Views Across Multiple Websites with an Application to Internet Reach and Frequency Prediction*. Marketing Science 26(3), 422–437. It uses the NBD for reach and frequency. [DOI](https://doi.org/10.1287/mksc.1060.0226)
8. Sainsbury formula (random duplication): [Wikipedia, Reach (advertising)](https://en.wikipedia.org/wiki/Reach_(advertising)). On its limits: [FLUZO, "How good is Sainsbury against reality"](https://www.fluzo.com/article/battle-of-century-how-good-is-sainsbury-against-reality).

No internal documents of any company or sales house were used.

## License

[MIT](LICENSE)
