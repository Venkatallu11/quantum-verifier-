"""Offline audit of the H4 hardware benchmark and paired H8 spin panels."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

SOURCE = "7c5ec0c9b9962427ca406f90ba0cd5cbc2d54b5b"
DATA = Path(__file__).resolve().parents[1] / "data" / "vqe"
SPACINGS = ("1.92", "1.98", "2.01", "2.025", "2.04", "2.08")
# Candidate, equal-shot population control, sign control, classical control.
PANELS = {
    "fresh": ("panel.csv", 5000, 98, ("avg_bounded", "avg_allpop", "avg_bounded_random", "full05")),
    "stress": ("stress.csv", 9000, 99, ("bounded", "pop1", "random", "full075")),
}
FIELDS = ("angstrom", "seed", "candidate", "population", "random_sign", "classical")


def extract(root, panel):
    """Read regenerated upstream work files without importing or executing them."""
    filename, _, _, methods = PANELS[panel]
    for d in SPACINGS:
        folder = root / "research" / "forging" / "work" / ("spin-" + d)
        if panel == "fresh":
            controls = (folder / "controls.txt").read_text().split()
            if float(controls[0]) != float(d):
                raise ValueError("Mismatched classical control")
        with (folder / filename).open() as f:
            for row in csv.DictReader(f):
                if panel == "fresh":
                    row["full05"] = controls[4]
                yield [d, row["seed"], *(row[key] for key in methods)]


def paired(rows, panel):
    _, start, _, _ = PANELS[panel]
    values = np.full((len(SPACINGS), 100, 4), np.nan)
    for d, seed, *errors in rows:
        i, j = SPACINGS.index(d), int(seed) - start
        if len(errors) != 4 or not 0 <= j < 100 or np.isfinite(values[i, j, 0]):
            raise ValueError("Invalid or duplicate paired observation")
        x = np.array(errors, dtype=float)
        if not np.isfinite(x).all() or (x < 0).any():
            raise ValueError("Expected finite nonnegative errors")
        values[i, j] = x
    if np.isnan(values).any():
        raise ValueError("Incomplete spacing/seed grid")
    if np.ptp(values[:, :, 3], axis=1).any():
        raise ValueError("Classical reference must be deterministic within spacing")
    return values


def interval(delta, indices):
    lo, hi = np.quantile(delta[indices].mean(axis=1), [.025, .975])
    return {"gain": float(delta.mean()), "ci95": [float(lo), float(hi)],
            "wins": int((delta > 0).sum())}


def analyze(values, panel):
    # Resample seeds, keeping all six spacings and all methods together.
    idx = np.random.default_rng(PANELS[panel][2]).integers(100, size=(10000, 100))
    means = values.mean(axis=0)
    comparisons = {name: interval(means[:, j] - means[:, 0], idx)
                   for j, name in enumerate(FIELDS[3:], 1)}
    gains = (values[:, :, 1] - values[:, :, 0]).mean(axis=1)
    by_spacing = {}
    for d, samples, gain in zip(SPACINGS, values, gains):
        passed = (samples[:, :2] < .25).astype(int)
        by_spacing[d] = {
            "gain": float(gain),
            "candidate_passes": int(passed[:, 0].sum()),
            "population_passes": int(passed[:, 1].sum()),
            "pass_rate_difference": interval(passed[:, 0] - passed[:, 1], idx),
        }
    return {
        "methods": dict(zip(FIELDS[2:], PANELS[panel][3])),
        "mean_errors": dict(zip(FIELDS[2:], means.mean(axis=0).tolist())),
        "paired_vs": comparisons,
        "by_angstrom": by_spacing,
        "worst_leave_one_spacing_out_gain": float((gains.sum() - gains.max()) / 5),
        "supported_mean_gain_vs_population_and_random": all(
            comparisons[k]["ci95"][0] > 0 for k in ("population", "random_sign")),
        "beats_classical_on_mean_ci": comparisons["classical"]["ci95"][0] > 0,
        "wins_every_spacing_vs_population": bool((gains > 0).all()),
    }


def hardware(record):
    quality = record["data_quality"]
    reused = record["reused_task49"]
    if (record["mode"] != "hardware" or record["meta"]["backend"] != "qpu.forte-enterprise-1"
            or quality["missing"] or quality["n_required"] != 84
            or quality["n_present"] != 84 or record["n_circuits"] != 84
            or sorted(reused) != ["u_0|g3", "u_1|g3", "u_2|g3"]):
        raise ValueError("Unexpected Task 73 provenance or coverage")
    point = record["point_estimate"]
    errors = [float(point[key]["err_kcal"]) for key in ("raw", "no_frame", "shared_frame")]
    if not all(np.isfinite(e) and e >= 0 for e in errors):
        raise ValueError("Invalid hardware error")
    raw, locked, assisted = errors
    return {"backend": record["meta"]["backend"], "fresh": 84 - len(reused),
            "reused": len(reused), "raw": raw, "frame_free": locked,
            "exact_state_assisted_only": assisted, "frame_free_below_1": locked < 1}


def audit(checkout=None):
    root = Path(checkout) if checkout else None
    path = (root / "vqe" / "task73_hw_analysis_results.json" if root
            else DATA / "task73_hw_analysis_results.json")
    result = {"source": "local checkout (unverified revision)" if root else SOURCE,
              "units": "kcal/mol", "h4_archived_hardware": hardware(json.loads(path.read_text())),
              "h8_simulation": {}, "hardware_advantage_established": False}
    for panel in PANELS:
        if root:
            values = paired(extract(root, panel), panel)
        else:
            with (DATA / (panel + ".csv")).open() as f:
                rows = csv.reader(f)
                if next(rows) != list(FIELDS):
                    raise ValueError("Unexpected panel columns")
                values = paired(rows, panel)
        result["h8_simulation"][panel] = analyze(values, panel)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="VQE root with regenerated H8 panels")
    print(json.dumps(audit(parser.parse_args().checkout), indent=2, allow_nan=False))
