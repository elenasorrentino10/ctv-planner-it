# ctv-planner-it

**🇮🇹 Italiano** · [🇬🇧 English](#english)

> Un calcolatore per stimare quante persone raggiunge una campagna sulla TV connessa (CTV), quante volte e a che costo, usando le metriche della guida FCP-Asso TV.

![Pagina demo](docs/screenshot.png)

*Lo screenshot mostra la pagina demo con dati inventati (seme 42).*

## Il problema

Chi compra o vende pubblicità sulla CTV ragiona in **impression**, cioè quante volte lo spot è stato servito. Il mercato italiano pianifica però in **contatti**, cioè persone davanti allo schermo, e su un televisore spesso ci sono più persone insieme. Questo progetto fa i passaggi da impression a contatti, reach, frequenza e costi in modo trasparente, con formule leggibili e testate.

## Come funziona

| Passo | Formula | Dove |
|---|---|---|
| Co-viewing | media mobile degli ultimi *N* periodi della serie del fattore di co-viewing (di default 4 trimestri) | `coviewing_rolling`, `coviewing_current` |
| Contatti lordi | impression × fattore di co-viewing | `gross_contacts` |
| Reach e frequenza | distribuzione delle esposizioni con un **modello dichiarato**: binomiale negativa (NBD, parametro *k*) oppure Poisson. Reach = 1 − P(0 esposizioni), frequenza = media / reach | `exposure_pmf`, `reach_share` |
| Frequency cap | l'ad server si ferma a *cap* impression per device e serve le impression in eccesso ad altri device. Si cerca la media *m′* tale che E[min(N, cap)] = impression / universo device | `solve_capped_mean`, `capped_pmf` |
| CPM e costo per mille contatti | CPM = costo / impression × 1000; CPMC = costo / contatti × 1000 (= CPM / co-viewing) | `cpm_vs_cpmc` |
| Duplicazione tra editori | formula di Sainsbury: R = 1 − ∏(1 − rᵢ), con gli editori trattati come indipendenti | `combined_reach` |

Ci sono due livelli. Il **device** è il livello a cui l'ad server applica il cap. Gli **individui** si ottengono dai contatti lordi spalmati sull'universo degli individui.

Il calcolo esiste in due versioni identiche: `planner.py` (libreria e riga di comando) e `planner.js` (usato da `index.html`). Un test verifica che diano gli stessi numeri.

## Limiti dichiarati

- **Dati inventati.** Le serie di co-viewing, le impression, i CPM e gli universi della demo sono generati con un seme fisso (`demo_data(seed=42)`). Non sono dati Auditel né listini reali.
- **Stime da modello, non misure.** Reach e frequenza dipendono dal modello scelto e dal parametro *k*, che senza dati di panel non si può stimare. È un'ipotesi da cambiare.
- **Media mobile su 4 trimestri.** Le fonti pubbliche confermano *contatti = impression × fattore di co-viewing Auditel*. La finestra di 4 trimestri è una scelta di questo progetto per smussare la serie, non una regola citata dalle guide. Si può cambiare.
- **Impression, non legitimate stream.** Auditel calcola i contatti lordi sulle *legitimate stream*, che di solito sono meno delle impression. Qui si parte dalle impression.
- **Cap solo sui device.** Il cap non viene riportato sugli individui. A livello individui la frequenza non ha un tetto.
- **Duplicazione semplice.** Sainsbury assume che gli editori siano indipendenti. Di solito il pubblico è correlato, quindi la reach totale tende a essere sovrastimata.
- **Nessun dettaglio** per target, fascia oraria o area geografica.

## Come farlo girare

Serve solo Python 3.9 o più recente, senza librerie esterne.

```bash
python planner.py                   # report sui dati demo
python planner.py --json            # risultati in JSON
python planner.py --dump-demo > mio_piano.json
python planner.py --input mio_piano.json
python -m unittest discover -s tests -v
```

**Pagina demo:** apri `index.html` nel browser, non serve un server. Puoi cambiare universi, modello, *k*, editori, cap e serie di co-viewing, e i risultati si aggiornano subito. Il test di parità Python/JS richiede Node.js; se Node manca, quel test viene saltato.

## Sviluppi futuri

- Duplicazione con correlazione tra editori, per esempio la NBD multivariata (Danaher, 2007).
- Contatti calcolati sulle legitimate stream invece che sulle impression.
- Cap riportato sugli individui e reach per target.

## Fonti

Solo fonti pubbliche, consultate il 29/11/2026.

1. FCP-Asso TV, *Linee guida Programmatic Connected TV* (2022). A p. 7: i KPI "impression, unique browser, frequency e contatti lordi" definiti nella Guida Advanced TV. A p. 8: *Individual Impressions = impressions × Auditel coviewing factor*. [PDF](https://www.fcponline.it/wp-content/uploads/2021/10/PROGRAMMATIC-GUIDELINES_-FCP-ASSOTV_14072022b.pdf)
2. FCP-Asso TV, *Advanced TV: evoluzione, punti di forza e nuove opportunità*, Advanced TV Conference 2025: conferma del set di metriche standard, frequency cap gestito dai broadcaster, Auditel come tracciamento terzo. [PDF](https://eventi.engage.it/allegati/presentazione-fcp_advanced-tv-conference-2025_2003.pdf)
3. FCP-Asso TV, *Guida Advanced TV* (2021): il documento di riferimento citato dalle fonti 1 e 2. Il link pubblico non restituiva più il PDF al momento della consultazione, quindi il suo testo non è stato verificato direttamente. [link](https://www.fcponline.it/wp-content/uploads/2021/10/FCP-GUIDA-ADVANCED-TV-versione12.pdf)
4. Auditel, *Tracciamento CUSV*: "contatti lordi: LS moltiplicate per un fattore di coviewing", con le legitimate stream di almeno 300 ms. [pagina](https://www.auditel.it/tracciamento-cusv/)
5. Nielsen Italia, *What is co-viewing and why you should care* (2024). [pagina](https://www.nielsen.com/it/insights/2024/what-is-coviewing-and-why-you-should-care/)
6. Danaher, P. J. (2007). *Modeling Page Views Across Multiple Websites with an Application to Internet Reach and Frequency Prediction*. Marketing Science 26(3), 422–437. Usa la NBD per reach e frequenza. [DOI](https://doi.org/10.1287/mksc.1060.0226)
7. Formula di Sainsbury (duplicazione casuale): [Wikipedia, Reach (advertising)](https://en.wikipedia.org/wiki/Reach_(advertising)); per i suoi limiti: [FLUZO, "How good is Sainsbury against reality"](https://www.fluzo.com/article/battle-of-century-how-good-is-sainsbury-against-reality).

Nessun documento interno di aziende o concessionarie è stato usato.

## Licenza

MIT. Vedi [LICENSE](LICENSE).

---

<a id="english"></a>

# 🇬🇧 English

> A calculator that estimates how many people a Connected TV (CTV) campaign reaches, how often and at what cost, using the metrics of the Italian FCP-Asso TV guidelines.

![Demo page](docs/screenshot.png)

## The problem

CTV ads are bought and sold in **impressions**, the number of times an ad is served. The Italian market plans in **contacts**, the people in front of the screen, and a TV is often watched by several people at once. This project makes the steps from impressions to contacts, reach, frequency and costs transparent, with readable and tested formulas.

## How it works

| Step | Formula | Where |
|---|---|---|
| Co-viewing | rolling mean of the last *N* periods of the co-viewing factor series (default: 4 quarters) | `coviewing_rolling`, `coviewing_current` |
| Gross contacts | impressions × co-viewing factor | `gross_contacts` |
| Reach and frequency | exposure distribution from a **declared model**: negative binomial (NBD, shape *k*) or Poisson. Reach = 1 − P(0), frequency = mean / reach | `exposure_pmf`, `reach_share` |
| Frequency cap | the ad server stops at *cap* impressions per device and serves the extra impressions to other devices. Solves for *m′* with E[min(N, cap)] = impressions / device universe | `solve_capped_mean`, `capped_pmf` |
| CPM vs cost per thousand contacts | CPM = cost / impressions × 1000; CPMC = cost / contacts × 1000 (= CPM / co-viewing) | `cpm_vs_cpmc` |
| Cross-publisher duplication | Sainsbury formula: R = 1 − ∏(1 − rᵢ), with publishers treated as independent | `combined_reach` |

The **device** level is where the cap applies. The **individual** level spreads gross contacts over the individuals universe. The same logic lives in `planner.py` and `planner.js`, and a test checks that both give the same numbers.

## Declared limits

- **Invented data**, generated with a fixed seed. No Auditel figures and no real rate cards.
- **Model estimates, not measurements.** Results depend on the model and on *k*, which is an assumption.
- **The 4-quarter rolling window** is this project's smoothing choice. Public sources confirm only *contacts = impressions × Auditel co-viewing factor*.
- Auditel computes gross contacts on **legitimate streams**, which are usually fewer than impressions. Here the input is impressions.
- The cap applies to devices only. Sainsbury duplication assumes independence and usually overstates combined reach. There are no breakdowns by target, daypart or region.

## Run it

Requires Python 3.9+ and nothing else.

```bash
python planner.py
python planner.py --input my_plan.json --json
python -m unittest discover -s tests -v
```

Open `index.html` in a browser; no server is needed. The Python/JS parity test needs Node.js and is skipped if Node is missing.

## Sources

See the numbered list under **Fonti** above. All sources are public: FCP-Asso TV guidelines, Auditel CUSV page, Nielsen, Danaher (2007), and references on the Sainsbury formula. No internal company documents were used.

## License

MIT.
