"""Schema-configured, provenance-preserving JSON/JSONL/ZIP ingestion for VeReMi NextGen.

Supports nested directories, JSON arrays, JSON objects containing record arrays,
JSON Lines, and .zip archives without modifying raw files. Ground-truth fields
are strictly isolated from detector-facing records.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator


GROUND_TRUTH_KEYS = frozenset({
    "ground_truth",
    "attacker",
    "attack_type",
    "is_malicious",
    "label",
    "labels",
})


@dataclass
class IngestionReport:
    files: int = 0
    records_encountered: int = 0
    valid_records: int = 0
    malformed_records: int = 0
    missing_field_records: int = 0
    unparseable_timestamp_records: int = 0
    unmatched_records: int = 0
    duplicate_candidates: int = 0
    errors: list[dict[str, str]] = field(default_factory=list)
    quarantine: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "files": self.files,
            "records_encountered": self.records_encountered,
            "valid_records": self.valid_records,
            "malformed_records": self.malformed_records,
            "missing_field_records": self.missing_field_records,
            "unparseable_timestamp_records": self.unparseable_timestamp_records,
            "unmatched_records": self.unmatched_records,
            "duplicate_candidates": self.duplicate_candidates,
            "errors": list(self.errors),
            "quarantine_count": len(self.quarantine),
        }

    def record_error(
        self,
        *,
        source_file: str,
        record_index: int | str,
        reason: str,
        category: str = "malformed",
        raw_snippet: Any = None,
    ) -> None:
        if category == "missing_field":
            self.missing_field_records += 1
        elif category == "unparseable_timestamp":
            self.unparseable_timestamp_records += 1
        elif category == "unmatched_gt":
            self.unmatched_records += 1
        else:
            self.malformed_records += 1

        entry = {
            "source_file": str(source_file),
            "record_index": str(record_index),
            "category": category,
            "reason": reason,
        }
        if len(self.errors) < 500:
            self.errors.append(entry)
        if len(self.quarantine) < 200:
            q = dict(entry)
            if raw_snippet is not None:
                q["raw"] = raw_snippet
            self.quarantine.append(q)


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _record_values(value: Any, record_key: str | None = None) -> Iterator[Any]:
    if isinstance(value, list):
        yield from value
    elif isinstance(value, dict):
        if record_key and isinstance(value.get(record_key), list):
            yield from value[record_key]
        else:
            yield value
    else:
        raise ValueError("top-level JSON value is neither an object nor an array")


def _iter_stream_records(stream: io.TextIOBase, record_key: str | None = None, *, is_jsonl: bool = False) -> Iterator[Any]:
    if is_jsonl:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSONL at line {line_number}: {exc}") from exc
        return
    first = stream.read(1)
    stream.seek(0)
    if not first:
        return
    if first not in "[{":
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSONL at line {line_number}: {exc}") from exc
        return
    try:
        value = json.load(stream)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc}") from exc
    yield from _record_values(value, record_key)


def iter_json_records(path: Path, record_key: str | None = None) -> Iterator[Any]:
    """Yield records from JSON or JSONL without retaining prior records."""
    with path.open("r", encoding="utf-8") as stream:
        yield from _iter_stream_records(stream, record_key, is_jsonl=(path.suffix.lower() == ".jsonl"))


def _get_path(record: dict[str, Any], path: str) -> Any:
    value: Any = record
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            raise KeyError(path)
        value = value[part]
    return value


def strip_ground_truth(record: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow copy of record with all ground-truth/label fields removed."""
    return {k: v for k, v in record.items() if k not in GROUND_TRUTH_KEYS}


def normalize_record(
    raw: Any,
    *,
    field_map: dict[str, str],
    source_file: Path,
    record_index: int,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise TypeError("record is not a JSON object")
    normalized = {name: _get_path(raw, path) for name, path in field_map.items()}
    normalized["provenance"] = {
        "source_file": str(source_file),
        "record_index": record_index,
    }
    if metadata:
        normalized["metadata"] = dict(metadata)
    return normalized


def iter_dataset(
    root: str | Path,
    *,
    field_map: dict[str, str],
    record_key: str | None = None,
    metadata: dict[str, Any] | None = None,
    report: IngestionReport | None = None,
    suffixes: tuple[str, ...] = (".json", ".jsonl"),
) -> Iterator[dict[str, Any]]:
    """Yield normalized records and retain malformed-record provenance in report."""
    root_path = Path(root)
    files = [root_path] if root_path.is_file() else sorted(
        p for p in root_path.rglob("*") if p.is_file() and p.suffix.lower() in suffixes
    )
    report = report or IngestionReport()
    for path in files:
        report.files += 1
        try:
            records = iter_json_records(path, record_key)
            for index, raw in enumerate(records):
                report.records_encountered += 1
                try:
                    normalized = normalize_record(
                        raw, field_map=field_map, source_file=path,
                        record_index=index, metadata=metadata,
                    )
                except KeyError as exc:
                    report.record_error(
                        source_file=str(path), record_index=index,
                        reason=f"missing field {exc.args[0]}", category="missing_field",
                    )
                    continue
                except (TypeError, ValueError) as exc:
                    report.record_error(
                        source_file=str(path), record_index=index,
                        reason=str(exc), category="malformed",
                    )
                    continue
                report.valid_records += 1
                yield normalized
        except (OSError, ValueError) as exc:
            report.record_error(
                source_file=str(path), record_index=-1,
                reason=str(exc), category="malformed",
            )


def _parse_float(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} is boolean")
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"unparseable {name}: {value!r}") from exc
    if not math.isfinite(num):
        raise ValueError(f"non-finite {name}: {value!r}")
    return num


def _parse_int(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{name} is boolean")
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"unparseable {name}: {value!r}") from exc


def _parse_xyz(value: Any, name: str) -> tuple[float, float, float]:
    if not isinstance(value, str):
        raise ValueError(f"{name} is not a comma-separated string: {value!r}")
    parts = value.split(",")
    if len(parts) != 3:
        raise ValueError(f"{name} does not have 3 components: {value!r}")
    return (
        _parse_float(parts[0], f"{name}.x"),
        _parse_float(parts[1], f"{name}.y"),
        _parse_float(parts[2], f"{name}.z"),
    )


def parse_veremi_record(
    raw: Any,
    *,
    scenario: str,
    split: str,
    receiver_id: str,
    source_file: str,
    archive_member: str | None,
    record_index: int,
    report: IngestionReport | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Parse one raw VeReMi NextGen record into (detector_record, ground_truth_label).

    Returns (None, None) and records into report if malformed/missing/unparseable.
    Ground truth is NEVER placed inside detector_record.
    """
    if not isinstance(raw, dict):
        if report:
            report.record_error(
                source_file=source_file, record_index=record_index,
                reason="record is not a JSON object", category="malformed",
            )
        return None, None

    required_top = ("rcvTime", "sendTime", "sender_id", "sender_alias", "messageID", "sender")
    for key in required_top:
        if key not in raw:
            if report:
                report.record_error(
                    source_file=source_file, record_index=record_index,
                    reason=f"missing top-level field {key}", category="missing_field",
                )
            return None, None

    sender_obj = raw.get("sender")
    if not isinstance(sender_obj, dict):
        if report:
            report.record_error(
                source_file=source_file, record_index=record_index,
                reason="sender field is not an object", category="malformed",
            )
        return None, None

    for key in ("pos", "spd", "acl", "hed"):
        if key not in sender_obj:
            if report:
                report.record_error(
                    source_file=source_file, record_index=record_index,
                    reason=f"missing sender.{key}", category="missing_field",
                )
            return None, None

    try:
        send_time_ns = _parse_int(raw["sendTime"], "sendTime")
        rcv_time_ns = _parse_int(raw["rcvTime"], "rcvTime")
    except ValueError as exc:
        if report:
            report.record_error(
                source_file=source_file, record_index=record_index,
                reason=str(exc), category="unparseable_timestamp",
            )
        return None, None

    try:
        x, y, z = _parse_xyz(sender_obj["pos"], "sender.pos")
        speed = _parse_float(sender_obj["spd"], "sender.spd")
        acceleration = _parse_float(sender_obj["acl"], "sender.acl")
        heading = _parse_float(sender_obj["hed"], "sender.hed")
        message_id = str(raw["messageID"])
        sender_id = str(raw["sender_id"])
        pseudonym = str(raw["sender_alias"])
    except ValueError as exc:
        if report:
            report.record_error(
                source_file=source_file, record_index=record_index,
                reason=str(exc), category="malformed",
            )
        return None, None

    # Ground truth extracted separately, never attached to detector_record.
    att_val = raw.get("attacker", 0)
    gt_label = "malicious" if att_val in (1, "1", True) else "benign"

    rx_x = rx_y = None
    rx_noise_x = rx_noise_y = None
    rcv_obj = raw.get("receiver")
    if isinstance(rcv_obj, dict) and "pos" in rcv_obj:
        try:
            rx_x, rx_y, _ = _parse_xyz(rcv_obj["pos"], "receiver.pos")
        except ValueError:
            rx_x = rx_y = None
    if isinstance(rcv_obj, dict) and "pos_noise" in rcv_obj:
        try:
            rx_noise_x, rx_noise_y, _ = _parse_xyz(rcv_obj["pos_noise"], "receiver.pos_noise")
        except ValueError:
            rx_noise_x = rx_noise_y = None

    detector_record: dict[str, Any] = {
        "message_id": message_id,
        "sender_id": sender_id,
        "pseudonym": pseudonym,
        "receiver_id": receiver_id,
        "scenario": scenario,
        "split": split,
        "send_time_ns": send_time_ns,
        "receive_time_ns": rcv_time_ns,
        "timestamp": send_time_ns / 1e9,
        "receiver_time": rcv_time_ns / 1e9,
        "x": x,
        "y": y,
        "z": z,
        "receiver_x": rx_x,
        "receiver_y": rx_y,
        "receiver_pos_noise_x": rx_noise_x,
        "receiver_pos_noise_y": rx_noise_y,
        "speed": speed,
        "acceleration": acceleration,
        "heading": heading,
        "drivers_profile": sender_obj.get("driversProfile"),
        "provenance": {
            "source_file": source_file,
            "archive_member": archive_member,
            "record_index": record_index,
        },
    }
    return detector_record, gt_label


def load_ground_truth_keys(gt_path: Path) -> set[tuple[str, str]]:
    """Load official (sender_id, messageID) keys from a VeReMi NextGen ground-truth JSON."""
    data = json.loads(gt_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"ground truth file is not a JSON list: {gt_path}")
    return {(str(item["sender_id"]), str(item["messageID"])) for item in data}


def iter_veremi_archive(
    zip_path: Path,
    *,
    scenario: str,
    split: str,
    report: IngestionReport | None = None,
    gt_keys: set[tuple[str, str]] | None = None,
    include_ground_truth: bool = False,
    ground_truth_sink: dict[tuple[str, str, str, str, str, str, int], str] | None = None,
) -> Iterator[dict[str, Any]]:
    """Stream records from a VeReMi NextGen .zip archive.

    If include_ground_truth is False (default for detector pipelines),
    no ground-truth labels or attacker flags are present on yielded records.
    When ``ground_truth_sink`` is supplied, labels are written to that
    evaluator-owned side map keyed by the complete observation provenance
    ``(split, scenario, receiver_id, sender_id, message_id, archive_member, record_index)``
    without being added to yielded detector records.
    """
    report = report or IngestionReport()
    seen_transmissions: set[tuple[str, str]] = set()

    try:
        zf = zipfile.ZipFile(zip_path)
    except (OSError, zipfile.BadZipFile) as exc:
        report.record_error(
            source_file=str(zip_path), record_index=-1,
            reason=f"cannot open zip: {exc}", category="malformed",
        )
        return

    with zf:
        members = sorted(
            n for n in zf.namelist()
            if not n.endswith("/") and n.lower().endswith((".json", ".jsonl"))
        )
        for member in members:
            report.files += 1
            receiver_id = Path(member).stem
            source_desc = f"{zip_path}!{member}"
            try:
                with zf.open(member) as raw_bytes:
                    text_stream = io.TextIOWrapper(raw_bytes, encoding="utf-8")
                    for index, raw in enumerate(_iter_stream_records(text_stream)):
                        report.records_encountered += 1
                        rec, gt_label = parse_veremi_record(
                            raw,
                            scenario=scenario,
                            split=split,
                            receiver_id=receiver_id,
                            source_file=str(zip_path),
                            archive_member=member,
                            record_index=index,
                            report=report,
                        )
                        if rec is None:
                            continue

                        tx_key = (rec["sender_id"], rec["message_id"])
                        if tx_key in seen_transmissions:
                            report.duplicate_candidates += 1
                        else:
                            seen_transmissions.add(tx_key)

                        if gt_keys is not None and tx_key not in gt_keys:
                            report.record_error(
                                source_file=source_desc, record_index=index,
                                reason=f"unmatched ground-truth key {tx_key}",
                                category="unmatched_gt",
                            )

                        report.valid_records += 1
                        if ground_truth_sink is not None:
                            ground_truth_sink[
                                (
                                    split,
                                    scenario,
                                    receiver_id,
                                    rec["sender_id"],
                                    rec["message_id"],
                                    str(member),
                                    index,
                                )
                            ] = gt_label
                        if include_ground_truth:
                            rec = dict(rec)
                            rec["_eval_ground_truth"] = gt_label
                            rec["_eval_attack_type"] = scenario
                        yield rec
            except (OSError, ValueError, UnicodeDecodeError) as exc:
                report.record_error(
                    source_file=source_desc, record_index=-1,
                    reason=str(exc), category="malformed",
                )
