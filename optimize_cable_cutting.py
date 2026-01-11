#!/usr/bin/env python3
import argparse
import math
import os
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional

import pandas as pd

# Optional MILP imports guarded at runtime
try:
    import pulp
except Exception:
    pulp = None


DRUM_CAPACITY_M = 500.0
DEFAULT_TOLERANCE_PER_RUN_M = 0.0
DEFAULT_ALLOWED_DEVIATION_M = 0.0


@dataclass
class Site:
    site_id: str
    site_name: str
    total_requirement_m: float
    per_run_m: float
    per_run_with_tolerance_m: float
    sbc: Optional[str] = None


@dataclass
class RunItem:
    site_index: int
    site_id: str
    site_name: str
    run_number: int
    required_length_m: float  # base required per-run (ceil(total/6))
    planned_length_m: float   # required + tolerance (capped to capacity)
    sbc: Optional[str] = None


@dataclass
class CutAssignment:
    drum_id: str
    site_id: str
    site_name: str
    run_number: int
    cut_length_m: float
    deviation_m: float
    remaining_after_m: float
    method: str  # Heuristic or MILP
    sbc: Optional[str] = None


class HeuristicPacker:
    def __init__(self, drum_count: int, capacity: float, allowed_deviation_m: float = 0.0, group_by_site: bool = True):
        self.capacity = capacity
        self.drum_ids = [f"D{str(i+1).zfill(3)}" for i in range(drum_count)]
        self.remaining: Dict[str, float] = {d: capacity for d in self.drum_ids}
        self.cuts_by_drum: Dict[str, List[CutAssignment]] = {d: [] for d in self.drum_ids}
        self.allowed_deviation_m = max(0.0, allowed_deviation_m)
        self.group_by_site = group_by_site

    def _best_fit_drum(self, length: float, preferred_drums: List[str]) -> Optional[str]:
        candidates = []
        for drum_id in preferred_drums:
            rem = self.remaining[drum_id]
            if rem >= length:
                candidates.append((rem - length, drum_id))
        if candidates:
            candidates.sort()
            return candidates[0][1]
        return None

    def _best_fit_any(self, length: float) -> Optional[str]:
        candidates = []
        for drum_id, rem in self.remaining.items():
            if rem >= length:
                candidates.append((rem - length, drum_id))
        if candidates:
            candidates.sort()
            return candidates[0][1]
        return None

    def assign(self, runs: List[RunItem]) -> Tuple[List[CutAssignment], Dict[str, float]]:
        assignments: List[CutAssignment] = []

        def choose_integer_cut(length: float, rem: float) -> Tuple[Optional[float], Optional[float]]:
            # Enforce integer cut length within allowed deviation and remaining capacity
            if self.allowed_deviation_m <= 1e-12:
                # Require exact integer equal to length
                if abs(length - round(length)) <= 1e-9 and rem >= round(length):
                    cut = float(int(round(length)))
                    return cut, cut - length
                return None, None
            lower = math.ceil(length - self.allowed_deviation_m)
            upper = math.floor(min(length + self.allowed_deviation_m, rem))
            if upper < lower or upper < 0:
                return None, None
            # Prefer the integer closest to length
            candidates = list(range(lower, upper + 1))
            best = min(candidates, key=lambda v: (abs(v - length), -v))
            return float(best), float(best - length)

        if self.group_by_site:
            # Group by site to try to keep runs together
            runs_by_site: Dict[int, List[RunItem]] = {}
            for item in runs:
                runs_by_site.setdefault(item.site_index, []).append(item)

            # Sort sites by decreasing planned run length (ties by site_id)
            site_order = sorted(runs_by_site.keys(), key=lambda s: (-runs_by_site[s][0].planned_length_m, str(runs_by_site[s][0].site_id)))

            for site_idx in site_order:
                site_runs = runs_by_site[site_idx]
                site_runs_sorted = sorted(site_runs, key=lambda r: -r.planned_length_m)

                # Keep track of drums already used by this site to keep runs together
                used_drums_for_site: List[str] = []

                for r in site_runs_sorted:
                    length = r.planned_length_m

                    # First try drums already used by this site
                    drum_id = self._best_fit_drum(length, used_drums_for_site)

                    # Then try any drum
                    if drum_id is None:
                        drum_id = self._best_fit_any(length)

                    if drum_id is None:
                        # Try any drum within allowed deviation (integerized)
                        drum_id_alt = None
                        choice = None
                        for d_id, rem in self.remaining.items():
                            cut, dev = choose_integer_cut(length, rem)
                            if cut is None:
                                continue
                            # Select drum that leaves least remaining (best fit)
                            if drum_id_alt is None or (self.remaining[d_id] - cut) < (self.remaining[drum_id_alt] - choice[0]):
                                drum_id_alt = d_id
                                choice = (cut, dev)
                        if drum_id_alt is None:
                            raise RuntimeError("Insufficient drum capacity to place all runs with allowed deviation.")
                        drum_id = drum_id_alt
                        rem = self.remaining[drum_id]
                        cut_length, deviation = choice
                    else:
                        # Integer cut on chosen drum
                        rem = self.remaining[drum_id]
                        cut_length, deviation = choose_integer_cut(length, rem)
                        if cut_length is None:
                            # Fallback: treat as not placeable on this drum
                            raise RuntimeError("Insufficient drum capacity to place all runs with allowed deviation.")

                    new_remaining = rem - cut_length
                    self.remaining[drum_id] = new_remaining

                    assignment = CutAssignment(
                        drum_id=drum_id,
                        site_id=r.site_id,
                        site_name=r.site_name,
                        run_number=r.run_number,
                        cut_length_m=float(int(round(cut_length))),
                        deviation_m=round(deviation, 3),
                        remaining_after_m=float(int(round(new_remaining))),
                        method="Heuristic",
                        sbc=getattr(r, 'sbc', None),
                    )
                    self.cuts_by_drum[drum_id].append(assignment)
                    assignments.append(assignment)

                    if drum_id not in used_drums_for_site:
                        used_drums_for_site.append(drum_id)
        else:
            # Simple Best-Fit Decreasing across all runs
            all_runs_sorted = sorted(runs, key=lambda r: -r.planned_length_m)
            for r in all_runs_sorted:
                length = r.planned_length_m
                drum_id = self._best_fit_any(length)
                if drum_id is None:
                    # Try any drum with integerized cut
                    drum_id_alt = None
                    choice = None
                    for d_id, rem in self.remaining.items():
                        cut, dev = choose_integer_cut(length, rem)
                        if cut is None:
                            continue
                        if drum_id_alt is None or (self.remaining[d_id] - cut) < (self.remaining[drum_id_alt] - choice[0]):
                            drum_id_alt = d_id
                            choice = (cut, dev)
                    drum_id = drum_id_alt
                    if drum_id is None:
                        raise RuntimeError("Insufficient drum capacity to place all runs with allowed deviation.")
                    rem = self.remaining[drum_id]
                    cut_length, deviation = choice
                else:
                    rem = self.remaining[drum_id]
                    cut_length, deviation = choose_integer_cut(length, rem)
                    if cut_length is None:
                        raise RuntimeError("Insufficient drum capacity to place all runs with allowed deviation.")

                new_remaining = rem - cut_length
                self.remaining[drum_id] = new_remaining
                assignment = CutAssignment(
                    drum_id=drum_id,
                    site_id=r.site_id,
                    site_name=r.site_name,
                    run_number=r.run_number,
                    cut_length_m=float(int(round(cut_length))),
                    deviation_m=round(deviation, 3),
                    remaining_after_m=float(int(round(new_remaining))),
                    method="Heuristic",
                    sbc=getattr(r, 'sbc', None),
                )
                self.cuts_by_drum[drum_id].append(assignment)
                assignments.append(assignment)

        return assignments, self.remaining


def read_input_excel(path: str, tolerance_per_run_m: float, sheet_name: Optional[str] = None) -> Tuple[pd.DataFrame, List[Site], List[RunItem]]:
    # Auto-detect sheet if not provided: prefer sheet containing SBC and required columns
    if sheet_name is None:
        try:
            xls = pd.ExcelFile(path, engine="openpyxl")
            chosen = None
            for sname in xls.sheet_names:
                try:
                    tmp = pd.read_excel(path, engine="openpyxl", sheet_name=sname, nrows=5)
                except Exception:
                    continue
                cols = [str(c).strip().lower() for c in tmp.columns]
                has_site = any("site" in c and ("id" in c or "name" in c) for c in cols)
                has_total = any("total" in c and "require" in c for c in cols)
                has_sbc = any(c == "sbc" or "sbc" in c for c in cols)
                if has_site and has_total and has_sbc:
                    chosen = sname
                    break
            sheet_name = chosen if chosen is not None else None
        except Exception:
            sheet_name = None
    df = pd.read_excel(path, engine="openpyxl", sheet_name=sheet_name)

    # Normalize column names
    norm_map = {c: c.strip().lower() for c in df.columns}
    df.columns = [norm_map[c] for c in df.columns]

    # Expected columns (case-insensitive): Site ID, Site Name, Total Requirement
    def find_col(name_like: List[str]) -> Optional[str]:
        for c in df.columns:
            for n in name_like:
                if n in c:
                    return c
        return None

    col_site_id = find_col(["site id", "site_id", "id"])
    col_site_name = find_col(["site name", "site_name", "name"])
    col_total_req = find_col(["total requirement", "total_requirement", "requirement"])
    col_sbc = find_col(["sbc"])

    if col_site_id is None or col_site_name is None or col_total_req is None:
        raise ValueError("Input Excel must contain columns for Site ID, Site Name, and Total Requirement.")

    # Helper to parse meters from possibly messy strings like "500m per drum" or "1,234.5"
    import re

    num_regex = re.compile(r"[-+]?\d*[\.,]?\d+")

    def parse_meters(value) -> Optional[float]:
        if pd.isna(value):
            return None
        if isinstance(value, (int, float)):
            try:
                v = float(value)
                return v if math.isfinite(v) else None
            except Exception:
                return None
        s = str(value).strip().lower()
        m = num_regex.search(s)
        if not m:
            return None
        token = m.group(0).replace(",", "")
        try:
            return float(token)
        except Exception:
            return None

    sites: List[Site] = []
    runs: List[RunItem] = []

    for idx, row in df.iterrows():
        try:
            site_id = str(row[col_site_id]).strip()
        except Exception:
            site_id = str(row.get(col_site_id, f"S{idx+1}"))
        site_name = str(row[col_site_name]).strip()
        # Skip rows without a valid site id or name (these are likely notes/totals)
        if site_id.lower() in ("", "nan", "none") or site_name.lower() in ("", "nan", "none"):
            continue
        sbc_val = None
        if col_sbc is not None:
            v = row.get(col_sbc)
            if pd.isna(v):
                sbc_val = None
            else:
                sbc_val = str(v).strip()
        total_req_val = parse_meters(row[col_total_req])
        if total_req_val is None or not math.isfinite(total_req_val) or total_req_val <= 0:
            continue
        total_req = float(total_req_val)

        per_run = math.ceil(total_req / 6.0)
        per_run_with_tol = min(per_run + tolerance_per_run_m, DRUM_CAPACITY_M)

        site = Site(
            site_id=site_id,
            site_name=site_name,
            total_requirement_m=total_req,
            per_run_m=per_run,
            per_run_with_tolerance_m=per_run_with_tol,
            sbc=sbc_val,
        )
        site_index = len(sites)
        sites.append(site)

        for run_num in range(1, 7):
            runs.append(
                RunItem(
                    site_index=site_index,
                    site_id=site_id,
                    site_name=site_name,
                    run_number=run_num,
                    required_length_m=per_run,
                    planned_length_m=per_run_with_tol,
                    sbc=sbc_val,
                )
            )

    return df, sites, runs


def write_outputs(
    input_path: str,
    original_df: pd.DataFrame,
    sites: List[Site],
    heuristic_assignments: List[CutAssignment],
    heuristic_remaining: Dict[str, float],
    milp_assignments: Optional[List[CutAssignment]] = None,
    milp_remaining: Optional[Dict[str, float]] = None,
    output_path_override: Optional[str] = None,
) -> str:
    # Create output workbook path
    base_dir = os.path.dirname(input_path)
    output_path = output_path_override or os.path.join(base_dir, "Cable_Cutting_Plan_Output.xlsx")

    # Build per-plan DataFrames
    def assignments_to_df(assignments: List[CutAssignment]) -> pd.DataFrame:
        return pd.DataFrame([
            {
                "DrumID": a.drum_id,
                "Site ID": a.site_id,
                "Site Name": a.site_name,
                "Run #": a.run_number,
                "Cut Length (m)": a.cut_length_m,
                "Deviation (m)": a.deviation_m,
                "Drum Remaining After (m)": a.remaining_after_m,
                "SBC": getattr(a, 'sbc', None),
            }
            for a in assignments
        ])

    # Partition heuristic drums across 3 cutters prioritizing full sites per cutter
    def partition_cutter(assignments: List[CutAssignment], cutters: int = 3) -> Tuple[Dict[str, int], pd.DataFrame, pd.DataFrame]:
        # Aggregates
        drum_total: Dict[str, float] = {}
        site_total: Dict[Tuple[str, str], float] = {}
        site_to_drums: Dict[Tuple[str, str], set] = {}
        for a in assignments:
            drum_total[a.drum_id] = drum_total.get(a.drum_id, 0.0) + a.cut_length_m
            key = (a.site_id, a.site_name)
            site_total[key] = site_total.get(key, 0.0) + a.cut_length_m
            site_to_drums.setdefault(key, set()).add(a.drum_id)

        # Order sites by decreasing total length
        sites_sorted = sorted(site_total.items(), key=lambda kv: -kv[1])

        drum_to_cutter: Dict[str, int] = {}
        site_to_cutter: Dict[Tuple[str, str], int] = {}
        cutter_loads: Dict[int, float] = {i + 1: 0.0 for i in range(cutters)}

        for (site_id, site_name), _ in sites_sorted:
            drums = site_to_drums[(site_id, site_name)]
            # Count existing cutter assignments among this site's drums
            cutter_counts: Dict[int, int] = {}
            for d in drums:
                if d in drum_to_cutter:
                    cutter_counts[drum_to_cutter[d]] = cutter_counts.get(drum_to_cutter[d], 0) + 1
            if cutter_counts:
                # Choose cutter that already owns most of this site's drums
                chosen = max(cutter_counts.items(), key=lambda kv: (kv[1], -cutter_loads[kv[0]]))[0]
            else:
                # Choose least-loaded cutter
                chosen = min(cutter_loads.items(), key=lambda kv: kv[1])[0]

            site_to_cutter[(site_id, site_name)] = chosen
            # Assign this site's drums to chosen where free
            for d in drums:
                if d not in drum_to_cutter:
                    drum_to_cutter[d] = chosen
                    cutter_loads[chosen] += drum_total.get(d, 0.0)
                # If already owned by another cutter, leave as is (site becomes split across cutters)

        # Build reports
        rows = []
        for (sid, sname), total in site_total.items():
            drums = sorted(site_to_drums[(sid, sname)])
            cutters_used = sorted({drum_to_cutter.get(d, -1) for d in drums})
            cutters_used = [c for c in cutters_used if c != -1]
            assigned = site_to_cutter.get((sid, sname), None)
            full = (len(set(cutters_used)) == 1) if cutters_used else True
            rows.append({
                "Site ID": sid,
                "Site Name": sname,
                "Cutter": assigned,
                "Full Site on One Cutter": full,
                "Drums": ", ".join(drums),
                "Total Length (m)": round(total, 3),
            })
        df_sites_cutters = pd.DataFrame(rows)

        df_cutter_loads = pd.DataFrame([
            {"Cutter": c, "Total Cut (m)": round(load, 3), "Drums": ", ".join(sorted([d for d, k in drum_to_cutter.items() if k == c]))}
            for c, load in sorted(cutter_loads.items())
        ])

        return drum_to_cutter, df_sites_cutters, df_cutter_loads

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        # Original data with computed columns
        df_sites = pd.DataFrame([
            {
                "Site ID": s.site_id,
                "Site Name": s.site_name,
                "Total Requirement (m)": s.total_requirement_m,
                "Per run (ceil) (m)": s.per_run_m,
                "Per run + tol (m)": s.per_run_with_tolerance_m,
            }
            for s in sites
        ])
        df_sites.to_excel(writer, index=False, sheet_name="Sites")

        # Heuristic plan (with Cutter assignment)
        cutter_map, sites_cutter_df, cutter_loads_df = partition_cutter(heuristic_assignments, cutters=3) if heuristic_assignments else ({}, pd.DataFrame(), pd.DataFrame())
        heur_df = assignments_to_df(heuristic_assignments)
        if not heur_df.empty:
            heur_df.insert(1, "Cutter", heur_df["DrumID"].map(cutter_map))
        heur_df.to_excel(writer, index=False, sheet_name="Heuristic_Plan")
        pd.DataFrame(
            [{"DrumID": d, "Remaining (m)": round(rem, 3)} for d, rem in sorted(heuristic_remaining.items())]
        ).to_excel(writer, index=False, sheet_name="Heuristic_Drums")

        # Per-cutter sheets
        if not heur_df.empty:
            for cutter_id in sorted(set(cutter_map.values())):
                sub = heur_df[heur_df["Cutter"] == cutter_id]
                sub.to_excel(writer, index=False, sheet_name=f"Heur_Cutter_{cutter_id}")
            # Summary sheets
            if not sites_cutter_df.empty:
                sites_cutter_df.to_excel(writer, index=False, sheet_name="Heur_Cutter_Sites")
            if not cutter_loads_df.empty:
                cutter_loads_df.to_excel(writer, index=False, sheet_name="Heur_Cutter_Loads")

        # MILP plan (if available)
        if milp_assignments is not None and milp_remaining is not None:
            milp_df = assignments_to_df(milp_assignments)
            milp_df.to_excel(writer, index=False, sheet_name="MILP_Plan")
            pd.DataFrame(
                [{"DrumID": d, "Remaining (m)": round(rem, 3)} for d, rem in sorted(milp_remaining.items())]
            ).to_excel(writer, index=False, sheet_name="MILP_Drums")

        # Summary
        def plan_summary(assignments: List[CutAssignment], remaining: Dict[str, float]) -> Dict[str, float]:
            used_drums = [d for d, rem in remaining.items() if rem < DRUM_CAPACITY_M - 1e-9]
            total_cut = sum(a.cut_length_m for a in assignments)
            total_waste = sum(remaining[d] for d in used_drums)
            return {
                "Drums Used": len(used_drums),
                "Total Cut (m)": round(total_cut, 3),
                "Total Waste (m)": round(total_waste, 3),
                "Utilization (%)": round(100.0 * (len(used_drums) * DRUM_CAPACITY_M - total_waste) / (len(used_drums) * DRUM_CAPACITY_M) if used_drums else 0.0, 2),
            }

        summary_rows = []
        summary_rows.append({"Method": "Heuristic", **plan_summary(heuristic_assignments, heuristic_remaining)})
        if milp_assignments is not None and milp_remaining is not None:
            summary_rows.append({"Method": "MILP", **plan_summary(milp_assignments, milp_remaining)})
        pd.DataFrame(summary_rows).to_excel(writer, index=False, sheet_name="Summary")

    return output_path


def run_heuristic(runs: List[RunItem], drum_count: int, allowed_deviation_m: float) -> Tuple[List[CutAssignment], Dict[str, float]]:
    # Disable grouping when no deviation to improve packability
    group_by_site = not (allowed_deviation_m == 0.0)
    packer = HeuristicPacker(drum_count=drum_count, capacity=DRUM_CAPACITY_M, allowed_deviation_m=allowed_deviation_m, group_by_site=group_by_site)
    return packer.assign(runs)


class DynamicHeuristicPacker:
    """Heuristic that opens new drums as needed (no cap). Can prefer grouping by SBC."""
    def __init__(self, capacity: float, allowed_deviation_m: float = 0.0, group_key: Optional[str] = None):
        self.capacity = capacity
        self.allowed_deviation_m = max(0.0, allowed_deviation_m)
        self.group_key = group_key  # 'sbc' or None
        self.drum_ids: List[str] = []
        self.remaining: Dict[str, float] = {}
        self.cuts_by_drum: Dict[str, List[CutAssignment]] = {}

    def _new_drum(self) -> str:
        drum_id = f"D{str(len(self.drum_ids) + 1).zfill(3)}"
        self.drum_ids.append(drum_id)
        self.remaining[drum_id] = DRUM_CAPACITY_M
        self.cuts_by_drum[drum_id] = []
        return drum_id

    def _best_fit_any(self, length: float, preferred: Optional[List[str]] = None) -> Optional[str]:
        candidates: List[Tuple[float, str]] = []
        order = []
        if preferred:
            order.extend([d for d in preferred if d in self.remaining])
            order.extend([d for d in self.drum_ids if d not in order])
        else:
            order = list(self.drum_ids)
        for d in order:
            rem = self.remaining[d]
            if rem >= length:
                candidates.append((rem - length, d))
        if candidates:
            candidates.sort()
            return candidates[0][1]
        return None

    def _choose_integer_cut(self, target: float, rem: float) -> Tuple[Optional[float], Optional[float]]:
        if self.allowed_deviation_m <= 1e-12:
            if abs(target - round(target)) <= 1e-9 and rem >= round(target):
                cut = float(int(round(target)))
                return cut, cut - target
            return None, None
        lower = math.ceil(target - self.allowed_deviation_m)
        upper = math.floor(min(target + self.allowed_deviation_m, rem))
        if upper < lower or upper < 0:
            return None, None
        candidates = list(range(lower, upper + 1))
        best = min(candidates, key=lambda v: (abs(v - target), -v))
        return float(best), float(best - target)

    def assign(self, runs: List[RunItem]) -> Tuple[List[CutAssignment], Dict[str, float]]:
        assignments: List[CutAssignment] = []
        # Order by group size if grouping by SBC
        if self.group_key == 'sbc':
            groups: Dict[str, List[RunItem]] = {}
            for r in runs:
                key = getattr(r, 'sbc', None) or '_NONE_'
                groups.setdefault(key, []).append(r)
            group_keys = sorted(groups.keys(), key=lambda k: -sum(x.planned_length_m for x in groups[k]))
            ordered_runs: List[RunItem] = []
            for g in group_keys:
                ordered_runs.extend(sorted(groups[g], key=lambda r: -r.planned_length_m))
        else:
            ordered_runs = sorted(runs, key=lambda r: -r.planned_length_m)

        # Track drums used per group to keep groups together where possible
        group_to_drums: Dict[str, List[str]] = {}

        for r in ordered_runs:
            target = r.planned_length_m
            group = getattr(r, 'sbc', None) if self.group_key == 'sbc' else None
            preferred = group_to_drums.get(group, []) if group else None

            drum_id = self._best_fit_any(target, preferred)
            cut_length: Optional[float] = None
            deviation: Optional[float] = None
            if drum_id is not None:
                cut_length, deviation = self._choose_integer_cut(target, self.remaining[drum_id])
                if cut_length is None:
                    drum_id = None

            if drum_id is None:
                drum_id = self._new_drum()
                cut_length, deviation = self._choose_integer_cut(target, self.remaining[drum_id])
                if cut_length is None:
                    raise RuntimeError("Unable to cut within allowed deviation even on new drum.")

            rem_before = self.remaining[drum_id]
            self.remaining[drum_id] = rem_before - cut_length
            assignment = CutAssignment(
                drum_id=drum_id,
                site_id=r.site_id,
                site_name=r.site_name,
                run_number=r.run_number,
                cut_length_m=float(int(round(cut_length))),
                deviation_m=round(deviation or 0.0, 3),
                remaining_after_m=round(self.remaining[drum_id], 3),
                method="Heuristic",
                sbc=getattr(r, 'sbc', None),
            )
            self.cuts_by_drum[drum_id].append(assignment)
            assignments.append(assignment)

            if group:
                lst = group_to_drums.setdefault(group, [])
                if drum_id not in lst:
                    lst.append(drum_id)

        return assignments, self.remaining


def run_heuristic_dynamic(runs: List[RunItem], allowed_deviation_m: float, group_by_sbc: bool) -> Tuple[List[CutAssignment], Dict[str, float]]:
    packer = DynamicHeuristicPacker(capacity=DRUM_CAPACITY_M, allowed_deviation_m=allowed_deviation_m, group_key=('sbc' if group_by_sbc else None))
    return packer.assign(runs)

def run_milp_fixed_lengths(
    runs: List[RunItem],
    drum_count: int,
    *,
    no_grouping: bool = False,
    time_limit: Optional[int] = None,
    gap: Optional[float] = None,
    threads: Optional[int] = None,
    allowed_deviation_m: float = 0.0,
    enforce_integer_cuts: bool = False,
    warm_start: Optional[Dict[int, int]] = None,
) -> Tuple[List[CutAssignment], Dict[str, float]]:
    if pulp is None:
        raise RuntimeError("PuLP is not installed. Install requirements and try again.")

    # Indices
    I = list(range(len(runs)))
    K = list(range(drum_count))

    # Data
    lengths = {i: runs[i].planned_length_m for i in I}

    # Model
    m = pulp.LpProblem("CableCutting", pulp.LpMinimize)

    # Variables
    X = pulp.LpVariable.dicts("x", (I, K), lowBound=0, upBound=1, cat=pulp.LpBinary)
    Y = pulp.LpVariable.dicts("y", K, lowBound=0, upBound=1, cat=pulp.LpBinary)
    S = pulp.LpVariable.dicts("slack", K, lowBound=0, cat=pulp.LpContinuous)  # waste per drum

    if no_grouping:
        m += (
            1.0 * pulp.lpSum(S[k] for k in K)
            + 0.01 * pulp.lpSum(Y[k] for k in K)
        )
    else:
        # For site grouping: z_{s,k}
        site_indices = sorted(set(r.site_index for r in runs))
        site_to_items: Dict[int, List[int]] = {s: [] for s in site_indices}
        for i, r in enumerate(runs):
            site_to_items[r.site_index].append(i)
        Z = pulp.LpVariable.dicts("z", (site_indices, K), lowBound=0, upBound=1, cat=pulp.LpBinary)

        # Objective: minimize total waste first, then drums used, then dispersion
        m += (
            1.0 * pulp.lpSum(S[k] for k in K)
            + 0.01 * pulp.lpSum(Y[k] for k in K)
            + 0.001 * pulp.lpSum(Z[s][k] for s in site_indices for k in K)
        )

    # Constraints
    # Each item assigned to exactly one drum
    for i in I:
        m += pulp.lpSum(X[i][k] for k in K) == 1, f"assign_once_{i}"

    # Capacity and slack per drum: sum(lengths) + slack = capacity * Y
    for k in K:
        m += pulp.lpSum(lengths[i] * X[i][k] for i in I) + S[k] == DRUM_CAPACITY_M * Y[k], f"capacity_slack_{k}"

    # Drums limit
    m += pulp.lpSum(Y[k] for k in K) <= drum_count

    # Symmetry breaking: enforce non-increasing activation Y[0] >= Y[1] >= ...
    for k in range(drum_count - 1):
        m += Y[k] >= Y[k + 1], f"symmetry_Y_{k}"

    # Link z to x to count dispersion per site per drum
    if not no_grouping:
        for s in site_indices:
            for k in K:
                for i in site_to_items[s]:
                    m += Z[s][k] >= X[i][k]

    # Solve
    # Some PuLP versions do not support fracGap/threads; apply only time limit
    # Warm start from heuristic assignment if provided
    if warm_start:
        # Set initial values on X and Y
        used_drums_ws = set()
        for i, ksel in warm_start.items():
            if 0 <= i < len(runs) and 0 <= ksel < drum_count:
                X[i][ksel].setInitialValue(1)
                used_drums_ws.add(ksel)
        for k in used_drums_ws:
            Y[k].setInitialValue(1)

    # Configure CBC solver
    if time_limit is not None and time_limit > 0:
        solver = pulp.PULP_CBC_CMD(msg=False, timeLimit=time_limit)
    else:
        solver = pulp.PULP_CBC_CMD(msg=False)
    m.solve(solver)

    status = pulp.LpStatus[m.status]
    if status not in ("Optimal", "Not Solved"):
        has_any = any(pulp.value(X[i][k]) and pulp.value(X[i][k]) > 0.5 for i in I for k in K)
        if not has_any:
            raise RuntimeError(f"MILP failed: {status}")

    # Build assignments
    drum_ids = [f"D{str(k+1).zfill(3)}" for k in K]
    remaining = {d: DRUM_CAPACITY_M for d in drum_ids}
    assignments: List[CutAssignment] = []

    def choose_integer_cut(length: float, rem: float) -> Tuple[Optional[float], Optional[float]]:
        if allowed_deviation_m <= 1e-12:
            if abs(length - round(length)) <= 1e-9 and rem >= round(length):
                cut = float(int(round(length)))
                return cut, cut - length
            return None, None
        lower = math.ceil(length - allowed_deviation_m)
        upper = math.floor(min(length + allowed_deviation_m, rem))
        if upper < lower or upper < 0:
            return None, None
        candidates = list(range(lower, upper + 1))
        best = min(candidates, key=lambda v: (abs(v - length), -v))
        return float(best), float(best - length)

    for i in I:
        assigned_k = None
        for k in K:
            if pulp.value(X[i][k]) > 0.5:
                assigned_k = k
                break
        if assigned_k is None:
            raise RuntimeError("Item not assigned in MILP result.")
        drum_id = drum_ids[assigned_k]
        cut_length = lengths[i]
        rem_before = remaining[drum_id]
        if enforce_integer_cuts:
            cut_int, dev = choose_integer_cut(cut_length, rem_before)
            if cut_int is not None:
                cut_length = cut_int
                deviation_val = dev if dev is not None else 0.0
            else:
                deviation_val = 0.0
        else:
            deviation_val = 0.0
        remaining[drum_id] = rem_before - cut_length
        assignments.append(
            CutAssignment(
                drum_id=drum_id,
                site_id=runs[i].site_id,
                site_name=runs[i].site_name,
                run_number=runs[i].run_number,
                cut_length_m=round(cut_length, 3),
                deviation_m=round(deviation_val, 3),
                remaining_after_m=round(remaining[drum_id], 3),
                method="MILP",
            )
        )

    return assignments, remaining


def update_original_workbook(input_path: str, sites: List[Site], heur_assignments: List[CutAssignment], milp_assignments: Optional[List[CutAssignment]]) -> None:
    # Load the original workbook and update/add sheets
    try:
        with pd.ExcelWriter(input_path, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
            df_sites = pd.DataFrame([
                {
                    "Site ID": s.site_id,
                    "Site Name": s.site_name,
                    "Total Requirement (m)": s.total_requirement_m,
                    "Per run (ceil) (m)": s.per_run_m,
                    "Per run + tol 0.3 (m)": s.per_run_with_tolerance_m,
                    "Heuristic Drums Used": ", ".join(sorted({a.drum_id for a in heur_assignments if a.site_id == s.site_id})),
                    "Heuristic Runs per Drum": ", ".join(
                        f"{d}:{sum(1 for a in heur_assignments if a.site_id == s.site_id and a.drum_id == d)}" for d in sorted({a.drum_id for a in heur_assignments if a.site_id == s.site_id})
                    ),
                    "MILP Drums Used": ", ".join(sorted({a.drum_id for a in milp_assignments if milp_assignments and a.site_id == s.site_id})) if milp_assignments else "",
                    "MILP Runs per Drum": ", ".join(
                        f"{d}:{sum(1 for a in milp_assignments if a.site_id == s.site_id and a.drum_id == d)}" for d in sorted({a.drum_id for a in milp_assignments if milp_assignments and a.site_id == s.site_id})
                    ) if milp_assignments else "",
                }
                for s in sites
            ])
            df_sites.to_excel(writer, index=False, sheet_name="Plan_Overview")

            # Per-run detailed tabs
            heur_df = pd.DataFrame([
                {
                    "Method": "Heuristic",
                    "DrumID": a.drum_id,
                    "Site ID": a.site_id,
                    "Site Name": a.site_name,
                    "Run #": a.run_number,
                    "Cut Length (m)": a.cut_length_m,
                    "Deviation (m)": a.deviation_m,
                }
                for a in heur_assignments
            ])
            heur_df.to_excel(writer, index=False, sheet_name="Heuristic_Detail")

            if milp_assignments:
                milp_df = pd.DataFrame([
                    {
                        "Method": "MILP",
                        "DrumID": a.drum_id,
                        "Site ID": a.site_id,
                        "Site Name": a.site_name,
                        "Run #": a.run_number,
                        "Cut Length (m)": a.cut_length_m,
                        "Deviation (m)": a.deviation_m,
                    }
                    for a in milp_assignments
                ])
                milp_df.to_excel(writer, index=False, sheet_name="MILP_Detail")
    except Exception:
        # If appending fails (file open/locked), skip updating original to avoid crashing
        pass


def main():
    parser = argparse.ArgumentParser(description="Optimize cable cutting plan for 500m drums.")
    parser.add_argument("--input", required=False, default="Cable Cutting plan for 100 sites Batch2.xlsx", help="Path to input Excel file")
    parser.add_argument("--drums", type=int, default=67, help="Number of available 500m drums")
    parser.add_argument("--tolerance", type=float, default=DEFAULT_TOLERANCE_PER_RUN_M, help="Added tolerance per run (m)")
    parser.add_argument("--allowed-deviation", type=float, default=DEFAULT_ALLOWED_DEVIATION_M, help="Allowed undercut/overcut per run (m). Use 0 for none.")
    parser.add_argument("--no-milp", action="store_true", help="Skip MILP optimization and run only heuristic")
    parser.add_argument("--milp-no-grouping", action="store_true", help="Speed up MILP by disabling site grouping term")
    parser.add_argument("--milp-time-limit", type=int, default=120, help="MILP solver time limit in seconds")
    parser.add_argument("--milp-gap", type=float, default=0.005, help="MILP relative optimality gap (e.g., 0.01 = 1%)")
    parser.add_argument("--milp-threads", type=int, default=0, help="MILP solver threads (0 = auto)")
    args = parser.parse_args()

    input_path = args.input
    if not os.path.isabs(input_path):
        input_path = os.path.join(os.getcwd(), input_path)

    original_df, sites, runs = read_input_excel(input_path, args.tolerance)

    # Check feasibility vs drums and shrink planned lengths only if deviation allowed
    total_planned = sum(r.planned_length_m for r in runs)
    capacity_total = args.drums * DRUM_CAPACITY_M
    if args.allowed_deviation > 0 and total_planned > capacity_total:
        excess = total_planned - capacity_total
        max_total_reduction = DEFAULT_ALLOWED_DEVIATION_M * len(runs)
        if excess > max_total_reduction + 1e-9:
            # Not feasible even with full 1 m undercut per run
            report_path = os.path.join(os.path.dirname(input_path), "Feasibility_Report.xlsx")
            pd.DataFrame([
                {
                    "Drums": args.drums,
                    "Capacity (m)": capacity_total,
                    "Planned Sum (m)": round(total_planned, 3),
                    "Max Reduction Allowed (m)": round(max_total_reduction, 3),
                    "Shortfall (m)": round(excess - max_total_reduction, 3),
                }
            ]).to_excel(report_path, index=False)
            raise RuntimeError("Infeasible: capacity too low even with 1 m undercut per run. Feasibility_Report.xlsx generated.")

        # Distribute reduction evenly, each run up to 1 m
        base = excess / len(runs)
        reductions = [min(DEFAULT_ALLOWED_DEVIATION_M, base) for _ in runs]
        reduced_total = sum(reductions)
        remainder = excess - reduced_total
        if remainder > 1e-9:
            for i in range(len(runs)):
                if remainder <= 1e-9:
                    break
                can_add = DEFAULT_ALLOWED_DEVIATION_M - reductions[i]
                if can_add <= 1e-12:
                    continue
                add = min(can_add, remainder)
                reductions[i] += add
                remainder -= add

        new_runs: List[RunItem] = []
        for i, r in enumerate(runs):
            reduce_i = reductions[i]
            new_len = r.required_length_m + args.tolerance - reduce_i
            # Keep within allowed bounds
            new_len = max(new_len, r.required_length_m - DEFAULT_ALLOWED_DEVIATION_M)
            new_len = min(new_len, DRUM_CAPACITY_M)
            new_runs.append(RunItem(
                site_index=r.site_index,
                site_id=r.site_id,
                site_name=r.site_name,
                run_number=r.run_number,
                required_length_m=r.required_length_m,
                planned_length_m=new_len,
            ))
        runs = new_runs

    # Optional pre-shrink: when deviation allowed, reduce each run slightly to introduce slack
    if args.allowed_deviation > 0:
        shrink_each = min(args.allowed_deviation, 0.2)
        if shrink_each > 1e-9:
            new_runs: List[RunItem] = []
            for r in runs:
                new_len = max(r.required_length_m - shrink_each, r.required_length_m - args.allowed_deviation)
                new_runs.append(RunItem(
                    site_index=r.site_index,
                    site_id=r.site_id,
                    site_name=r.site_name,
                    run_number=r.run_number,
                    required_length_m=r.required_length_m,
                    planned_length_m=new_len,
                ))
            runs = new_runs

    # Heuristic solution (optional; continue if it fails under tight packing)
    heur_assignments: List[CutAssignment] = []
    heur_remaining: Dict[str, float] = {f"D{str(i+1).zfill(3)}": DRUM_CAPACITY_M for i in range(args.drums)}
    try:
        heur_assignments, heur_remaining = run_heuristic(runs, args.drums, allowed_deviation_m=args.allowed_deviation)
    except Exception as e:
        print(f"Heuristic failed: {e}")

    # MILP solution (fixed lengths)
    milp_assignments = None
    milp_remaining = None
    if not args.no_milp:
        try:
            # Build warm-start from heuristic if available
            warm: Optional[Dict[int, int]] = None
            if heur_assignments:
                # Map each run item index to drum index by matching site/run pairs
                index_by_key: Dict[Tuple[str, int], int] = {}
                for i, r in enumerate(runs):
                    index_by_key[(f"{r.site_id}|{r.site_name}", r.run_number)] = i
                warm = {}
                for a in heur_assignments:
                    key = (f"{a.site_id}|{a.site_name}", a.run_number)
                    if key in index_by_key:
                        i = index_by_key[key]
                        try:
                            k = int(a.drum_id.replace('D','')) - 1
                            warm[i] = k
                        except Exception:
                            pass
            milp_assignments, milp_remaining = run_milp_fixed_lengths(
                runs,
                args.drums,
                no_grouping=args.milp_no_grouping,
                time_limit=args.milp_time_limit,
                gap=args.milp_gap,
                threads=args.milp_threads if args.milp_threads > 0 else None,
                allowed_deviation_m=args.allowed_deviation,
                enforce_integer_cuts=True,
                warm_start=warm,
            )
        except Exception as e:
            # If MILP fails, proceed with heuristic-only output
            print(f"MILP failed: {e}")

    # Write outputs
    # If file is locked, write to a timestamped fallback
    try:
        output_path = write_outputs(
        input_path=input_path,
        original_df=original_df,
        sites=sites,
        heuristic_assignments=heur_assignments,
        heuristic_remaining=heur_remaining,
        milp_assignments=milp_assignments,
        milp_remaining=milp_remaining,
    )
    except PermissionError:
        import datetime
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        alt = os.path.join(os.path.dirname(input_path), f"Cable_Cutting_Plan_Output_{ts}.xlsx")
        output_path = write_outputs(
            input_path=input_path,
            original_df=original_df,
            sites=sites,
            heuristic_assignments=heur_assignments,
            heuristic_remaining=heur_remaining,
            milp_assignments=milp_assignments,
            milp_remaining=milp_remaining,
            output_path_override=alt,
        )

    # Update original workbook with overview and details
    update_original_workbook(input_path, sites, heur_assignments, milp_assignments)

    print(f"Output written to: {output_path}")


if __name__ == "__main__":
    main()
