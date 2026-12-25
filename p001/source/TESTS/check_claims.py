"""Checks that numbers printed in pages, posts and documents match the result files. Exit code 1 on a mismatch."""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; A = R.parent.parent
J = lambda n: json.loads((R / "DATA" / f"{n}_results.json").read_text())
sys.path.insert(0, str(R / "APP"))
import kpi
S, I, M, P = J("scenario"), J("inversion"), J("maintenance"), J("predictive")
o = {"+".join(x["keys"]): x for x in S["options"]}
k = kpi.kpis(kpi.read("shift_log"), kpi.read("stop_log"), json.loads((R / "APP/config.json").read_text())["cost_usd"])
g = {p["policy"]: p["test_cost_per_h"] for p in P["gradual"]["policies"]}
SH = kpi.read("shift_log")
top = kpi.pareto(kpi.read("stop_log"))[0]
sep = sum(o[x]["des"]["parts"] for x in ("O1", "O4"))
F = {  # text that must appear -> (files, value from the results formatted the same way)
 "101 parts": f"{o['O1']['estimate']['naive']:.0f} parts", "31 ± 5": f"{o['O1']['des']['parts']:.0f} ± {o['O1']['des']['parts_ci']:.0f}",
 "113 ± 9": f"{o['O4']['des']['parts']:.0f} ± {o['O4']['des']['parts_ci']:.0f}", "209 ± 9": f"{o['O1+O4']['des']['parts']:.0f} ± {o['O1+O4']['des']['parts_ci']:.0f}",
 "30 months": f"{o['O1']['economics']['payback_months']:.0f} months", "4 months": f"{o['O1']['naive_economics']['payback_months']:.0f} months",
 "57.5%": f"{k['oee']*100:.1f}%", "53.7%": f"{k['arc_on_ratio']*100:.1f}%", "64 hours": f"{top['hours']:.0f} hours", "47%": f"{M['wear_out']['saving_vs_run_to_failure']*100:.0f}%",
 "41 parts": f"{I['month_to_month_sd_parts']:.0f} parts", "145": f"{sep:.0f}", "$0.45": f"${g['trend']:.2f}", "$0.72": f"${g['age']:.2f}", "$0.42": f"${g['limit']:.2f}",
 "101 against 12": f"{o['O1']['estimate']['naive']:.0f} against {o['O1']['estimate']['capped']:.0f}", "60.9%": f"{k['availability']*k['performance']*sum(r['total_count']-r['scrap'] for r in SH)/sum(r['total_count'] for r in SH)*100:.1f}%", "59.4%": f"{k['oee_excl_blocking']*100:.1f}%", "about 4%": f"about {-M['random']['saving_vs_run_to_failure']*100:.0f}%"}
docs = {p: p.read_text(encoding="utf-8") for p in [*R.glob("*.md"), R / "APP/web/index.html", *A.glob("0[567]_*/**/*.md")]}
bad = 0
for want, got in F.items():
    where = [p.name for p, t in docs.items() if want in t]
    ok = want == got and (where or not (A / "05_PORTFOLIO").exists())  # some numbers appear only in the private posts
    bad += not ok
    print("ok  " if ok else "FAIL", want, "| result:", got, "| used in", len(where), "file(s)")
flips = sum(not c["o4_better"] for c in I["cases"]); print("ok  " if flips == 3 and len(I["cases"]) == 8 else "FAIL", "ranking flips in", flips, "of", len(I["cases"])); bad += flips != 3
sys.exit(bool(bad))
