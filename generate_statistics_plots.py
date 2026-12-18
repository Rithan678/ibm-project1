from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "statistics" / "plots"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

summary = json.loads((BASE_DIR / "statistics" / "statistics_summary.json").read_text(encoding="utf-8"))
sampling = pd.read_csv(BASE_DIR / "statistics" / "sampling_means.csv")

plt.style.use("dark_background")

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].hist(sampling["n30_mean"], bins=40, color="#dff55a", edgecolor="#dff55a")
axes[0].axvline(summary["main_summary"]["mean"], color="#38c7bd", linestyle="--", label="Population mean")
axes[0].set_title("1,000 sample means, n=30")
axes[0].set_xlabel("Sample mean")
axes[0].legend()

axes[1].hist(sampling["n300_mean"], bins=40, color="#38c7bd", edgecolor="#38c7bd")
axes[1].axvline(summary["main_summary"]["mean"], color="#dff55a", linestyle="--", label="Population mean")
axes[1].set_title("1,000 sample means, n=300")
axes[1].set_xlabel("Sample mean")
axes[1].legend()
fig.tight_layout()
sampling_path = OUTPUT_DIR / "sampling_means.png"
fig.savefig(sampling_path, dpi=160, bbox_inches="tight")
plt.close(fig)

stratified = summary["stratified_sample"]
labels = ["bat", "field"]
population = [stratified["population_shares"].get(label, 0) * 100 for label in labels]
sample = [stratified["stratified_shares"].get(label, 0) * 100 for label in labels]
x = range(len(labels))
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar([i - .18 for i in x], population, width=.36, label="Population", color="#9aa6a3")
ax.bar([i + .18 for i in x], sample, width=.36, label="Stratified sample", color="#dff55a")
ax.set_xticks(list(x), labels)
ax.set_ylabel("Share (%)")
ax.set_title("Population vs stratified sample shares")
ax.legend()
fig.tight_layout()
stratified_path = OUTPUT_DIR / "stratified_shares.png"
fig.savefig(stratified_path, dpi=160, bbox_inches="tight")
plt.close(fig)

print(json.dumps({
    "sampling_means": str(sampling_path.relative_to(BASE_DIR)),
    "stratified_shares": str(stratified_path.relative_to(BASE_DIR)),
}, indent=2))
