"""Fig. 2 of the revised manuscript (single-column-width figure, grey scale, English).

(a) Cohen's kappa with the raters' majority decision on the 57 unique steps, three gate variants, with
    cluster-bootstrap 95% CI. Values come from table_iv_unique.json (gate_irr_reanalysis.py).
(b) Threshold sweep on the 57 unique steps. Values come from revision_dec2026.json (revision_dec2026.py).
Output: fig2_manuscript.png (4170 x 1320 px, 600 dpi). Run: python3 -I reanalysis/make_fig2_manuscript.py
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.family": "serif", "font.size": 8.5, "mathtext.fontset": "stix"})
T4 = json.load(open(os.path.join(HERE, "table_iv_unique.json")))
RD = json.load(open(os.path.join(HERE, "revision_dec2026.json")))

rows = [("full (as implemented)", "Full gate"), ("self-ref rule only", "Rule only"),
        ("min(c_act,c_loc,c_orc), no self-ref rule", "Scores only")]
fig, (ax, bx) = plt.subplots(1, 2, figsize=(4170 / 600, 1320 / 600), dpi=600, gridspec_kw={"width_ratios": [1.15, 1]})
n = len(rows)
for i, (k, lab) in enumerate(rows):
    y = n - 1 - i
    kap = T4[k]["kappa"]; lo, hi = T4[k]["kappa_cluster_ci"]
    ax.errorbar(kap, y, xerr=[[kap - lo], [hi - kap]], fmt="o", color="0.15", ecolor="0.15", elinewidth=1.1, capsize=2.5, ms=4.5)
    ax.text(kap, y + 0.22, f"{kap:.3f}".replace("-", "−"), ha="center", va="bottom", fontsize=8.5)
ax.axvline(0, color="0.55", lw=0.8)
ax.set_yticks(range(n)); ax.set_yticklabels([lab for _, lab in rows][::-1])
ax.set_ylim(-0.6, n - 0.25); ax.set_xlim(-0.33, 1.12); ax.set_xticks([-0.25, 0, 0.25, 0.5, 0.75, 1])
ax.set_xticklabels(["−0.25", "0", "0.25", "0.50", "0.75", "1"])
ax.set_xlabel("Cohen’s κ"); ax.set_title("(a) Agreement by gate variant", fontsize=9)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)

sw = RD["R8_tau_sweep"]["57 unique steps (retrieval configurations)"]
tau = [r["tau"] for r in sw]
bx.step(tau, [r["coverage_pct"] for r in sw], where="pre", color="0.05", lw=1.6, label="Coverage")
bx.step(tau, [r["escalation_recall_pct"] for r in sw], where="pre", color="0.35", lw=1.6, ls="--", label="Escalation recall")
bx.step(tau, [r["auto_acceptance_error_pct"] for r in sw], where="pre", color="0.1", lw=1.6, ls=":", label="Auto-acceptance error")
bx.axvline(0.8, color="0.6", lw=0.9); bx.text(0.79, 3, "τ = 0.8", fontsize=8.5, color="0.2", ha="right")
bx.set_xlim(0, 1); bx.set_ylim(0, 100); bx.set_yticks([0, 25, 50, 75, 100]); bx.set_xticks([0, 0.25, 0.5, 0.75, 1])
bx.set_xticklabels(["0", "0.25", "0.50", "0.75", "1"])
bx.set_xlabel("Threshold τ"); bx.set_ylabel("Percent"); bx.set_title("(b) Threshold sweep", fontsize=9)
bx.legend(loc="center left", bbox_to_anchor=(0.0, 0.67), fontsize=8.5, frameon=False, handlelength=2.2)
for s in ("top", "right"): bx.spines[s].set_visible(False)
plt.tight_layout(w_pad=1.5)
plt.savefig(os.path.join(HERE, "fig2_manuscript.png"), dpi=600); plt.close()
print("fig2_manuscript.png")
