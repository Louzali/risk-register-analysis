# Risk Register Analysis

Monthly reporting on a programme risk register. It takes the register's month-end snapshots and produces the standard risk view for a project board: a probability × impact heat map, exposure trend, top risks, what moved since last month, and register hygiene checks for the risk owners.

## Analysis

- **Scoring**: score = probability × impact (1–5 scales), rated Low (≤4) / Medium (5–11) / High (≥12); expected value = cost impact × probability band.
- **Heat map** of open risks.
- **Exposure trend**: open risks, high risks and total expected value per month.
- **Movements**: new risks and risks whose score increased or decreased since the previous snapshot.
- **Top 10 open risks** and exposure by category.
- **Register hygiene**: open risks with no owner, high risks with no mitigation, risks not reviewed in 90 days.

## Run it

```bash
pip install -r requirements.txt
python run.py      # sample register in data/ on first run
pytest -q
```

Outputs in `outputs/`: `risk_report_<month>.xlsx`, `heatmap.png`, `exposure_trend.png`.

## Stack

Python, pandas, matplotlib, Excel (openpyxl), pytest
