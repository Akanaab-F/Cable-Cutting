import os
import math
from dataclasses import asdict
import pandas as pd

from optimize_cable_cutting import (
    read_input_excel,
    run_heuristic_dynamic,
    DRUM_CAPACITY_M,
    Site,
    RunItem,
)


INPUT_FILE = "Cable Cutting plan for 100 sites Batch2.xlsx"
SHEET_NAME = None  # auto-detect
ALLOWED_DEVIATION_M = 1.0


def to_two_runs(sites):
    new_sites = []
    runs_2 = []
    for site_index, s in enumerate(sites):
        total_req = float(s.total_requirement_m)
        per_run = math.ceil(total_req / 2.0)
        new_site = Site(
            site_id=s.site_id,
            site_name=s.site_name,
            total_requirement_m=total_req,
            per_run_m=per_run,
            per_run_with_tolerance_m=min(per_run, DRUM_CAPACITY_M),
            sbc=getattr(s, "sbc", None),
        )
        idx = len(new_sites)
        new_sites.append(new_site)
        for run_num in range(1, 3):
            runs_2.append(RunItem(
                site_index=idx,
                site_id=s.site_id,
                site_name=s.site_name,
                run_number=run_num,
                required_length_m=per_run,
                planned_length_m=min(per_run, DRUM_CAPACITY_M),
                sbc=getattr(s, "sbc", None),
            ))
    return new_sites, runs_2


def main():
    base = os.path.abspath(INPUT_FILE)

    # Auto-detect sheet containing SBC and required columns if SHEET_NAME is None
    sheet_to_use = SHEET_NAME
    if sheet_to_use is None:
        xls = pd.ExcelFile(base, engine="openpyxl")
        chosen = None
        for sname in xls.sheet_names:
            try:
                tmp = pd.read_excel(base, engine="openpyxl", sheet_name=sname, nrows=5)
            except Exception:
                continue
            cols = [str(c).strip().lower() for c in tmp.columns]
            has_site = any("site" in c and ("id" in c or "name" in c) for c in cols)
            has_total = any("total" in c and "require" in c for c in cols)
            has_sbc = any(c == "sbc" or "sbc" in c for c in cols)
            if has_site and has_total and has_sbc:
                chosen = sname
                break
        sheet_to_use = chosen if chosen is not None else None

    df, sites, _runs_6 = read_input_excel(base, tolerance_per_run_m=0.0, sheet_name=sheet_to_use)

    # Convert to 2 runs per site (4th sector)
    sites2, runs2 = to_two_runs(sites)

    # SBC-focused optimization (grouping by SBC)
    assign_b, rem_b = run_heuristic_dynamic(runs2, allowed_deviation_m=ALLOWED_DEVIATION_M, group_by_sbc=True)

    out_path = os.path.join(os.path.dirname(base), "4th_Sector_Cutting_Plan.xlsx")
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        pd.DataFrame([
            {
                "Site ID": s.site_id,
                "Site Name": s.site_name,
                "SBC": getattr(s, "sbc", None),
                "Total Requirement (m)": s.total_requirement_m,
                "Per run (ceil) (m)": s.per_run_m,
            }
            for s in sites2
        ]).to_excel(writer, index=False, sheet_name="Sites")

        # SBC grouped plan
        df_b = pd.DataFrame([{**asdict(a)} for a in assign_b])
        df_b.to_excel(writer, index=False, sheet_name="Heuristic_SBC")
        pd.DataFrame(
            [{"DrumID": d, "Remaining (m)": round(r, 3)} for d, r in sorted(rem_b.items())]
        ).to_excel(writer, index=False, sheet_name="Heuristic_SBC_Drums")

        # Plan Overview (per-site drums and runs per drum)
        def build_overview(assign_df: pd.DataFrame) -> pd.DataFrame:
            meta = {(s.site_id, s.site_name): (s.total_requirement_m, s.per_run_m, getattr(s, "sbc", None)) for s in sites2}
            rows = []
            if assign_df.empty:
                return pd.DataFrame()
            for (sid, sname), g in assign_df.groupby(["site_id", "site_name"], dropna=False):
                drums = sorted(g["drum_id"].unique())
                drums_used_str = ", ".join(drums)
                cnt = g.groupby("drum_id").size().reset_index(name="runs")
                sums = g.groupby("drum_id")["cut_length_m"].sum().reset_index(name="meters")
                runs_per_drum_str = ", ".join([f"{r['drum_id']}:{int(r['runs'])}" for _, r in cnt.sort_values('drum_id').iterrows()])
                meters_per_drum_str = ", ".join([f"{r['drum_id']}:{int(r['meters'])}" for _, r in sums.sort_values('drum_id').iterrows()])
                total_req, per_run, sbc = meta.get((sid, sname), (None, None, None))
                rows.append({
                    "Site ID": sid,
                    "Site Name": sname,
                    "SBC": sbc,
                    "Total Requirement (m)": total_req,
                    "Per run (ceil) (m)": per_run,
                    "Drums Used": drums_used_str,
                    "Runs per Drum": runs_per_drum_str,
                    "Meters per Drum": meters_per_drum_str,
                })
            return pd.DataFrame(rows)

        pov_b = build_overview(df_b)
        if not pov_b.empty:
            pov_b.to_excel(writer, index=False, sheet_name="Plan_Overview")

        # Summary
        if not df_b.empty:
            sbc_per_drum_b = df_b.groupby("drum_id")["sbc"].nunique().reset_index(name="SBC Count")
            drums_one_sbc_b = int((sbc_per_drum_b["SBC Count"] == 1).sum())
            total_cut_b = float(df_b['cut_length_m'].sum())
            total_drums_b = int(len(rem_b))
            total_capacity_b = total_drums_b * DRUM_CAPACITY_M
            total_waste_b = float(sum(rem_b.values()))
            utilization_b = round(100.0 * (total_capacity_b - total_waste_b) / total_capacity_b, 2) if total_capacity_b else 0.0

            summary_rows_b = [
                {"Metric": "Drums Used", "Value": total_drums_b},
                {"Metric": "Total Cut (m)", "Value": round(total_cut_b, 3)},
                {"Metric": "Total Waste (m)", "Value": round(total_waste_b, 3)},
                {"Metric": "Utilization (%)", "Value": utilization_b},
                {"Metric": "Drums exclusive to one SBC", "Value": drums_one_sbc_b},
            ]
            pd.DataFrame(summary_rows_b).to_excel(writer, index=False, sheet_name="Summary")
            sbc_per_drum_b.to_excel(writer, index=False, sheet_name="Drum_SBC_Count")
            
            # Per-SBC stats
            sbc_drums_used_b = df_b.groupby("sbc")["drum_id"].nunique().reset_index(name="Drums Used")
            drum_sbc_list_b = df_b.groupby("drum_id")["sbc"].agg(lambda s: sorted(set(s))).reset_index(name="SBCs")
            drum_sbc_list_b["SBC Count"] = drum_sbc_list_b["SBCs"].apply(len)
            exclusive_b = drum_sbc_list_b[drum_sbc_list_b["SBC Count"] == 1]
            exclusive_counts_b = (
                exclusive_b.assign(sbc=exclusive_b["SBCs"].apply(lambda lst: lst[0]))
                .groupby("sbc")["drum_id"].nunique()
                .reset_index(name="Exclusive Drums")
            )
            sbc_stats_b = sbc_drums_used_b.merge(exclusive_counts_b, on="sbc", how="left").fillna({"Exclusive Drums": 0}).sort_values("Drums Used", ascending=False)
            sbc_stats_b.to_excel(writer, index=False, sheet_name="SBC_Drum_Stats")
            
            many_sbc_drums_b = drum_sbc_list_b[drum_sbc_list_b["SBC Count"] > 3].copy()
            many_sbc_drums_b["SBCs"] = many_sbc_drums_b["SBCs"].apply(lambda lst: ", ".join(lst))
            many_sbc_drums_b.sort_values("SBC Count", ascending=False).to_excel(writer, index=False, sheet_name="Drums_Mixing_Many_SBCs")

            # SBC to Drums map
            sbc_drum_map_b = (
                df_b.groupby("sbc")["drum_id"].agg(lambda s: sorted(set(s))).reset_index()
                .rename(columns={"drum_id": "Drums"})
            )
            sbc_drum_map_b["Drum Count"] = sbc_drum_map_b["Drums"].apply(len)
            sbc_drum_map_b["Drums"] = sbc_drum_map_b["Drums"].apply(lambda lst: ", ".join(lst))
            sbc_drum_map_b.to_excel(writer, index=False, sheet_name="SBC_Drum_Map")

    print(f"WROTE {out_path}")


if __name__ == "__main__":
    main()


