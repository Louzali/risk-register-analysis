import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import risks  # noqa: E402


def test_scoring_bands():
    df = pd.DataFrame({"probability": [1, 2, 5], "impact": [4, 3, 5], "cost_impact_m": [1.0, 1.0, 2.0]})
    s = risks.score(df)
    assert s.score.tolist() == [4, 6, 25]
    assert s.rating.tolist() == ["Low", "Medium", "High"]
    assert s.expected_value_m.tolist() == [0.2, 0.4, 2.0]


def test_heatmap_counts_only_open_risks():
    cur = pd.DataFrame({"risk_id": ["a", "b", "c"], "probability": [5, 5, 1], "impact": [5, 5, 1], "status": ["Open", "Open", "Closed"]})
    hm = risks.heatmap_counts(cur)
    assert hm.loc[5, 5] == 2 and hm.values.sum() == 2


def test_movers_and_hygiene():
    df = risks.score(risks.sample_register())
    mv = risks.movers(df, "2025-12", "2025-11")
    assert set(mv.movement) <= {"New", "Increased", "Decreased"}
    cur = df[df.snapshot == "2025-12"]
    hyg = risks.hygiene(cur, pd.Timestamp("2025-12-31"))
    assert "no owner" in set(hyg.check)
