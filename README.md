# Customer Segmentation Study

**Data Analysis Capstone | Salvatore Di Maria**

An explainable, reproducible customer segmentation study on the UCI Online Retail II dataset. The complete analysis and the interactive Dash application are contained in a single Jupyter notebook.

## Final Deliverables

- [Jupyter Notebook](customer_segmentation.ipynb) contains the data preparation, RFM analysis, K-means clustering, validation and interactive Dash dashboard.
- [Google Colab](https://colab.research.google.com/github/salvo1992/customer-segmentation-capstone/blob/main/customer_segmentation.ipynb) opens the notebook for execution in the browser.
- [Analytical Report](docs/analysis_report.md) explains the methods, findings, limitations and campaign recommendations.
- [PowerPoint Presentation](presentation/Customer_Segmentation_Study.pptx) summarizes the study in five slides.
- [Aggregate Results](outputs/) provides the ETL audit, model comparison, segment profiles, customer mix and key metrics.

The notebook also generates a local Plotly preview at `outputs/dashboard_snapshot.html`. The live segment selector runs in the notebook.

## Run in Google Colab (recommended for submission)

1. Open the public notebook in [Google Colab](https://colab.research.google.com/github/salvo1992/customer-segmentation-capstone/blob/main/customer_segmentation.ipynb), or upload it manually.
2. Select a CPU runtime and run the cells in order. The first code cell installs the tested dependency versions; restart the runtime if Colab asks.
3. The dataset downloads from the exact URL specified in the brief, unless a local copy exists at `data/raw/online_retail_ii.zip`.
4. The last code cell opens the Dash application inline. Keep the runtime connected while presenting it.
5. The analytical cells regenerate the aggregate outputs automatically. The live Dash server itself is not a permanent web deployment.

## Run in VS Code (Windows PowerShell)

Clone the repository and open it in VS Code. Install the Microsoft Python and Jupyter extensions.

```powershell
git clone https://github.com/salvo1992/customer-segmentation-capstone.git
cd customer-segmentation-capstone
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
code .
```

Open the notebook, select the `.venv` Python kernel, skip the installation cell if packages are already installed, and run in order. For a terminal-only pipeline check (no live server):

```powershell
python validate_pipeline.py
```

To execute and save notebook outputs with a local Jupyter kernel, run `python run_notebook.py`. The notebook ran successfully with a local Jupyter kernel and in Google Colab. The interactive dashboard was also tested in Colab with the Champions and At Risk filters.

## Key findings

| Metric | Result |
| --- | ---: |
| Original invoice lines | 1,067,371 |
| Retained purchase lines | 776,596 |
| Identified customers | 5,852 |
| Identified gross merchandise sales | £17,068,582.74 |
| Customers generating 80% of identified gross sales | 1,353 (23.1%) |

The chosen four customer groups are Champions, Cooling regulars, Recent light buyers and At Risk. See the analytical report for the full methodological caveats, comparison with all eligible gross sales and campaign proposals.

## Method and scope

- Both worksheets, all countries, December 2009–December 2011; no additional customer data.
- Gross positive merchandise purchase lines with valid customer IDs define the primary RFM scope. We audit anonymous sales separately. We calculate the value of negative-quantity merchandise returns from rows captured before excluding missing or invalid customer IDs.
- RFM = recency in days, distinct invoices, gross GBP monetary value.
- log1p then standardization, K-means, fixed seed, silhouette comparison.
- Customer shares, whole-cluster concentration, and proxy-based marketing experiments.
- No inferred demographics, actual churn predictions, actual price sensitivity or causal treatment effects.

## Reproducibility

`build_notebook.py` is the editable source for regenerating the notebook (**it overwrites notebook edits and outputs**). Make changes either in the builder and regenerate, or in the notebook directly and update the builder to match. The original workbook, generated HTML dashboard, local validation logs and personal study notes are intentionally excluded from Git. The notebook downloads the workbook and regenerates the outputs. Use `python -m unittest discover -s tests -v` for fixture-level tests.

## Source and acknowledgement

Chen, D. (2012). *Online Retail II* [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. CC BY 4.0.
See the notebook for the exact download source and library references.

AI assisted with the notebook structure, documentation and dashboard code. All analytical choices, calculations and conclusions must be reviewed, understood and verified by the student before submission. No external precomputed segmentation or AutoML is used.
