# ctv-planner-it

[🇬🇧 English](README.md) · 🇮🇹 Italiano

[![stato: work in progress](https://img.shields.io/badge/stato-work%20in%20progress-orange)](#sviluppi-futuri)
[![tests](https://github.com/elenasorrentino10/ctv-planner-it/actions/workflows/tests.yml/badge.svg)](https://github.com/elenasorrentino10/ctv-planner-it/actions/workflows/tests.yml)
[![demo](https://img.shields.io/badge/demo-online-0969da)](https://elenasorrentino10.github.io/ctv-planner-it/)
[![licenza: MIT](https://img.shields.io/badge/licenza-MIT-green)](LICENSE)

> 🚧 **Work in progress.** Il repository è pubblico mentre è ancora in costruzione e in revisione (v0.1).

> Un calcolatore per stimare quante persone raggiunge una campagna sulla TV connessa (CTV) in Italia, quante volte e a che costo, seguendo le metriche della guida FCP-Asso TV.

**[▶ Prova la demo online](https://elenasorrentino10.github.io/ctv-planner-it/)**: tutti i dati sono inventati.

![Pagina demo](docs/screenshot.png)

*La pagina demo con dati inventati (seme 42).*

## Il problema

La pubblicità sulla CTV si compra e si vende in **impression**, cioè quante volte lo spot è stato servito. Il mercato televisivo italiano però pianifica in **contatti lordi**, cioè le persone davanti allo schermo. Davanti a una TV connessa spesso ci sono più persone insieme. Questo progetto rende trasparenti i passaggi da impression a contatti, reach, frequenza e costi, con formule leggibili e testate.

## Come funziona

| Passo | Formula | Dove |
|---|---|---|
| Fattore di co-viewing | ascolto medio (AMR) degli individui ÷ AMR delle famiglie, in tutti e due i casi nelle case con smart TV connessa. Si calcola per editore e per semestre | `coviewing_factor` |
| Co-viewing di riferimento | media dell'ultimo anno mobile, cioè gli ultimi **2 semestri**, come nel metodo FCP-Asso TV. La finestra si può cambiare | `coviewing_rolling`, `coviewing_current` |
| Contatti lordi | impression × fattore di co-viewing | `gross_contacts` |
| Reach e frequenza | distribuzione delle esposizioni con un **modello dichiarato**: binomiale negativa (NBD, parametro *k*) oppure Poisson. Reach = 1 − P(0 esposizioni); frequenza = media ÷ reach | `exposure_pmf`, `reach_share` |
| Frequency cap | l'ad server si ferma a *cap* impression per device e serve le impression in più ad altri device. Il modello cerca la media *m′* tale che E[min(N, cap)] = impression ÷ universo device | `solve_capped_mean`, `capped_pmf` |
| CPM e costo per mille contatti | CPM = costo ÷ impression × 1000; CPMC = costo ÷ contatti × 1000 (= CPM ÷ co-viewing) | `cpm_vs_cpmc` |
| Duplicazione tra editori | formula di Sainsbury: R = 1 − ∏(1 − rᵢ), con gli editori trattati come indipendenti | `combined_reach` |

Ci sono due livelli. Il **device** è il livello a cui l'ad server applica il cap. Gli **individui** si ottengono spalmando i contatti lordi sull'universo degli individui.

Il calcolo esiste in due versioni identiche: `planner.py` (libreria e riga di comando) e `planner.js` (usato da `index.html`). Un test verifica che diano gli stessi numeri, e GitHub Actions fa girare tutti i test a ogni push.

## Limiti dichiarati

- **Dati inventati.** Le serie di co-viewing, le impression, i CPM e gli universi della demo sono generati con un seme fisso (`demo_data(seed=42)`). Non sono dati Auditel né listini reali.
- **Stime da modello, non misure.** Reach e frequenza dipendono dal modello scelto e dal parametro *k*. Senza dati di panel *k* non si può stimare: è un'ipotesi da cambiare.
- **Impression, non legitimate stream.** Auditel calcola i contatti lordi sulle *legitimate stream* (almeno 300 ms di visione effettiva), che di solito sono meno delle impression. Qui si parte dalle impression.
- **Cap solo sui device.** Il cap non viene riportato sugli individui, quindi la frequenza degli individui non ha un tetto.
- **Duplicazione semplice.** Sainsbury assume che gli editori siano indipendenti. Di solito il pubblico è correlato, quindi la reach totale tende a essere sovrastimata.
- **Nessun dettaglio** per target, fascia oraria o area geografica.

## Come farlo girare

Serve solo Python 3.10 o più recente, senza librerie esterne (testato su 3.10 e 3.14).

```bash
python planner.py                    # report sui dati demo
python planner.py --json             # risultati in JSON
python planner.py --dump-demo > mio_piano.json
python planner.py --input mio_piano.json
python -m unittest discover -s tests -v
```

**Pagina demo:** apri `index.html` nel browser, senza server, oppure usa la [demo online](https://elenasorrentino10.github.io/ctv-planner-it/). Puoi cambiare universi, modello, *k*, editori, cap e serie di co-viewing, e i risultati si aggiornano subito. Il test di parità Python/JS richiede Node.js; se Node manca, quel test viene saltato.

## Sviluppi futuri

- Duplicazione tra editori con correlazione, per esempio la NBD multivariata (Danaher, 2007).
- Contatti lordi calcolati sulle legitimate stream invece che sulle impression.
- Cap riportato sugli individui e reach per target.
- Importazione ed esportazione del piano in CSV.
- Una sezione "come leggere i risultati" con un esempio guidato.
- Un confronto visivo tra binomiale negativa e Poisson, per mostrare quanto pesa la scelta di *k*.

## Fonti

Solo fonti pubbliche, consultate il 29/11/2026.

1. FCP-Asso TV, *Metriche & KPI misurati — Stima contatti lordi: il calcolo del co-viewing* (estratto della Guida FCP Advanced TV, aggiornamento di gennaio 2025). A p. 1: co-viewing = AMR degli individui ÷ AMR delle famiglie con smart TV connessa, in modalità Live+VOSDAL, fascia 6:00–25:59, per network/editore. A p. 2: il fattore si calcola per semestre e il riferimento è la media dell'ultimo anno mobile (2 semestri), aggiornata a ogni semestre. [PDF](https://www.fcponline.it/wp-content/uploads/2025/01/Co-viewing-FCP-S1-2025.pdf)
2. FCP-Asso TV, *Linee guida Programmatic Connected TV* (2022). A p. 7: impression, unique browser, frequency e contatti lordi come definiti nella Guida Advanced TV. A p. 8: *Individual Impressions = impressions × Auditel coviewing factor*. [PDF](https://www.fcponline.it/wp-content/uploads/2021/10/PROGRAMMATIC-GUIDELINES_-FCP-ASSOTV_14072022b.pdf)
3. FCP-Asso TV, *Advanced TV: evoluzione, punti di forza e nuove opportunità*, Advanced TV Conference 2025. Conferma il set di metriche standard, dice che il frequency cap è gestito dai broadcaster e indica Auditel come soluzione di tracciamento terza. [PDF](https://eventi.engage.it/allegati/presentazione-fcp_advanced-tv-conference-2025_2003.pdf)
4. FCP-Asso TV, pagina dei documenti, con la Guida Advanced TV e i report semestrali sul co-viewing. [pagina](https://www.fcponline.it/fcp-assotv-documenti/)
5. Auditel, *Tracciamento CUSV*: "contatti lordi: LS moltiplicate per un fattore di coviewing". [pagina](https://www.auditel.it/tracciamento-cusv/)
6. Nielsen Italia, *What is co-viewing and why you should care* (2024). [pagina](https://www.nielsen.com/it/insights/2024/what-is-coviewing-and-why-you-should-care/)
7. Danaher, P. J. (2007). *Modeling Page Views Across Multiple Websites with an Application to Internet Reach and Frequency Prediction*. Marketing Science 26(3), 422–437. Usa la NBD per reach e frequenza. [DOI](https://doi.org/10.1287/mksc.1060.0226)
8. Formula di Sainsbury (duplicazione casuale): [Wikipedia, Reach (advertising)](https://en.wikipedia.org/wiki/Reach_(advertising)). Sui suoi limiti: [FLUZO, "How good is Sainsbury against reality"](https://www.fluzo.com/article/battle-of-century-how-good-is-sainsbury-against-reality).

Nessun documento interno di aziende o concessionarie è stato usato.

## Licenza

[MIT](LICENSE)
