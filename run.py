"""Build the monthly risk report: python run.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import risks  # noqa: E402

DATA, OUT = Path("data"), Path("outputs")


def draw_heatmap(hm: pd.DataFrame, path: Path) -> None:
    score = np.outer([5, 4, 3, 2, 1], [1, 2, 3, 4, 5])
    colors = np.where(score >= 12, 2, np.where(score >= 5, 1, 0))
    cmap = matplotlib.colors.ListedColormap(["#8BC34A", "#FFC107", "#E53935"])
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    ax.imshow(colors, cmap=cmap, vmin=0, vmax=2)
    for (y, x), n in np.ndenumerate(hm.values):
        ax.text(x, y, str(n) if n else "", ha="center", va="center", fontsize=12, fontweight="bold")
    ax.set_xticks(range(5), [1, 2, 3, 4, 5]); ax.set_yticks(range(5), [5, 4, 3, 2, 1])
    ax.set_xlabel("Probability"); ax.set_ylabel("Impact"); ax.set_title("Open risks by probability and impact")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def main() -> None:
    src = DATA / "risk_register_snapshots.csv"
    if not src.exists():
        DATA.mkdir(exist_ok=True)
        risks.sample_register().to_csv(src, index=False)
    df = risks.score(pd.read_csv(src))
    snaps = sorted(df.snapshot.unique())
    cur, prev = snaps[-1], snaps[-2]
    current = df[df.snapshot == cur]
    as_of = pd.Period(cur).to_timestamp(how="end").normalize()

    hm = risks.heatmap_counts(current)
    trend = risks.exposure_trend(df)
    mv = risks.movers(df, cur, prev)
    hyg = risks.hygiene(current, as_of)
    top = current[current.status == "Open"].sort_values(["score", "expected_value_m"], ascending=False).head(10)
    by_cat = current[current.status == "Open"].groupby("category").agg(open=("risk_id", "count"), expected_value_m=("expected_value_m", "sum")).round(1).sort_values("expected_value_m", ascending=False)

    OUT.mkdir(exist_ok=True)
    draw_heatmap(hm, OUT / "heatmap.png")
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.plot(trend.snapshot, trend.expected_value_m, marker="o", label="Expected value £m")
    ax2 = ax.twinx(); ax2.bar(trend.snapshot, trend.high_risks, alpha=0.25, color="red", label="High risks")
    ax.set_title("Risk exposure trend"); ax.tick_params(axis="x", rotation=45); ax.set_ylabel("£m"); ax2.set_ylabel("High risks")
    fig.tight_layout(); fig.savefig(OUT / "exposure_trend.png", dpi=130); plt.close(fig)

    with pd.ExcelWriter(OUT / f"risk_report_{cur}.xlsx", engine="openpyxl") as xl:
        trend.to_excel(xl, sheet_name="Exposure trend", index=False)
        top.to_excel(xl, sheet_name="Top 10 risks", index=False)
        mv.to_excel(xl, sheet_name="Movements", index=False)
        by_cat.to_excel(xl, sheet_name="By category")
        hm.to_excel(xl, sheet_name="Heat map")
        hyg.to_excel(xl, sheet_name="Register hygiene", index=False)
    last = trend.iloc[-1]
    print(f"{cur}: {last.open_risks} open risks, {last.high_risks} high, expected value £{last.expected_value_m}m")
    print(f"movements vs {prev}:", mv.movement.value_counts().to_dict())
    print("hygiene findings:", hyg.check.value_counts().to_dict())
    print(f"report -> {OUT / f'risk_report_{cur}.xlsx'}")


if __name__ == "__main__":
    main()
