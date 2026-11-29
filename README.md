# HHTQD

A collaborative Business & Data Analytics project structured around the **SOAR** analytics workflow (Question → Data → Analysis → Results).

## Project Structure

```text
HHTQD/
├── data/
│   ├── raw/                 # Original, immutable datasets
│   └── processed/           # Cleaned and transformed datasets
├── docs/                    # Problem framing, analytical questions, data dictionary
├── notebooks/               # Numbered Jupyter/Colab notebooks & analysis scripts
├── dashboard/               # Power BI (.pbix) files & dashboard preview images
├── reports/                 # Final reports (.docx/.pdf) & exported figures
├── .gitignore               # Ignored temp, checkpoint, and environment files
├── CONTRIBUTING.md          # File naming & upload conventions for contributors
└── README.md                # Project overview
```

## Analytical Workflow

1. **Framing (`docs/`)**: Business context, decision problem, and structured analytical questions.
2. **Data Preparation (`data/`)**: Data ingestion, quality checks, cleaning, and feature transformations.
3. **Analysis (`notebooks/`)**:
   - Descriptive Analytics (KPIs, trends, segmentation)
   - Diagnostic Analytics (hypothesis testing, regression, root-cause analysis)
   - Predictive Analytics (baseline & out-of-sample forecasting/modeling)
   - Prescriptive Analytics (optimization, sensitivity analysis, decision rules)
4. **Results & Reporting (`dashboard/`, `reports/`)**: Interactive BI dashboards, key findings, actionable recommendations, and final report.

## Tech Stack

- **Data Processing & Modeling:** Python (Pandas, NumPy, Scikit-learn, etc.) / SQL
- **Visualization & BI:** Power BI, Matplotlib / Seaborn
- **Documentation:** Markdown, Word / LaTeX

## How to Contribute

See [CONTRIBUTING.md](./CONTRIBUTING.md) for instructions on uploading data, notebooks, dashboards, and reports into their corresponding folders.
