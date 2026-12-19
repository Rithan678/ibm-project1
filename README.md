# IPL Match Intelligence (2008–2024)

## Project question

**Does winning the toss help an IPL team win the match, and how do season, team, venue, and scoring context change what we see?** The analysis uses match-level and ball-by-ball data. It describes patterns in the supplied dataset and does not claim that the toss or any single factor causes a result.

## Data

The project includes `matches.csv` and `deliveries.csv`, plus cleaned outputs under `cleaned/`. The dataset source listed for this project is [IPL Complete Dataset on Kaggle](https://www.kaggle.com/datasets/patrickb1912/ipl-complete-dataset-20082020). The local files cover seasons through 2024; check the source page and supplied CSVs for coverage/licensing details before redistributing the data.

## Run locally

Python 3.10 or later is recommended.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Streamlit prints a local URL, usually `http://localhost:8501`.

## Run the HTML browser dashboard

The project also includes a separate frontend built with plain HTML, CSS, and JavaScript. From the project root:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL, usually `http://localhost:5173`. The browser dashboard keeps the filters and analysis sections, and renders its charts in HTML/SVG. It does not use React or Streamlit.

To recreate cleaned files and the cleaning log from the raw CSVs:

```bash
python clean_data.py
```

The step-by-step analysis is in [`analysis.ipynb`](analysis.ipynb). The dashboard includes season/team filters, five KPIs, five charts, five numbered chart-backed insights, the cleaning log, a head-to-head matrix, and a descriptive pre/post-2023 scoring view.

## Project presentation

- PowerPoint: [`IPL_Project_Presentation.pptx`](IPL_Project_Presentation.pptx)
- Editable source: [`project_presentation.md`](project_presentation.md)

Before presenting, replace the marked placeholders with the registered email, genuine IBM Bob screenshots, a screenshot of the running app, and the public GitHub repository URL.

## Streamlit Community Cloud

**Live app:** _Not deployed yet._ Add the public Streamlit Community Cloud URL here after deployment.

To deploy, push this project to a GitHub repository, open [Streamlit Community Cloud](https://share.streamlit.io/), choose **Create app**, select the repository, branch, and `app.py`, then deploy. Keep `app.py`, `requirements.txt`, and the `cleaned/` directory in the repository because the app reads the cleaned CSV files at startup. Once the app is live, replace the status above with its share URL.

## Five-minute class demo

1. **0:00–0:40 — Question and data:** Introduce the toss question, the match and delivery tables, their row granularity, and the 2008–2024 coverage.
2. **0:40–1:20 — Cleaning:** Show the cleaning log; explain one standardization, one preserved missing value, and why flagged values were not silently removed.
3. **1:20–2:20 — Dashboard:** Set a season/team filter and point out the match, run, wicket, and toss KPIs; compare the season trend and toss-decision charts.
4. **2:20–3:40 — Findings:** Present the five numbered insights and explain each “so what,” including why an association is not proof of cause.
5. **3:40–4:30 — Explore:** Use the head-to-head matrix, then show the first-innings comparison before and after 2023.
6. **4:30–5:00 — Limitations and close:** State that the dataset does not identify impact-player substitutions, so the 2023 comparison is descriptive only. Close with the answer to the project question.

## Limitations

- Franchise names are harmonized across historical renames; the cleaning log records that operation.
- Match and delivery rows have different units of analysis and should not be joined without the match identifier.
- The supplied files do not record impact-player substitution usage. A before/after 2023 comparison cannot isolate the rule's effect.
- Historical team totals depend on season coverage and should not be read as a season-adjusted measure of team quality.
# ibm-project1
# ibm-project1
