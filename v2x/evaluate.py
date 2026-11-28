"""Evaluation primitives for synthetic tests and normalized benchmark records."""

import time

from v2x.detectors import SemanticGateway, validate_baseline
from v2x.scenarios import build_scenarios


def run_configuration(cases, use_gateway):
    gateway = SemanticGateway()
    records = []

    for case in cases:
        message = case["message"]
        receiver_time = case["receiver_time"]

        start = time.perf_counter_ns()

        baseline_ok, baseline_reason = validate_baseline(
            message, receiver_time
        )

        if not baseline_ok:
            accepted = False
            reason = baseline_reason

        elif use_gateway:
            accepted, reason = gateway.validate(message)

        else:
            accepted = True
            reason = baseline_reason

        elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000

        # The detector never receives ground_truth.
        # The evaluator attaches it only after making a decision.
        records.append({
            "case_id": case["case_id"],
            "accepted": accepted,
            "reason": reason,
            "latency_ms": elapsed_ms,
            "ground_truth": case["ground_truth"],
            "baseline_reason": baseline_reason,
        })

    return records


def calculate_metrics(records):
    """Treat malicious as the positive class and rejection as detection."""
    tp = fp = tn = fn = 0

    for record in records:
        malicious = record["ground_truth"] == "malicious"
        detected = not record["accepted"]

        if malicious and detected:
            tp += 1
        elif not malicious and detected:
            fp += 1
        elif not malicious and not detected:
            tn += 1
        else:
            fn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    benign_total = fp + tn
    malicious_total = tp + fn

    return {
        "messages": len(records),
        "accuracy": (tp + tn) / len(records) if records else 0.0,
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "precision": precision,
        "recall": recall,
        "F1": f1,
        "false_positive_rate": (
            fp / benign_total if benign_total else 0.0
        ),
        "legitimate_acceptance": (
            tn / benign_total if benign_total else 0.0
        ),
        "attack_pass_through": (
            fn / malicious_total if malicious_total else 0.0
        ),
        "mean_latency_ms": (
            sum(r["latency_ms"] for r in records) / len(records)
            if records else 0.0
        ),
    }


def evaluate_predictions(predictions):
    """Calculate metrics after detector decisions, including baseline misses."""
    records = list(predictions)
    tp = fp = tn = fn = baseline_missed = additional = baseline_detected = insufficient = 0
    latencies: list[float] = []
    for record in records:
        malicious = record["ground_truth"] == "malicious"
        detected = bool(record["detected"])
        if malicious and detected:
            tp += 1
        elif not malicious and detected:
            fp += 1
        elif not malicious:
            tn += 1
        else:
            fn += 1
        if malicious:
            if record.get("baseline_detected") is False:
                baseline_missed += 1
                if detected:
                    additional += 1
            elif record.get("baseline_detected") is True:
                baseline_detected += 1
        if record.get("reason") == "INSUFFICIENT_CONTEXT":
            insufficient += 1
        if "latency_ms" in record:
            latencies.append(float(record["latency_ms"]))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    benign_total = fp + tn
    malicious_total = tp + fn
    lat_sorted = sorted(latencies)
    n_lat = len(lat_sorted)
    return {
        "messages": len(records),
        "benign_total": benign_total,
        "malicious_total": malicious_total,
        "accuracy": (tp + tn) / len(records) if records else 0.0,
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "precision": precision,
        "recall": recall,
        "attack_detection_rate": recall,
        "F1": f1,
        "false_positive_rate": fp / benign_total if benign_total else 0.0,
        "legitimate_acceptance": tn / benign_total if benign_total else 0.0,
        "baseline_detected_malicious": baseline_detected,
        "baseline_missed_malicious": baseline_missed,
        "additional_contextual_detections": additional,
        "insufficient_context": insufficient,
        "mean_latency_ms": (sum(lat_sorted) / n_lat) if n_lat else 0.0,
        "p50_latency_ms": lat_sorted[int(0.50 * (n_lat - 1))] if n_lat else 0.0,
        "p95_latency_ms": lat_sorted[int(0.95 * (n_lat - 1))] if n_lat else 0.0,
        "p99_latency_ms": lat_sorted[int(0.99 * (n_lat - 1))] if n_lat else 0.0,
    }


def print_results(name, records):
    metrics = calculate_metrics(records)

    print(f"\n=== {name} ===")
    for key, value in metrics.items():
        if isinstance(value, float):
            print(f"{key:24s}: {value:.4f}")
        else:
            print(f"{key:24s}: {value}")

    print("\nPer-message decisions:")
    print(f"{'ID':5s} {'GT':10s} {'Decision':10s} Reason")
    for r in records:
        decision = "ACCEPT" if r["accepted"] else "REJECT"
        print(
            f"{r['case_id']:5s} "
            f"{r['ground_truth']:10s} "
            f"{decision:10s} "
            f"{r['reason']}"
        )


def main():
    cases = build_scenarios(seed=42)

    baseline_records = run_configuration(cases, use_gateway=False)
    gateway_records = run_configuration(cases, use_gateway=True)

    # Verify that the targeted attack passes the baseline.
    attack = next(r for r in baseline_records if r["case_id"] == "B3")
    assert attack["accepted"], "Targeted attack did not pass baseline"

    # Confirm the exact same scenario IDs were used.
    assert [r["case_id"] for r in baseline_records] == [
        r["case_id"] for r in gateway_records
    ]

    print_results("BASELINE ONLY", baseline_records)
    print_results("BASELINE + GATEWAY", gateway_records)

    print("\n=== Targeted attack comparison ===")
    for records in (baseline_records, gateway_records):
        result = next(r for r in records if r["case_id"] == "B3")
        print(
            f"B3: accepted={result['accepted']}, "
            f"reason={result['reason']}"
        )


if __name__ == "__main__":
    main()
