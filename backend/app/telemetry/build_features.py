"""Build the Week 5 dataset and audit from the final successful campaign attempts."""

import argparse
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from app.core.config import REPO_ROOT
from app.runner.run_folder import RunFolder
from app.telemetry import features
from app.telemetry.audit_runs import read_run_log
from app.telemetry.run_loader import LoadedRun, list_run_ids, load_run

META = ["run_id", "candidate_service", "label", "fault_type"]
BASELINE_S = 300
ERROR_TEXT = re.compile(r"exception|traceback|failed|refused|timed out|timeout|panic", re.I)
LEVEL = re.compile(r"\b(FATAL|CRITICAL|ERROR|ERR|WARN(?:ING)?|INFO|DEBUG)\b", re.I)


def _severity(message: str) -> str:
    match = LEVEL.search(message)
    if match:
        word = match.group().lower()
        if word.startswith("warn"):
            return "warn"
        return "info" if word in ("info", "debug") else "error"
    return "error" if ERROR_TEXT.search(message) else "info"


def _seconds(times: pd.Series) -> pd.Series:
    return (times - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds()


def _window(source: pd.DataFrame, start: float, end: float) -> pd.DataFrame:
    # The exporters record window bounds with whole-second precision.
    return source[(source.ts >= int(start)) & (source.ts < end + 1)].copy()


def build_run(run: LoadedRun, services: list[str]) -> tuple[pd.DataFrame, dict]:
    """Keep the same candidate list even when a service emits no data."""
    rid, meta = run.run_id, run.meta
    target = run.label["root_cause_service"]
    if (
        target not in services
        or target != meta.target_service
        or run.label.get("run_id", rid) != rid
        or run.label.get("fault_type", meta.fault_type) != meta.fault_type
    ):
        raise ValueError(f"{rid}: label, metadata or service roster disagree")
    start, end = meta.window_start.timestamp(), meta.window_end.timestamp()
    anchor = start + BASELINE_S
    if not start < anchor < end:
        raise ValueError(f"{rid}: no incident window")
    m = _window(run.metrics.assign(ts=_seconds(run.metrics.time)), start, end)
    if m.duplicated(["ts", "service", "metric"]).any() or not np.isfinite(m.value).all():
        raise ValueError(f"{rid}: duplicate or invalid metrics")
    t = run.spans.rename(columns={"parent_span_id": "parent_id"})
    t["ts"] = t.start_time.dt.as_unit("ns").astype("int64") / 1e9
    t = _window(t, start, end).rename(columns={"ts": "start"})
    if (t.duration_ms < 0).any():
        raise ValueError(f"{rid}: negative span duration")
    logs = _window(run.logs.assign(ts=_seconds(run.logs.time)), start, end)
    docker = logs.source == "docker"
    logs["level"] = logs.level.str.lower()
    logs.loc[docker, "level"] = logs.loc[docker, "message"].map(_severity)
    c = _window(run.changes.assign(ts=_seconds(run.changes.time)), start, end)
    if not set(c.service) <= set(services):
        raise ValueError(f"{rid}: unknown service in change log")
    c["change_type"] = c.change_type.str.replace(r"\W+", "_", regex=True).str.strip("_").str.lower()
    outside = (set(m.service) | set(t.service) | set(logs.service)) - set(services)
    m, t, logs = (df[df.service.isin(services)].copy() for df in (m, t, logs))
    if m.empty or t.empty or logs.empty:
        raise ValueError(f"{rid}: no candidate metrics, spans or logs")
    spans, edges = features.trace_features(t, anchor, services)
    blocks = [
        features.metric_features(m, anchor, services),
        spans,
        features.log_features(logs, anchor, services, (start, end)),
        features.dependency_features(edges, services, spans),
        features.change_features(c, anchor, services),
    ]
    rows = []
    for service in services:
        row = {
            "run_id": rid,
            "candidate_service": service,
            "label": int(service == target),
            "fault_type": meta.fault_type.value,
        }
        for block in blocks:
            row.update(block[service])
        rows.append(row)
    audit = {
        "run_id": rid,
        "metrics": len(m),
        "spans": len(t),
        "log_lines": len(logs),
        "changes": len(c),
        "edges": len(edges),
        "metric_services": m.service.nunique(),
        "span_services": t.service.nunique(),
        "log_services": logs.service.nunique(),
        "baseline_ticks": m.loc[m.ts < anchor, "ts"].nunique(),
        "incident_ticks": m.loc[m.ts >= anchor, "ts"].nunique(),
        "outside_services": ",".join(sorted(outside)),
        "window_seconds": round(end - start, 3),
        "rejected_spans": len(run.spans) - len(t),
        "rejected_logs": len(run.logs) - len(logs),
        "rejected_metrics": len(run.metrics) - len(m),
    }
    return features.add_relative(pd.DataFrame(rows)), audit


def _load(job: tuple[RunFolder, dict, list[str]]) -> tuple[pd.DataFrame, dict]:
    folder, rec, services = job
    run = load_run(folder.root)
    meta = run.meta
    if (
        rec["target_service"] != meta.target_service
        or rec["fault_type"] != meta.fault_type
        or abs(pd.Timestamp(rec["window_start"]).timestamp() - meta.window_start.timestamp()) >= 1
        or abs(pd.Timestamp(rec["window_end"]).timestamp() - meta.window_end.timestamp()) >= 1
    ):
        raise ValueError(f"{run.run_id}: run log and metadata disagree")
    return build_run(run, services)


def assemble(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Apply v1 coverage rules and ensure one positive per run."""
    data = pd.concat(frames, ignore_index=True)
    cols = [
        key
        for key in sorted(set(data) - set(META))
        if not (key.startswith("m_") and key.endswith("_z") and data[key].notna().mean() < 0.5)
    ]
    data = data[META + cols].copy()
    data[cols] = data[cols].fillna(0)
    if (
        data.duplicated(META[:2]).any()
        or not data.label.isin([0, 1]).all()
        or not data.groupby("run_id").label.sum().eq(1).all()
        or not np.isfinite(data[cols].to_numpy(dtype=float)).all()
    ):
        raise ValueError("Duplicate candidates, invalid labels or nonfinite features")
    return data


def build_campaign(
    runs_dir: Path, output: Path, roster: Path, workers: int = 1, expected: int | None = None
) -> pd.DataFrame:
    """Audit recorded final attempts and write local outputs after validation."""
    services = sorted(pd.read_csv(roster).service.tolist())
    if not services or len(set(services)) != len(services):
        raise ValueError("Empty or duplicate service roster")
    records = read_run_log(runs_dir)
    ids = list_run_ids(runs_dir)
    if not records or set(ids) - set(records):
        raise ValueError("Missing campaign log or unrecorded run folders")
    good = sorted(rid for rid, record in records.items() if record["status"] == "ok")
    if not good or set(good) - set(ids) or (expected is not None and len(good) != expected):
        raise ValueError("Incomplete successful campaign")
    jobs = [(RunFolder(runs_dir, rid), records[rid], services) for rid in good]
    if workers == 1:
        results = list(map(_load, jobs))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_load, jobs))
    data = assemble([df for df, _ in results])
    audit = pd.DataFrame([a for _, a in results])
    output.mkdir(parents=True, exist_ok=True)
    audit.to_csv(output / "audit_report.csv", index=False, lineterminator="\n")
    groups = {
        name: [c for c in data if c.removeprefix("rel_").startswith(prefix)]
        for name, prefix in {
            "metrics": "m_",
            "traces": "t_",
            "logs": "l_",
            "dependency": "dep_",
            "changes": "c_",
        }.items()
    }
    if set(data) - set(META) != set().union(*groups.values()):
        raise ValueError("Unclassified feature column")
    drops = {"without_" + name: cols for name, cols in groups.items()}
    drops["without_traces"] = sorted(groups["traces"] + groups["dependency"])
    schema = {"meta_columns": META, "feature_groups": groups, "ablation_sets_drop_these": drops}
    (output / "dataset_v1_columns.json").write_text(
        json.dumps(schema, indent=2) + "\n", encoding="utf-8"
    )
    data.to_csv(output / "dataset_v1.csv", index=False, lineterminator="\n", float_format="%.12g")
    return data


def main() -> None:
    """Run from backend with python -m app.telemetry.build_features."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, default=REPO_ROOT / "runs")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data")
    parser.add_argument("--roster", type=Path, default=REPO_ROOT / "docs" / "services.csv")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--expected", type=int)
    args = parser.parse_args()
    data = build_campaign(args.runs_dir, args.out_dir, args.roster, args.workers, args.expected)
    print(
        json.dumps(
            {
                "rows": len(data),
                "runs": int(data.run_id.nunique()),
                "features": len(data.columns) - len(META),
            }
        )
    )


if __name__ == "__main__":
    main()
