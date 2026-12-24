"""Risk register analysis: scoring, heat map, exposure trend, ageing and register hygiene checks."""
import numpy as np
import pandas as pd

CATEGORIES = ["Consents", "Supply chain", "Ground conditions", "Outages", "Design", "Cost", "Safety", "Stakeholder"]


def sample_register(seed: int = 6) -> pd.DataFrame:
    """Monthly snapshots of a programme risk register (one row per risk per month)."""
    rng = np.random.default_rng(seed)
    rows = []
    risks = []
    for i in range(1, 91):
        risks.append({"risk_id": f"R{i:03d}", "project": f"Project {chr(65 + i % 6)}",
                      "category": str(rng.choice(CATEGORIES)), "owner": None if i % 23 == 0 else f"Owner {i % 9}",
                      "raised": pd.Timestamp("2024-06-01") + pd.Timedelta(days=int(rng.integers(0, 500))),
                      "p": int(rng.integers(1, 6)), "i": int(rng.integers(1, 6)),
                      "cost_impact_m": round(float(rng.gamma(2, 1.5)), 1), "closes_after": int(rng.integers(3, 30))})
    for m in pd.period_range("2025-01", "2025-12", freq="M"):
        snap = m.to_timestamp(how="end").normalize()
        for r in risks:
            if r["raised"] > snap:
                continue
            age_m = (snap - r["raised"]).days // 30
            status = "Closed" if age_m > r["closes_after"] else "Open"
            drift = int(rng.choice([-1, 0, 0, 0, 1]))
            r["p"] = int(np.clip(r["p"] + drift, 1, 5))
            rows.append({"snapshot": str(m), "risk_id": r["risk_id"], "project": r["project"], "category": r["category"],
                         "owner": r["owner"], "raised": r["raised"].date(), "probability": r["p"], "impact": r["i"],
                         "cost_impact_m": r["cost_impact_m"], "status": status,
                         "last_reviewed": (snap - pd.Timedelta(days=int(rng.choice([5, 20, 40, 120])))).date(),
                         "mitigation": "" if rng.random() < 0.08 else "Mitigation plan agreed"})
    return pd.DataFrame(rows)


def score(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["score"] = df.probability * df.impact
    df["rating"] = pd.cut(df.score, [0, 4, 11, 25], labels=["Low", "Medium", "High"]).astype(str)
    df["expected_value_m"] = (df.cost_impact_m * df.probability / 5).round(2)   # probability band -> 20%..100%
    return df


def heatmap_counts(current: pd.DataFrame) -> pd.DataFrame:
    open_ = current[current.status == "Open"]
    return (open_.pivot_table(index="impact", columns="probability", values="risk_id", aggfunc="count")
            .reindex(index=[5, 4, 3, 2, 1], columns=[1, 2, 3, 4, 5]).fillna(0).astype(int))


def exposure_trend(df: pd.DataFrame) -> pd.DataFrame:
    o = df[df.status == "Open"]
    return o.groupby("snapshot").agg(open_risks=("risk_id", "nunique"), high_risks=("rating", lambda s: (s == "High").sum()),
                                     expected_value_m=("expected_value_m", "sum")).round(1).reset_index()


def movers(df: pd.DataFrame, current: str, previous: str) -> pd.DataFrame:
    a = df[df.snapshot == previous].set_index("risk_id")["score"]
    b = df[(df.snapshot == current) & (df.status == "Open")].set_index("risk_id")
    out = b[["project", "category", "score"]].join(a.rename("previous_score"))
    out["change"] = out.score - out.previous_score.fillna(0)
    out["movement"] = np.select([out.previous_score.isna(), out.change > 0, out.change < 0], ["New", "Increased", "Decreased"], "Unchanged")
    return out[out.movement != "Unchanged"].sort_values("change", ascending=False).reset_index()


def hygiene(current: pd.DataFrame, as_of: pd.Timestamp, review_days: int = 90) -> pd.DataFrame:
    o = current[current.status == "Open"]
    checks = {
        "no owner": o.owner.isna(),
        "no mitigation for high risk": (o.rating == "High") & (o.mitigation.fillna("") == ""),
        f"not reviewed in {review_days} days": (as_of - pd.to_datetime(o.last_reviewed)).dt.days > review_days,
    }
    return pd.concat([o.loc[m, ["risk_id", "project", "rating"]].assign(check=name) for name, m in checks.items()], ignore_index=True)
