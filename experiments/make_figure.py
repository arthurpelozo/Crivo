"""Draws results/baselines.png from results/baselines.json."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "results"
r = json.loads((OUT / "baselines.json").read_text())
INK, SOFT, ACCENT = "#0B1220", "#A9B2C5", "#5A49C8"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": SOFT, "text.color": INK})
fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.3), gridspec_kw={"width_ratios": [1.15, 1]})

names = ["Formal writing", "Theme and genre", "Argument", "Cohesion", "Proposal"]
for shift, key, colour, label in [(-.13, "length", SOFT, "Only counts words"), (.13, "text", ACCENT, "Word statistics")]:
    for i, c in enumerate(["c1", "c2", "c3", "c4", "c5"]):
        s = r["agreement"][key][c]
        a.plot(s["qwk_95ci"], [i + shift] * 2, color=colour, lw=2.2, solid_capstyle="round")
        a.plot(s["qwk"], i + shift, "o", color=colour, ms=7, label=label if i == 0 else None)
a.set_yticks(range(5), names); a.invert_yaxis(); a.set_xlim(0, 1); a.tick_params(length=0)
a.set_xlabel("Agreement with the human grade (quadratic weighted kappa, 95% CI)")
a.set_title("On topics never seen in training", loc="left", fontsize=11, fontweight="bold")
a.legend(frameon=False, loc="upper right", fontsize=9)

m = r["manipulations"]["text"]
rows = [("Sentences in random order", "sentences_shuffled"), ("Words in random order", "words_shuffled"), ("The same essay pasted twice", "padded")]
for i, (label, key) in enumerate(rows):
    v = m[key]["mean_change_points"]
    b.barh(i, v, color=ACCENT, height=.42)
    b.text(max(v, 0) + 6, i, f"{v:+.0f}", va="center", fontweight="bold")
b.set_yticks(range(3), [x[0] for x in rows]); b.invert_yaxis(); b.set_xlim(-20, 300); b.axvline(0, color=SOFT, lw=1); b.tick_params(length=0)
b.set_xlabel("Mean change in the grade, out of 1,000 points")
b.set_title("What word statistics reward", loc="left", fontsize=11, fontweight="bold")
fig.tight_layout(w_pad=3)
fig.savefig(OUT / "baselines.png", dpi=170)
