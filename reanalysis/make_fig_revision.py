"""Figures for the revised manuscript (December 2026), grey scale, English, drawn at print size.

Fig. 1 (fig1_steps_v2.png): research steps, including the pre-registered revision experiment.
Fig. 2 (fig2_gate_v3.png): (a) Cohen's kappa of gate variants with the raters' majority decision,
                           (b) threshold sweep on the 57 unique steps.
Inputs (all produced by scripts in this folder): fig_data.json, table_iv_unique.json (gate_irr_reanalysis.py),
revision_dec2026.json (revision_dec2026.py). Run: python3 -I reanalysis/make_fig_revision.py
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.family": "serif", "font.size": 8.5, "mathtext.fontset": "stix"})

# ---------------------------------------------------------------- Fig. 1
steps = [
    ("1. Baseline\nsuite", "B1: 101 tests,\n10 runs on\nstaging and local"),
    ("2. Fault\nseeding", "25 faults;\nsuite run 3\ntimes per fault"),
    ("3. Pre-\nregistration", "17 scenarios\nand verdicts\nfrozen (Sep 2026)"),
    ("4. Agent\nruns", "6 configurations;\n4B and 8B\nrobustness runs"),
    ("5. Offline\nrating", "3 raters;\n70 steps,\n22 scripts"),
    ("6. Revision\nruns", "7 variants ×3,\n25 faults ×3\n(Dec 2026)"),
    ("7. Analysis", "flakiness, faults,\nsuccess, gate\nsignals, raters"),
]
fig = plt.figure(figsize=(7.0, 1.45), dpi=600)
ax = fig.add_axes([0, 0, 1, 1])
n = len(steps); w = 0.128; gap = (1 - 0.01 - w * n) / (n - 1)
for i, (head, body) in enumerate(steps):
    x = 0.005 + i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, 0.04), w, 0.92, boxstyle="round,pad=0,rounding_size=0.012",
                                linewidth=0.8, edgecolor="0.15", facecolor="0.93" if i != 5 else "0.80"))
    ax.text(x + w / 2, 0.77, head, ha="center", va="center", fontsize=7.2, fontweight="bold", linespacing=1.1)
    ax.text(x + w / 2, 0.33, body, ha="center", va="center", fontsize=6.6, linespacing=1.2)
    if i < n - 1:
        ax.annotate("", xy=(x + w + gap - 0.002, 0.5), xytext=(x + w + 0.002, 0.5),
                    arrowprops=dict(arrowstyle="->", color="0.2", lw=0.7, shrinkA=0, shrinkB=0))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
plt.savefig(os.path.join(HERE, "fig1_steps_v2.png"), dpi=600); plt.close()

# ---------------------------------------------------------------- Fig. 2
FD = json.load(open(os.path.join(HERE, "fig_data.json")))
T4 = json.load(open(os.path.join(HERE, "table_iv_unique.json")))
RD = json.load(open(os.path.join(HERE, "revision_dec2026.json")))
order = [("full (as implemented)", "Full gate"), ("self-ref rule only", "Self-referential rule only"),
         ("min(c_act,c_loc,c_orc), no self-ref rule", "Three signals, no rule"), ("c_loc only", r"$c^{\mathrm{loc}}$ only"),
         ("c_act only", r"$c^{\mathrm{act}}$ only"), ("c_orc only", r"$c^{\mathrm{orc}}$ only"), ("accept all", "Accept all")]
keys = [a for a, b in order][::-1]; labels = [b for a, b in order][::-1]
a0 = [FD["A0"][k]["kappa"] for k in keys]; un = [FD["unique"][k]["kappa"] for k in keys]
ci = {k: (T4.get(k) or {}).get("kappa_cluster_ci") for k in keys}

fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.0, 2.4), dpi=600, gridspec_kw={"width_ratios": [1.15, 1]})
y = np.arange(len(keys)); h = 0.38
ax.barh(y + h / 2, a0, h, color="0.25", label="A0 (21 steps)")
ax.barh(y - h / 2, un, h, color="0.78", edgecolor="0.25", linewidth=0.5, label="57 steps")
for i, k in enumerate(keys):
    if ci[k]:
        ax.errorbar(un[i], y[i] - h / 2, xerr=[[un[i] - ci[k][0]], [ci[k][1] - un[i]]], fmt="none", ecolor="black",
                    elinewidth=0.7, capsize=2)
    for x, v in ((1.46, a0[i]), (1.92, un[i])):
        ax.text(x, y[i], f"{v:.2f}".replace("-", "\u2212"), va="center", ha="right", fontsize=8.5)
for x, t in ((1.46, "A0"), (1.92, "57")):
    ax.text(x, len(keys) - 0.45, t, ha="right", va="bottom", fontsize=8.5, fontweight="bold")
ax.axvline(0, color="0.3", linewidth=0.6)
ax.set_yticks(y); ax.set_yticklabels(labels); ax.set_xlim(-0.3, 2.0); ax.set_ylim(-0.6, len(keys) + 0.35); ax.set_xticks([0, 0.5, 1.0])
ax.set_xlabel("Cohen's κ with the raters' majority decision")
ax.legend(loc="lower left", bbox_to_anchor=(0.14, 0.0), fontsize=7.8, frameon=False)
ax.set_title("(a) Gate variants", fontsize=8.5, loc="left")

sw = RD["R8_tau_sweep"]["57 unique steps (retrieval configurations)"]
tau = [r["tau"] for r in sw]
bx.step(tau, [r["coverage_pct"] for r in sw], where="pre", color="black", lw=1.4, label="Coverage")
bx.step(tau, [r["escalation_recall_pct"] for r in sw], where="pre", color="0.45", lw=1.4, ls="--", label="Escalation recall")
bx.step(tau, [r["auto_acceptance_error_pct"] for r in sw], where="pre", color="0.2", lw=1.4, ls=":", label="Auto-acceptance error")
bx.axvline(0.8, color="0.6", lw=0.7); bx.text(0.81, 3, r"$\tau$ = 0.8", fontsize=7.8, color="0.2")
bx.set_xlim(min(tau), 1.0); bx.set_ylim(0, 100)
bx.set_xlabel(r"Threshold $\tau$"); bx.set_ylabel("Percent")
bx.legend(loc="center left", bbox_to_anchor=(0.0, 0.67), fontsize=7.4, frameon=False)
bx.set_title(r"(b) Threshold sweep", fontsize=8.5, loc="left")
plt.tight_layout(w_pad=1.5)
plt.savefig(os.path.join(HERE, "fig2_gate_v3.png"), dpi=600); plt.close()
print("fig1_steps_v2.png, fig2_gate_v3.png")
