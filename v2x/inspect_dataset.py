"""Dataset inspection CLI; reports structure without making schema assumptions."""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any

from v2x.dataset_loader import iter_json_records


def _schema(value: Any, *, prefix: str = "", output: dict[str, set[str]] | None = None) -> dict[str, set[str]]:
    """Collect dotted JSON paths and observed Python types from inspection samples."""
    output = output if output is not None else {}
    if isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else key
            output.setdefault(path, set()).add(type(child).__name__)
            _schema(child, prefix=path, output=output)
    elif isinstance(value, list):
        output.setdefault(prefix, set()).add("list")
        for child in value[:3]:
            _schema(child, prefix=f"{prefix}[]", output=output)
    return output


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _path_metadata(root: Path, path: Path) -> dict[str, str | None]:
    relative = path.relative_to(root)
    parts = relative.parts
    return {
        "scenario": parts[0] if len(parts) >= 3 else None,
        "split": parts[1] if len(parts) >= 3 else None,
    }


def inspect(
    root: str,
    limit: int = 3,
    *,
    manifest_path: str | Path | None = None,
    verify_checksums: bool = False,
) -> dict[str, Any]:
    root_path = Path(root)
    paths = sorted(
        p for p in root_path.rglob("*")
        if p.is_file() and p.suffix.lower() in {".json", ".jsonl", ".zip"}
    )
    output: dict[str, Any] = {
        "root": root,
        "files": [],
        "schema": {},
        "summary": {"files": len(paths), "archives": 0, "ground_truth_files": 0, "errors": 0},
        "note": "Inspection reports observed structure only; field semantics require verified dataset documentation.",
    }
    schema: dict[str, set[str]] = {}
    for path in paths:
        metadata = _path_metadata(root_path, path)
        if path.suffix.lower() == ".zip":
            output["summary"]["archives"] += 1
            try:
                with zipfile.ZipFile(path) as zf:
                    json_members = sorted(
                        n for n in zf.namelist()
                        if not n.endswith("/") and n.lower().endswith((".json", ".jsonl"))
                    )
                    sample = []
                    if json_members:
                        with zf.open(json_members[0]) as stream:
                            data = json.load(stream)
                            if isinstance(data, list):
                                sample = data[:limit]
                            elif isinstance(data, dict):
                                sample = [data]
                    for item in sample:
                        _schema(item, output=schema)
                    output["files"].append({
                        "path": str(path),
                        **metadata,
                        "archive_json_files": len(json_members),
                        "first_member": json_members[0] if json_members else None,
                        "sample_count": len(sample),
                        "sample": sample,
                    })
            except (OSError, ValueError, zipfile.BadZipFile) as exc:
                output["summary"]["errors"] += 1
                output["files"].append({"path": str(path), **metadata, "error": str(exc)})
            continue

        if "ground" in path.name.lower():
            output["summary"]["ground_truth_files"] += 1
        sample = []
        try:
            for item in iter_json_records(path):
                sample.append(item)
                if len(sample) >= limit:
                    break
            for item in sample:
                _schema(item, output=schema)
            output["files"].append({"path": str(path), **metadata, "sample_count": len(sample), "sample": sample})
        except (OSError, ValueError) as exc:
            output["summary"]["errors"] += 1
            output["files"].append({"path": str(path), **metadata, "error": str(exc)})
    output["schema"] = {key: sorted(values) for key, values in sorted(schema.items())}

    if manifest_path is not None:
        manifest_file = Path(manifest_path)
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        checks: list[dict[str, Any]] = []
        for entry in manifest.get("entries", []):
            if entry.get("duplicate_of"):
                continue
            candidate = root_path / entry["path"]
            check: dict[str, Any] = {"path": entry["path"], "exists": candidate.is_file()}
            if candidate.is_file() and verify_checksums:
                check["sha256_matches"] = _sha256(candidate) == entry.get("sha256")
            checks.append(check)
        output["manifest_validation"] = {
            "manifest": str(manifest_file),
            "entries_checked": len(checks),
            "missing": sum(not check["exists"] for check in checks),
            "checksum_verification": verify_checksums,
            "checks": checks,
        }
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default="data/raw")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--manifest", type=Path, default=Path("dataset_manifest.json"))
    parser.add_argument("--verify-checksums", action="store_true")
    args = parser.parse_args()
    manifest = args.manifest if args.manifest.exists() else None
    print(json.dumps(inspect(args.root, args.limit, manifest_path=manifest, verify_checksums=args.verify_checksums), indent=2, default=str))


if __name__ == "__main__":
    main()
