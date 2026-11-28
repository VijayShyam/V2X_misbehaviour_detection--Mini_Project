"""End-to-end reproducible VeReMi NextGen experiment, evaluation, and reporting pipeline."""

from __future__ import annotations

import argparse
import csv
import json
import time
import tracemalloc
from collections import defaultdict
from pathlib import Path
from typing import Any

from v2x.contextual_detector import ContextualConfig
from v2x.dataset_loader import IngestionReport, iter_veremi_archive, load_ground_truth_keys
from v2x.detectors import BaselineConfig, validate_baseline_record
from v2x.evaluate import evaluate_predictions
from v2x.preprocess import PreprocessingReport, enrich_trajectory, iter_sorted_for_trajectory, write_processed_jsonl
from v2x.reporting import write_grouped_bar_svg, write_histogram_svg, write_line_svg
from v2x.semantic_gateway import SemanticSecurityGateway
from v2x.multi_receiver_detector import MultiReceiverConfig, evaluate_grouped_records

SCENARIOS = [
    "InTAS_highway_2",
    "InTAS_highway_2_constantSpeedOffset",
    "InTAS_highway_2_constantPositionOffset",
    "InTAS_highway_2_feignedBraking",
    "InTAS_highway_2_randomPositionOffset",
    "InTAS_highway_2_reversedHeading",
]

GT_FILES = {
    "Train": "InTAS_highway_2_Train_groundTruth.json",
    "Validation": "InTAS_highway_2_Validation_groundTruth.json",
    "Test": "InTAS_highway_2_Test_ground_truth.json",
}


def _load_thresholds(path: Path) -> tuple[BaselineConfig, ContextualConfig, dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    b = raw["baseline"]
    c = raw["contextual"]
    bcfg = BaselineConfig(**b)
    ccfg = ContextualConfig(
        max_implied_speed=c["max_implied_speed"],
        max_speed_error=c["max_speed_error"],
        max_acceleration_error=c["max_acceleration_error"],
        max_heading_error=c["max_heading_error"],
        max_displacement_error=c.get("max_displacement_error"),
        max_window_speed_error=c.get("max_window_speed_error"),
        max_comm_range_m=c.get("max_comm_range_m"),
        flag_ratio=c.get("flag_ratio", 1.0),
        reject_non_increasing_dt=c.get("reject_non_increasing_dt", True),
        config_version=raw.get("config_version", "veremi_contextual_v2"),
        selection_method=raw.get("selection_method", "validation_grid_search"),
    )
    return bcfg, ccfg, raw


def _load_multi_receiver_config(path: Path) -> MultiReceiverConfig:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return MultiReceiverConfig(
        max_comm_range_m=raw["max_comm_range_m"],
        uncertainty_multiplier=raw["uncertainty_multiplier"],
        default_uncertainty_m=raw.get("default_uncertainty_m", 0.0),
        min_receivers=raw["min_receivers"],
        min_violation_count=raw["min_violation_count"],
        min_violation_ratio=raw["min_violation_ratio"],
        coordinate_uncertainty_assumption=raw["coordinate_uncertainty_assumption"],
    )


def _run_detectors_on_records(
    records: list[dict[str, Any]],
    *,
    bcfg: BaselineConfig,
    ccfg: ContextualConfig,
    ground_truth: dict[tuple[str, str, str, str, str, str, int], str],
    mrcfg: MultiReceiverConfig | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Run detectors on label-free records and attach labels post-decision."""
    gw_only = SemanticSecurityGateway(ccfg)
    gw_comb = SemanticSecurityGateway(ccfg)

    multi_cfg = mrcfg or MultiReceiverConfig()
    multi_start = time.perf_counter_ns()
    multi_decisions = evaluate_grouped_records(records, multi_cfg)
    multi_elapsed_ms = (time.perf_counter_ns() - multi_start) / 1_000_000.0
    multi_per_record_ms = multi_elapsed_ms / len(records) if records else 0.0
    preds: dict[str, list[dict[str, Any]]] = {
        "A_baseline": [],
        "B_contextual": [],
        "C_combined": [],
        "D_multi_receiver": [],
    }

    for rec in records:
        det_input = rec
        features = det_input["features"]
        scenario = rec["scenario"]
        tx_key = (scenario, rec["sender_id"], rec["message_id"])
        provenance = rec["provenance"]
        gt = ground_truth[
            (
                rec["split"],
                scenario,
                rec["receiver_id"],
                rec["sender_id"],
                rec["message_id"],
                str(provenance["archive_member"]),
                int(provenance["record_index"]),
            )
        ]

        t0 = time.perf_counter_ns()
        b_ok, b_reason = validate_baseline_record(det_input, bcfg)
        lat_a = (time.perf_counter_ns() - t0) / 1_000_000.0

        t1 = time.perf_counter_ns()
        dec_b = gw_only.evaluate(features)
        lat_b = (time.perf_counter_ns() - t1) / 1_000_000.0

        t2 = time.perf_counter_ns()
        b_ok_c, b_reason_c = validate_baseline_record(det_input, bcfg)
        dec_c = gw_comb.evaluate_combined(b_ok_c, b_reason_c, features)
        lat_c = (time.perf_counter_ns() - t2) / 1_000_000.0

        base_det = not b_ok
        common = {
            "scenario": scenario,
            "tx_key": tx_key,
            "ground_truth": gt,
            "baseline_detected": base_det,
            "baseline_reason": b_reason,
        }

        preds["A_baseline"].append({
            **common,
            "detected": base_det,
            "decision": "REJECT" if base_det else "ACCEPT",
            "reason": b_reason,
            "latency_ms": lat_a,
        })
        preds["B_contextual"].append({
            **common,
            "detected": dec_b.detected,
            "decision": dec_b.decision,
            "reason": dec_b.reason,
            "latency_ms": lat_b,
        })
        preds["C_combined"].append({
            **common,
            "detected": dec_c.detected,
            "decision": dec_c.decision,
            "reason": dec_c.reason,
            "latency_ms": lat_c,
        })
        multi_decision = multi_decisions[(scenario, rec["sender_id"], rec["message_id"])]
        preds["D_multi_receiver"].append({
            "scenario": scenario,
            "tx_key": tx_key,
            "ground_truth": gt,
            "baseline_detected": base_det,
            "detected": multi_decision.detected,
            "decision": "REJECT" if multi_decision.detected else "ACCEPT",
            "reason": multi_decision.reason,
            "latency_ms": multi_per_record_ms,
        })
    return preds


def _deduplicate_by_transmission(preds: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate receiver-log observations to unique (scenario, sender_id, message_id).

    A transmitted message is marked detected if any receiving vehicle flagged/rejected it.
    """
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for p in preds:
        grouped[p["tx_key"]].append(p)
    dedup: list[dict[str, Any]] = []
    for _, items in grouped.items():
        first = items[0]
        any_det = any(it["detected"] for it in items)
        any_base = any(it["baseline_detected"] for it in items)
        chosen = next((it for it in items if it["detected"]), first)
        dedup.append({
            **first,
            "detected": any_det,
            "baseline_detected": any_base,
            "decision": chosen["decision"],
            "reason": chosen["reason"],
            "latency_ms": sum(it["latency_ms"] for it in items) / len(items),
            "receiver_count": len(items),
        })
    return dedup


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    keys = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def _run_performance_scaling(
    test_records: list[dict[str, Any]],
    *,
    bcfg: BaselineConfig,
    ccfg: ContextualConfig,
    ground_truth: dict[tuple[str, str, str, str, str, str, int], str],
) -> list[dict[str, Any]]:
    sizes = [1000, 5000, 10000, 25000, 50000, 100000, len(test_records)]
    results = []
    for n in sizes:
        if n > len(test_records):
            continue
        subset = test_records[:n]
        # Strip features to measure preprocessing + detection + eval.
        raw_like = [{k: v for k, v in r.items() if k != "features"} for r in subset]
        tracemalloc.start()
        t0 = time.perf_counter()
        enriched = list(enrich_trajectory(raw_like, coordinate_system="cartesian_utm_meters", identity_fields=("split", "scenario", "receiver_id", "sender_id", "pseudonym")))
        t1 = time.perf_counter()
        preds = _run_detectors_on_records(
            enriched, bcfg=bcfg, ccfg=ccfg, ground_truth=ground_truth
        )
        t2 = time.perf_counter()
        _ = evaluate_predictions(preds["C_combined"])
        t3 = time.perf_counter()
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        total_s = t3 - t0
        lats = sorted(p["latency_ms"] for p in preds["C_combined"])
        results.append({
            "dataset_size": n,
            "preprocess_s": round(t1 - t0, 4),
            "detector_s": round(t2 - t1, 4),
            "evaluate_s": round(t3 - t2, 4),
            "total_s": round(total_s, 4),
            "throughput_msg_per_s": round(n / total_s, 1) if total_s > 0 else 0.0,
            "peak_memory_mb": round(peak_bytes / (1024 * 1024), 2),
            "mean_latency_ms": round(sum(lats) / len(lats), 5),
            "p95_latency_ms": round(lats[int(0.95 * (len(lats) - 1))], 5),
            "p99_latency_ms": round(lats[int(0.99 * (len(lats) - 1))], 5),
        })
    return results


def _collect_failure_analysis(
    records: list[dict[str, Any]],
    preds_a: list[dict[str, Any]],
    preds_c: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    categories: dict[str, list[dict[str, Any]]] = {
        "missed_by_both": [],
        "detected_only_contextually": [],
        "false_positives_noisy": [],
        "insufficient_history": [],
        "pseudonym_boundary": [],
        "timing_problems": [],
        "baseline_already_detects": [],
        "contextual_adds_no_value": [],
    }
    for idx, (rec, pa, pc) in enumerate(zip(records, preds_a, preds_c)):
        ground_truth = pa["ground_truth"]
        mal = ground_truth == "malicious"
        ba = pa["detected"]
        co = pc["detected"]
        feat = rec["features"]
        sample = {
            "index": idx,
            "scenario": rec["scenario"],
            "ground_truth": ground_truth,
            "baseline_decision": pa["decision"],
            "baseline_reason": pa["reason"],
            "combined_decision": pc["decision"],
            "combined_reason": pc["reason"],
            "speed": round(rec["speed"], 3),
            "derived_speed_mps": round(feat["derived_speed_mps"], 3) if feat.get("derived_speed_mps") is not None else None,
            "speed_error_mps": round(feat["speed_error_mps"], 3) if feat.get("speed_error_mps") is not None else None,
            "acceleration_error_mps2": round(feat["acceleration_error_mps2"], 3) if feat.get("acceleration_error_mps2") is not None else None,
            "heading_error_deg": round(feat["heading_error_deg"], 3) if feat.get("heading_error_deg") is not None else None,
            "record_status": feat.get("record_status"),
        }
        if mal and not ba and not co and len(categories["missed_by_both"]) < 5:
            categories["missed_by_both"].append(sample)
        elif mal and not ba and co and len(categories["detected_only_contextually"]) < 5:
            categories["detected_only_contextually"].append(sample)
        elif not mal and co and not ba and len(categories["false_positives_noisy"]) < 5:
            categories["false_positives_noisy"].append(sample)
        elif pc["reason"] == "INSUFFICIENT_CONTEXT" and len(categories["insufficient_history"]) < 5:
            categories["insufficient_history"].append(sample)
        elif feat.get("record_status") in ("suspicious_zero_dt", "suspicious_negative_dt", "ordinary_large_gap") and len(categories["timing_problems"]) < 5:
            categories["timing_problems"].append(sample)
        elif mal and ba and len(categories["baseline_already_detects"]) < 5:
            categories["baseline_already_detects"].append(sample)
        elif rec["scenario"] == "InTAS_highway_2_constantPositionOffset" and mal and not co and len(categories["contextual_adds_no_value"]) < 5:
            categories["contextual_adds_no_value"].append(sample)
    return categories


def _generate_plots(
    plots_dir: Path,
    overall_metrics: dict[str, dict[str, Any]],
    per_attack_c: dict[str, dict[str, Any]],
    per_attack_a: dict[str, dict[str, Any]],
    test_records: list[dict[str, Any]],
    preds_c: list[dict[str, Any]],
    perf_rows: list[dict[str, Any]],
) -> None:
    # 1. Precision / Recall / F1
    cfgs = ["A_baseline", "B_contextual", "C_combined"]
    write_grouped_bar_svg(
        plots_dir / "precision_recall_f1.svg",
        title="Overall Test Precision, Recall, and F1 (A vs B vs C)",
        categories=cfgs,
        series={
            "Precision": [overall_metrics[c]["precision"] for c in cfgs],
            "Recall": [overall_metrics[c]["recall"] for c in cfgs],
            "F1": [overall_metrics[c]["F1"] for c in cfgs],
        },
        y_max=1.0,
    )
    # 2. False Positive Rate
    write_grouped_bar_svg(
        plots_dir / "false_positive_rate.svg",
        title="False Positive Rate by Configuration (Test Split)",
        categories=cfgs,
        series={"FPR": [overall_metrics[c]["false_positive_rate"] for c in cfgs]},
        y_max=max(0.05, max(overall_metrics[c]["false_positive_rate"] for c in cfgs) * 1.3),
    )
    # 3. Baseline vs Combined per-attack recall
    attacks = [s for s in SCENARIOS if s != "InTAS_highway_2"]
    short_names = [s.replace("InTAS_highway_2_", "") for s in attacks]
    write_grouped_bar_svg(
        plots_dir / "baseline_vs_combined_detection.svg",
        title="Attack Detection Rate (Recall): Baseline (A) vs Combined (C)",
        categories=short_names,
        series={
            "Baseline (A)": [per_attack_a[s]["recall"] for s in attacks],
            "Combined (C)": [per_attack_c[s]["recall"] for s in attacks],
        },
        y_max=1.0,
    )
    # 4. Speed deviation distribution (benign vs constantSpeedOffset)
    bins = ["0-0.5", "0.5-1.5", "1.5-3.0", "3.0-6.0", ">6.0"]
    def _bin_spd_err(recs):
        counts = [0, 0, 0, 0, 0]
        for r in recs:
            v = r["features"].get("speed_error_mps")
            if v is None:
                continue
            if v < 0.5: counts[0] += 1
            elif v < 1.5: counts[1] += 1
            elif v < 3.0: counts[2] += 1
            elif v < 6.0: counts[3] += 1
            else: counts[4] += 1
        return counts

    labeled_records = list(zip(test_records, preds_c))
    ben_recs = [r for r, p in labeled_records if p["ground_truth"] == "benign"]
    cso_recs = [
        r for r, p in labeled_records
        if r["scenario"] == "InTAS_highway_2_constantSpeedOffset"
        and p["ground_truth"] == "malicious"
    ]
    ben_sample = ben_recs[::max(1, len(ben_recs) // max(1, len(cso_recs)))][:len(cso_recs)]
    write_histogram_svg(
        plots_dir / "speed_deviation_distribution.svg",
        title="Speed Error |reported - derived| (m/s): Benign vs constantSpeedOffset",
        bins=bins,
        series={"Benign": _bin_spd_err(ben_sample), "constantSpeedOffset": _bin_spd_err(cso_recs)},
    )
    # 5. Reported vs derived speed (binned mean)
    spd_bins = ["0-15", "15-30", "30-45", "45-60"]
    def _bin_imp_spd(recs):
        counts = [0, 0, 0, 0]
        for r in recs:
            v = r["features"].get("derived_speed_mps")
            if v is None: continue
            if v < 15: counts[0] += 1
            elif v < 30: counts[1] += 1
            elif v < 45: counts[2] += 1
            else: counts[3] += 1
        return counts
    write_histogram_svg(
        plots_dir / "reported_vs_derived_speed.svg",
        title="Derived Speed Distribution (m/s): Benign vs randomPositionOffset",
        bins=spd_bins,
        series={
            "Benign": _bin_imp_spd(ben_recs[:9000]),
            "randomPositionOffset": _bin_imp_spd([
                r for r, p in labeled_records
                if r["scenario"] == "InTAS_highway_2_randomPositionOffset"
                and p["ground_truth"] == "malicious"
            ]),
        },
    )
    # 6. Latency distribution
    lat_bins = ["<0.002", "0.002-0.005", "0.005-0.01", "0.01-0.05", ">0.05"]
    lat_counts = [0, 0, 0, 0, 0]
    for p in preds_c:
        l = p["latency_ms"]
        if l < 0.002: lat_counts[0] += 1
        elif l < 0.005: lat_counts[1] += 1
        elif l < 0.01: lat_counts[2] += 1
        elif l < 0.05: lat_counts[3] += 1
        else: lat_counts[4] += 1
    write_histogram_svg(
        plots_dir / "latency_distribution.svg",
        title="Combined Detector Per-Message Latency Distribution (ms)",
        bins=lat_bins,
        series={"Combined (C)": lat_counts},
    )
    # 7. Throughput vs dataset size
    write_line_svg(
        plots_dir / "throughput_vs_dataset_size.svg",
        title="End-to-End Processing Throughput vs Dataset Size",
        x_values=[float(r["dataset_size"]) for r in perf_rows],
        series={"Throughput (msg/s)": [float(r["throughput_msg_per_s"]) for r in perf_rows]},
        x_label="Dataset Size (messages)",
        y_label="Throughput (msg/s)",
    )
    # 8. Feature distributions summary (heading error)
    hed_bins = ["0-10", "10-35", "35-90", "90-180"]
    def _bin_hed(recs):
        c = [0, 0, 0, 0]
        for r in recs:
            v = r["features"].get("heading_error_deg")
            if v is None: continue
            if v < 10: c[0] += 1
            elif v < 35: c[1] += 1
            elif v < 90: c[2] += 1
            else: c[3] += 1
        return c
    write_histogram_svg(
        plots_dir / "feature_distributions.svg",
        title="Heading Error Distribution (deg): Benign vs reversedHeading",
        bins=hed_bins,
        series={
            "Benign": _bin_hed(ben_recs[:9000]),
            "reversedHeading": _bin_hed([
                r for r, p in labeled_records
                if r["scenario"] == "InTAS_highway_2_reversedHeading"
                and p["ground_truth"] == "malicious"
            ]),
        },
    )


def _write_reports(
    results_dir: Path,
    *,
    thresh_cfg: dict[str, Any],
    overall: dict[str, dict[str, Any]],
    dedup_overall: dict[str, dict[str, Any]],
    per_attack_c: dict[str, dict[str, Any]],
    per_attack_a: dict[str, dict[str, Any]],
    perf_rows: list[dict[str, Any]],
    pre_report: dict[str, Any],
) -> None:
    a = overall["A_baseline"]
    c = overall["C_combined"]
    b = overall["B_contextual"]
    da = dedup_overall["A_baseline"]
    dc = dedup_overall["C_combined"]

    report_md = f"""# Final Experiment Report: VeReMi NextGen Contextual Trajectory Validation

## 1. Implemented Functionality
- **Dataset Ingestion (`v2x/dataset_loader.py`)**: Streams VeReMi NextGen `.zip` archives (`InTAS_highway_2` benign + 5 attack scenarios), preserves `source_file`, `archive_member`, `record_index`, `receiver_id`, `sender_id`, `pseudonym`, `scenario`, and `split`, validates against official `(sender_id, messageID)` ground-truth files, and strips all ground-truth/attacker fields from detector inputs.
- **Preprocessing (`v2x/preprocess.py`)**: Normalizes nanosecond timestamps to seconds, computes pairwise trajectory features (`delta_t_s`, `displacement_m`, `derived_speed_mps`, `speed_error_mps`, `derived_acceleration_mps2`, `acceleration_error_mps2`, `heading_error_deg` using compass CW North=+y convention, `message_delay_s`), handles `dt <= 0`, large gaps (`> 5.0 s`), and identity/pseudonym boundaries.
- **Detectors (`v2x/detectors.py`, `v2x/contextual_detector.py`, `v2x/semantic_gateway.py`)**: Stateless baseline plausibility (`A`), deterministic contextual trajectory validation (`B`), and combined Baseline + Semantic Security Gateway (`C`) returning `ACCEPT`, `FLAG`, `REJECT`, or `INSUFFICIENT_CONTEXT`.
- **Threshold Selection**: Frozen from official `Validation` split (`{thresh_cfg["config_version"]}`, method `{thresh_cfg["selection_method"]}`): `max_implied_speed={thresh_cfg["contextual"]["max_implied_speed"]} m/s`, `max_speed_error={thresh_cfg["contextual"]["max_speed_error"]} m/s`, `max_acceleration_error={thresh_cfg["contextual"]["max_acceleration_error"]} m/s^2`, `max_heading_error={thresh_cfg["contextual"]["max_heading_error"]} deg`.

## 2. Measured Results (Official Test Split)

### 2.1 Overall Comparison (Receiver-Log Observations, N={c["messages"]})
| Configuration | TP | FP | TN | FN | Precision | Recall | F1 | FPR | Legit Accept | Baseline Missed | Additional Detections |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Baseline only | {a["TP"]} | {a["FP"]} | {a["TN"]} | {a["FN"]} | {a["precision"]:.4f} | {a["recall"]:.4f} | {a["F1"]:.4f} | {a["false_positive_rate"]:.4f} | {a["legitimate_acceptance"]:.4f} | {a["baseline_missed_malicious"]} | {a["additional_contextual_detections"]} |
| B. Contextual only | {b["TP"]} | {b["FP"]} | {b["TN"]} | {b["FN"]} | {b["precision"]:.4f} | {b["recall"]:.4f} | {b["F1"]:.4f} | {b["false_positive_rate"]:.4f} | {b["legitimate_acceptance"]:.4f} | {b["baseline_missed_malicious"]} | {b["additional_contextual_detections"]} |
| C. Baseline + Gateway | {c["TP"]} | {c["FP"]} | {c["TN"]} | {c["FN"]} | {c["precision"]:.4f} | {c["recall"]:.4f} | {c["F1"]:.4f} | {c["false_positive_rate"]:.4f} | {c["legitimate_acceptance"]:.4f} | {c["baseline_missed_malicious"]} | {c["additional_contextual_detections"]} |

### 2.2 Deduplicated Transmitted-Message Comparison (Unique `(scenario, sender_id, message_id)`, N={dc["messages"]})
| Configuration | TP | FP | TN | FN | Precision | Recall | F1 | FPR | Additional Detections |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Baseline only | {da["TP"]} | {da["FP"]} | {da["TN"]} | {da["FN"]} | {da["precision"]:.4f} | {da["recall"]:.4f} | {da["F1"]:.4f} | {da["false_positive_rate"]:.4f} | {da["additional_contextual_detections"]} |
| C. Baseline + Gateway | {dc["TP"]} | {dc["FP"]} | {dc["TN"]} | {dc["FN"]} | {dc["precision"]:.4f} | {dc["recall"]:.4f} | {dc["F1"]:.4f} | {dc["false_positive_rate"]:.4f} | {dc["additional_contextual_detections"]} |

### 2.3 Per-Attack Results (Test Split, Receiver Observations)
| Scenario | N | Malicious | Baseline Recall (A) | Combined Recall (C) | Combined Precision | Combined F1 | Combined FPR | Additional Detections |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
""" + "\n".join(
        f"| {s} | {per_attack_c[s]['messages']} | {per_attack_c[s]['malicious_total']} | {per_attack_a[s]['recall']:.4f} | {per_attack_c[s]['recall']:.4f} | {per_attack_c[s]['precision']:.4f} | {per_attack_c[s]['F1']:.4f} | {per_attack_c[s]['false_positive_rate']:.4f} | {per_attack_c[s]['additional_contextual_detections']} |"
        for s in SCENARIOS
    ) + f"""

### 2.4 Computational Performance (Full Test Split, N={perf_rows[-1]["dataset_size"]})
- Total pipeline time (preprocess + detect + evaluate): `{perf_rows[-1]["total_s"]} s`
- Throughput: `{perf_rows[-1]["throughput_msg_per_s"]} msg/s`
- Peak traced memory: `{perf_rows[-1]["peak_memory_mb"]} MB`
- Combined detector latency: mean `{c["mean_latency_ms"]:.5f} ms`, p95 `{c["p95_latency_ms"]:.5f} ms`, p99 `{c["p99_latency_ms"]:.5f} ms`

## 3. Interpretation & Central Conclusion
On the official VeReMi NextGen `InTAS_highway_2` Test split ({c["messages"]} receiver observations; {c["malicious_total"]} malicious, {c["benign_total"]} benign):
- **Baseline (A)** detected `{a["TP"]}` malicious messages (recall `{a["recall"]:.4f}`), missing `{a["baseline_missed_malicious"]}` messages whose reported fields remained within stateless physical bounds.
- **Combined Baseline + Semantic Security Gateway (C)** detected `{c["additional_contextual_detections"]}` additional malicious messages missed by the baseline (total TP=`{c["TP"]}`, recall=`{c["recall"]:.4f}`, F1=`{c["F1"]:.4f}`), with a false-positive rate of `{c["false_positive_rate"]:.4f}` (`{c["FP"]}` / `{c["benign_total"]}`) and mean per-message latency of `{c["mean_latency_ms"]:.5f} ms`.
- **Attack-specific finding**: Contextual trajectory validation is highly effective on `constantSpeedOffset`, `feignedBraking`, `randomPositionOffset`, and `reversedHeading`. Pairwise kinematics do not observe a constant spatial translation because it cancels in `pos[t] - pos[t-1]`; the small residual `constantPositionOffset` detection comes from the independently available communication-range check, not from trajectory differences.

## 4. Limitations & Future Work
- Evaluated on the `InTAS_highway_2` subset (5 attack types; 0 pseudonym changes observed within splits).
- Single-sender pairwise kinematic checks cannot detect constant spatial offsets (`constantPositionOffset`). The current receiver-distance check detects only a small residual; stronger detection requires validated multi-receiver cross-validation or map/RSU geometry.
- Simulated authentication in the synthetic prototype is not cryptographic verification.
"""
    (results_dir / "FINAL_EXPERIMENT_REPORT.md").write_text(report_md, encoding="utf-8")

    paper_md = f"""# Evaluating Contextual Trajectory Consistency Validation for V2X Misbehavior Detection on VeReMi NextGen

## Abstract
Stateless plausibility checks on Vehicle-to-Everything (V2X) Cooperative Awareness Messages (CAMs) fail to detect semantically inconsistent attacks whose reported values remain within nominal physical bounds. We evaluate a deterministic contextual trajectory consistency layer (Semantic Security Gateway) paired with a stateless baseline on the VeReMi NextGen `InTAS_highway_2` benchmark ({c["messages"]} test receiver observations across benign traffic and five attack types). Using thresholds frozen on the official Validation split, the combined detector increases overall attack recall from {a["recall"]:.4f} (Baseline) to {c["recall"]:.4f} (Combined, F1={c["F1"]:.4f}) while maintaining a false-positive rate of {c["false_positive_rate"]:.4f} and throughput of {perf_rows[-1]["throughput_msg_per_s"]} msg/s. Attack-wise analysis reveals strong detection on `constantSpeedOffset`, `feignedBraking`, `randomPositionOffset`, and `reversedHeading`, alongside a fundamental observability limit for `constantPositionOffset`.

## 1. Methodology
- **Data & Splits**: Official `Train` (threshold-free feature analysis), `Validation` (grid-search threshold selection targeting FPR <= 1.5%), and `Test` (frozen evaluation) splits of VeReMi NextGen `InTAS_highway_2`.
- **Ground-Truth Isolation**: All label and `attacker` fields are stripped prior to detector execution and attached only during post-hoc evaluation via `(sender_id, messageID)`.
- **Features**: Pairwise chronological trajectory kinematics (`derived_speed_mps`, `speed_error_mps`, `acceleration_error_mps2`, `heading_error_deg`) with explicit `INSUFFICIENT_CONTEXT` handling for first messages or large time gaps (`> 5.0 s`).

## 2. Results
See [FINAL_EXPERIMENT_REPORT.md](./FINAL_EXPERIMENT_REPORT.md) and `results/metrics/` for full tables, confusion matrices, and SVG figures.

## 3. Limitations & Future Work
- Constant spatial offsets cancel in single-sender differential kinematics; multi-observer triangulation or road-geometry constraints are needed for `constantPositionOffset`.
- Evaluation covers the `highway_2` subset; urban and multi-pseudonym-change scenarios remain for future benchmarking.
"""
    (results_dir / "PAPER_DRAFT.md").write_text(paper_md, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="data/raw")
    parser.add_argument("--thresholds", type=Path, default=Path("configs/thresholds.veremi_nextgen.json"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--results-dir", type=Path, default=Path("results"))
    parser.add_argument("--multi-receiver-config", type=Path, default=Path("configs/multi_receiver.veremi_nextgen.json"))
    parser.add_argument("--work-dir", type=Path, default=None, help="Directory for disk-backed chronological sort databases")
    args = parser.parse_args()

    raw_root = Path(args.root)
    if not raw_root.exists():
        parser.error(f"dataset root does not exist: {raw_root}")

    bcfg, ccfg, thresh_cfg = _load_thresholds(args.thresholds)
    mrcfg = _load_multi_receiver_config(args.multi_receiver_config)
    ingestion_report = IngestionReport()
    pre_report = PreprocessingReport()

    composition_rows: list[dict[str, Any]] = []
    ground_truth: dict[tuple[str, str, str, str, str, str, int], str] = {}
    test_recs: list[dict[str, Any]] = []

    for split in ("Train", "Validation", "Test"):
        gt_keys = load_ground_truth_keys(raw_root / GT_FILES[split])
        # Keep labels only for Test.  Train/Validation labels are needed for
        # composition counts but never for detector execution.
        split_ground_truth = ground_truth if split == "Test" else {}

        def iter_split_records():
            for scen in SCENARIOS:
                zp = list((raw_root / scen / split).glob("*.zip"))[0]
                total = malicious = 0
                for rec in iter_veremi_archive(
                    zp,
                    scenario=scen,
                    split=split,
                    report=ingestion_report,
                    gt_keys=gt_keys,
                    ground_truth_sink=split_ground_truth,
                ):
                    provenance = rec["provenance"]
                    label = split_ground_truth[
                        (
                            split,
                            scen,
                            rec["receiver_id"],
                            rec["sender_id"],
                            rec["message_id"],
                            str(provenance["archive_member"]),
                            int(provenance["record_index"]),
                        )
                    ]
                    total += 1
                    malicious += label == "malicious"
                    yield rec
                composition_rows.append({
                    "split": split,
                    "scenario": scen,
                    "total_observations": total,
                    "benign": total - malicious,
                    "malicious": malicious,
                })

        sorted_recs = iter_sorted_for_trajectory(
            iter_split_records(),
            identity_fields=("split", "scenario", "receiver_id", "sender_id", "pseudonym"),
            work_dir=args.work_dir,
        )
        enriched = enrich_trajectory(
            sorted_recs,
            coordinate_system="cartesian_utm_meters",
            identity_fields=("split", "scenario", "receiver_id", "sender_id", "pseudonym"),
            report=pre_report,
        )
        output_path = args.processed_dir / f"{split.lower()}_preprocessed.jsonl"
        if split == "Test":
            test_recs = list(enriched)
            write_processed_jsonl(test_recs, output_path)
        else:
            write_processed_jsonl(enriched, output_path)

    args.processed_dir.mkdir(parents=True, exist_ok=True)
    (args.processed_dir / "preprocessing_report.json").write_text(json.dumps(pre_report.as_dict(), indent=2), encoding="utf-8")

    # Evaluate frozen config on Test split
    preds = _run_detectors_on_records(
        test_recs, bcfg=bcfg, ccfg=ccfg, ground_truth=ground_truth, mrcfg=mrcfg
    )

    overall = {cfg_name: evaluate_predictions(p_list) for cfg_name, p_list in preds.items()}
    dedup_preds = {cfg_name: _deduplicate_by_transmission(p_list) for cfg_name, p_list in preds.items()}
    dedup_overall = {cfg_name: evaluate_predictions(p_list) for cfg_name, p_list in dedup_preds.items()}

    per_attack_a: dict[str, dict[str, Any]] = {}
    per_attack_c: dict[str, dict[str, Any]] = {}
    for scen in SCENARIOS:
        sub_a = [p for p in preds["A_baseline"] if p["scenario"] == scen]
        sub_c = [p for p in preds["C_combined"] if p["scenario"] == scen]
        per_attack_a[scen] = evaluate_predictions(sub_a)
        per_attack_c[scen] = evaluate_predictions(sub_c)

    # Save structured outputs
    res = args.results_dir
    res.mkdir(parents=True, exist_ok=True)
    (res / "ingestion_report.json").write_text(json.dumps(ingestion_report.as_dict(), indent=2), encoding="utf-8")
    _write_csv(res / "metrics" / "dataset_composition.csv", composition_rows)
    _write_csv(res / "metrics" / "overall_comparison.csv", [{"configuration": k, **v} for k, v in overall.items()])
    _write_csv(res / "metrics" / "deduplicated_comparison.csv", [{"configuration": k, **v} for k, v in dedup_overall.items()])
    _write_csv(res / "per_attack" / "per_attack_combined.csv", [{"scenario": k, **v} for k, v in per_attack_c.items()])
    _write_csv(res / "per_attack" / "per_attack_baseline.csv", [{"scenario": k, **v} for k, v in per_attack_a.items()])

    cm_rows = [
        {"configuration": k, "TP": v["TP"], "FP": v["FP"], "TN": v["TN"], "FN": v["FN"]}
        for k, v in overall.items()
    ]
    _write_csv(res / "confusion_matrices" / "test_confusion_matrices.csv", cm_rows)

    perf_rows = _run_performance_scaling(
        test_recs, bcfg=bcfg, ccfg=ccfg, ground_truth=ground_truth
    )
    _write_csv(res / "performance" / "scaling_benchmark.csv", perf_rows)

    failures = _collect_failure_analysis(test_recs, preds["A_baseline"], preds["C_combined"])
    (res / "failure_analysis").mkdir(parents=True, exist_ok=True)
    (res / "failure_analysis" / "failure_cases.json").write_text(json.dumps(failures, indent=2), encoding="utf-8")

    _generate_plots(res / "plots", overall, per_attack_c, per_attack_a, test_recs, preds["C_combined"], perf_rows)
    (res / "reports").mkdir(parents=True, exist_ok=True)
    _write_reports(
        res,
        thresh_cfg=thresh_cfg,
        overall=overall,
        dedup_overall=dedup_overall,
        per_attack_c=per_attack_c,
        per_attack_a=per_attack_a,
        perf_rows=perf_rows,
        pre_report=pre_report.as_dict(),
    )

    print(json.dumps({
        "ingestion": ingestion_report.as_dict(),
        "preprocessing": pre_report.as_dict(),
        "test_overall": overall,
        "test_deduplicated": dedup_overall,
    }, indent=2))


if __name__ == "__main__":
    main()
