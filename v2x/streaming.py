"""Disk-backed chronological record ordering for bounded-memory preprocessing."""

from __future__ import annotations

import json
import sqlite3
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any


def iter_chronologically_partitioned(
    records: Iterable[dict[str, Any]],
    *,
    identity_fields: tuple[str, ...],
    work_dir: Path | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield records ordered by identity and timestamp without retaining them in RAM.

    SQLite is deliberately used instead of an in-memory sort: the raw record
    payload is spooled to a temporary on-disk database and only one decoded row
    is materialised while iterating. The caller owns no temporary files.
    """
    with tempfile.TemporaryDirectory(dir=work_dir) as directory:
        database = Path(directory) / "trajectory-order.sqlite3"
        with sqlite3.connect(database) as connection:
            connection.execute(
                "CREATE TABLE records (identity TEXT NOT NULL, timestamp REAL NOT NULL, ordinal INTEGER NOT NULL, payload TEXT NOT NULL)"
            )
            rows = (
                (
                    json.dumps([str(record.get(field, "")) for field in identity_fields]),
                    float(record["timestamp"]),
                    ordinal,
                    json.dumps(record, separators=(",", ":")),
                )
                for ordinal, record in enumerate(records)
            )
            connection.executemany("INSERT INTO records VALUES (?, ?, ?, ?)", rows)
            connection.execute("CREATE INDEX ordered_records ON records(identity, timestamp, ordinal)")
            cursor = connection.execute("SELECT payload FROM records ORDER BY identity, timestamp, ordinal")
            for (payload,) in cursor:
                yield json.loads(payload)
