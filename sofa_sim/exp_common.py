#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage-4 batch infrastructure: crash-safe JSONL checkpointing + summaries."""
from __future__ import annotations

import json
import os
import statistics
import time


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def read_jsonl(path: str) -> list[dict]:
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                # A torn last line after a hard kill is tolerated; the trial is
                # simply rerun on resume.
                continue
    return rows


def done_keys(path: str, fields: tuple[str, ...]) -> set[tuple]:
    keys = set()
    for row in read_jsonl(path):
        try:
            keys.add(tuple(row[f] for f in fields))
        except KeyError:
            continue
    return keys


def append_jsonl(path: str, row: dict) -> None:
    """Append one record and fsync so an interrupted run loses at most one trial."""
    ensure_dir(os.path.dirname(os.path.abspath(path)))
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def write_json(path: str, payload: dict) -> None:
    ensure_dir(os.path.dirname(os.path.abspath(path)))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def mean_std(values: list[float]) -> tuple[float, float]:
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return (float("nan"), float("nan"))
    if len(vals) == 1:
        return (vals[0], 0.0)
    return (float(statistics.fmean(vals)), float(statistics.stdev(vals)))


def median_iqr(values: list[float]) -> tuple[float, float, float]:
    vals = sorted(float(v) for v in values if v is not None)
    if not vals:
        return (float("nan"), float("nan"), float("nan"))
    med = float(statistics.median(vals))
    if len(vals) == 1:
        return (med, vals[0], vals[0])
    q1, _q2, q3 = statistics.quantiles(vals, n=4, method="inclusive")
    return (med, float(q1), float(q3))


def timestamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")