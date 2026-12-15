"""Test Leif's Pandora prediction #1 on AdSERP: do gaze regressions concentrate
on the block that is finally clicked?

Reuses allserp_descriptives.process_trial unchanged (typed_gapfill, screenshot
space). Repro gate: the organic and dd_top regressive-share-of-fixated must match
the shipped v4 Table 1 (56.8 %, 83.6 %) before any new number is reported.
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allserp_descriptives as ad  # noqa: E402

ad.SPACE = "screenshot"
aois_by_trial = ad.load_typed_aois(ad.CSV_BY_FLAVOR["typed_gapfill"])

fix = Counter(); reg = Counter()
n_trials = 0
one_click = 0
regfix_total = regfix_on_click = 0          # regressive fixations
ret_total = ret_on_click = 0                # distinct returns
per_trial_share = []                        # per-trial share of returns on clicked
regressed_aois = regressed_clicked = 0      # AOIs with >=1 distinct return
n_regressed_per_trial = []
clicked_has_return = 0
per_ppt = defaultdict(lambda: [0, 0])       # ppt -> [returns on clicked, returns]

for tid in sorted(aois_by_trial):
    per = ad.process_trial(tid, aois_by_trial[tid])
    if per is None:
        continue
    n_trials += 1
    for info in per.values():
        if info["fixation_count"] > 0:
            fix[info["etype"]] += 1
            if info["regressive_fix_count"] > 0:
                reg[info["etype"]] += 1
    clicked = [r for r, i in per.items() if i["click_count"] > 0]
    if len(clicked) != 1:
        continue  # keep trials whose clicks all land on one main-axis AOI
    one_click += 1
    c = clicked[0]
    t_ret = sum(i["distinct_returns"] for i in per.values())
    t_reg = sum(i["regressive_fix_count"] for i in per.values())
    regfix_total += t_reg
    regfix_on_click += per[c]["regressive_fix_count"]
    ret_total += t_ret
    ret_on_click += per[c]["distinct_returns"]
    if per[c]["distinct_returns"] > 0:
        clicked_has_return += 1
    if t_ret:
        per_trial_share.append(per[c]["distinct_returns"] / t_ret)
    nreg = sum(1 for i in per.values() if i["distinct_returns"] > 0)
    n_regressed_per_trial.append(nreg)
    regressed_aois += nreg
    regressed_clicked += 1 if per[c]["distinct_returns"] > 0 else 0
    ppt = tid.split("-")[0]
    per_ppt[ppt][0] += per[c]["distinct_returns"]
    per_ppt[ppt][1] += t_ret

print(f"trials processed {n_trials}")
gate = {"organic": 56.8, "dd_top": 83.6}
ok = True
for et, want in gate.items():
    got = 100 * reg[et] / fix[et]
    print(f"GATE {et}: regressive share of fixated {got:.1f}% (shipped {want}%)")
    ok &= abs(got - want) < 0.15
print("GATE", "PASS" if ok else "FAIL")
if not ok:
    sys.exit(1)

print(f"single-AOI-click trials {one_click}")
print(f"clicked AOI received >=1 distinct return: {100*clicked_has_return/one_click:.1f}%")
print(f"distinct returns landing on clicked AOI (pooled): {100*ret_on_click/ret_total:.1f}% of {ret_total}")
print(f"regressive fixations on clicked AOI (pooled): {100*regfix_on_click/regfix_total:.1f}% of {regfix_total}")
print(f"per-trial share of returns on clicked: median {100*median(per_trial_share):.1f}% (n={len(per_trial_share)})")
print(f"AOIs regressed to per trial: median {median(n_regressed_per_trial)}, mean {sum(n_regressed_per_trial)/len(n_regressed_per_trial):.2f}")
print(f"regressed-to AOIs that are the clicked one: {100*regressed_clicked/regressed_aois:.1f}% of {regressed_aois}")
shares = sorted(100 * a / b for a, b in per_ppt.values() if b)
print(f"per-participant share of returns on clicked: min {shares[0]:.1f} median {median(shares):.1f} max {shares[-1]:.1f} (n={len(shares)})")
