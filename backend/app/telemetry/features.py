"""Candidate-level features for the Week 5 lightweight campaign."""

from collections import defaultdict

import numpy as np
import pandas as pd

Features = dict[str, dict[str, float]]
Edges = set[tuple[str, str]]

ERR_THRESH = 0.05
ANOM_Z = 3.0
CHANGE_LOOKBACK_S = 600
CHANGE_LEAD_S = 30
REL_COLS = {
    "m_max_abs_z": "desc",
    "m_mean_abs_z": "desc",
    "t_err_rate_inc": "desc",
    "t_err_origin_inc": "desc",
    "t_dur_ratio": "desc",
    "t_first_err_rel": "asc",
    "l_err_rate_per_min": "desc",
    "l_err_ratio": "desc",
    "c_n_recent": "desc",
}


def _dur(lo, hi, inc_ts):
    return max(inc_ts - lo, 1.0), max(hi - inc_ts, 1.0)


def metric_features(m: pd.DataFrame, inc_ts: float, services: list[str]) -> Features:
    """Contrast metric means before and after the scheduled injection."""
    feats = {s: {} for s in services}
    if m is None or m.empty:
        return feats
    m = m.dropna(subset=["ts", "value"])
    base = m[m.ts < inc_ts].groupby(["service", "metric"]).value.agg(["mean", "std", "count"])
    inc = m[m.ts >= inc_ts].groupby(["service", "metric"]).value.agg(inc_mean="mean", inc_n="count")
    j = base.join(inc, how="inner")
    denom = np.maximum(np.maximum(j["std"].fillna(0), 0.05 * j["mean"].abs()), 1e-6)
    j["z"] = ((j["inc_mean"] - j["mean"]) / denom).clip(-50, 50)
    base_n = base["count"].groupby(level=0).sum()
    inc_n = inc["inc_n"].groupby(level=0).sum()
    for s in services:
        f = feats[s]
        bn, inn = int(base_n.get(s, 0)), int(inc_n.get(s, 0))
        f["m_base_samples"], f["m_inc_samples"] = bn, inn
        f["m_missing_inc"] = int(inn == 0 and bn > 0)
        if s in j.index.get_level_values(0):
            z = j.xs(s, level=0)["z"]
            for metric, v in z.items():
                f[f"m_{metric}_z"] = float(v)
            f["m_max_abs_z"] = float(z.abs().max())
            f["m_mean_abs_z"] = float(z.abs().mean())
            f["m_n_anom"] = int((z.abs() > ANOM_Z).sum())
    return feats


def trace_features(t: pd.DataFrame, inc_ts: float, services: list[str]) -> tuple[Features, Edges]:
    """Link spans within each trace, then measure timing and error origins."""
    feats = {s: {} for s in services}
    edges = set()
    if t is None or t.empty:
        return feats, edges
    t = t.dropna(subset=["start"]).copy()
    t["key"] = t.trace_id + "|" + t.span_id
    t["pkey"] = (t.trace_id + "|" + t.parent_id.fillna("")).where(t.parent_id.notna())
    svc_of = dict(zip(t.key, t.service, strict=True))
    parent_svc = t.pkey.map(svc_of)
    cross = parent_svc.notna() & (parent_svc != t.service)
    edges = set(zip(parent_svc[cross], t.service[cross], strict=True))
    err_parents = set(t.loc[t.is_error, "pkey"].dropna())
    t["is_origin"] = t.is_error & ~t.key.isin(err_parents)
    base_dur, inc_dur = _dur(t.start.min(), t.start.max(), inc_ts)
    inc_all = t[t.start >= inc_ts]
    total_origins = max(int(inc_all.is_origin.sum()), 1)
    for s in services:
        ts_ = t[t.service == s]
        b, i = ts_[ts_.start < inc_ts], ts_[ts_.start >= inc_ts]
        f = feats[s]
        f["t_n_spans_inc"] = len(i)
        rate_b, rate_i = len(b) / base_dur, len(i) / inc_dur
        f["t_span_rate_ratio"] = float(np.clip((rate_i + 1e-3) / (rate_b + 1e-3), 0, 10))
        f["t_err_rate_inc"] = float(i.is_error.mean()) if len(i) else 0.0
        f["t_err_rate_base"] = float(b.is_error.mean()) if len(b) else 0.0
        f["t_err_delta"] = f["t_err_rate_inc"] - f["t_err_rate_base"]
        f["t_err_spans_inc"] = int(i.is_error.sum())
        f["t_err_origin_inc"] = int(i.is_origin.sum())
        f["t_err_origin_share"] = f["t_err_origin_inc"] / total_origins
        f["t_p95_dur_inc"] = float(i.duration_ms.quantile(0.95)) if len(i) else 0.0
        mb, mi = (
            (b.duration_ms.median() if len(b) else np.nan),
            (i.duration_ms.median() if len(i) else np.nan),
        )
        f["t_dur_ratio"] = (
            float(np.clip(mi / max(mb, 1e-3), 0, 100)) if pd.notna(mb) and pd.notna(mi) else 1.0
        )
        errs = i[i.is_error]
        f["t_first_err_rel"] = float(errs.start.min() - inc_ts) if len(errs) else float(inc_dur)
    return feats, edges


def log_features(
    lg: pd.DataFrame, inc_ts: float, services: list[str], span_hint: tuple[float, float]
) -> Features:
    """Summarize error and warning counts over the collection window."""
    feats = {s: {} for s in services}
    if lg is None or lg.empty:
        return feats
    lg = lg.copy()
    lo, hi = (lg.ts.min(), lg.ts.max()) if lg.ts.notna().any() else (inc_ts, inc_ts)
    lo, hi = min(lo, span_hint[0]), max(hi, span_hint[1])
    base_dur, inc_dur = _dur(lo, hi, inc_ts)
    for s in services:
        x = lg[lg.service == s]
        b, i = x[x.ts < inc_ts], x[x.ts >= inc_ts]
        f = feats[s]
        ei, eb = i[i.level == "error"], b[b.level == "error"]
        f["l_n_lines"] = len(x)
        f["l_err_inc"], f["l_warn_inc"] = len(ei), int((i.level == "warn").sum())
        f["l_err_rate_per_min"] = len(ei) / (inc_dur / 60.0)
        f["l_err_base_per_min"] = len(eb) / (base_dur / 60.0)
        f["l_err_ratio"] = float(
            np.clip((f["l_err_rate_per_min"] + 0.01) / (f["l_err_base_per_min"] + 0.01), 0, 1000)
        )
        f["l_first_err_rel"] = float(ei.ts.min() - inc_ts) if len(ei) else float(inc_dur)
    return feats


def dependency_features(edges: Edges, services: list[str], feats: Features) -> Features:
    """Count directed neighbours and reachability in the observed graph."""
    callees, callers = defaultdict(set), defaultdict(set)
    for a, b in edges:
        callees[a].add(b)
        callers[b].add(a)

    def reach(start, graph):
        seen, stack = set(), [start]
        while stack:
            for n in graph[stack.pop()]:
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
        return seen - {start}

    def bad(s: str) -> bool:
        return feats.get(s, {}).get("t_err_rate_inc", 0.0) > ERR_THRESH

    out = {}
    for s in services:
        out[s] = {
            "dep_out_degree": len(callees[s]),
            "dep_in_degree": len(callers[s]),
            "dep_n_downstream_dependents": len(reach(s, callers)),
            "dep_n_transitive_callees": len(reach(s, callees)),
            "dep_n_erroring_callees": sum(bad(c) for c in callees[s]),
            "dep_n_erroring_callers": sum(bad(c) for c in callers[s]),
        }
    return out


def change_features(ch: pd.DataFrame, inc_ts: float, services: list[str]) -> Features:
    """Count changes and measure recency without using label metadata."""
    feats = {s: {} for s in services}
    empty = pd.DataFrame(columns=["ts", "service", "change_type"])
    ch = empty if ch is None else ch.dropna(subset=["ts"])
    recent = ch[(ch.ts >= inc_ts - CHANGE_LOOKBACK_S) & (ch.ts <= inc_ts + CHANGE_LEAD_S)]
    n_recent = len(recent)
    for s in services:
        cs, rs = ch[ch.service == s], recent[recent.service == s]
        f = feats[s]
        f["c_n_total"], f["c_n_recent"], f["c_has_recent"] = len(cs), len(rs), int(len(rs) > 0)
        f["c_min_gap_s"] = (
            float(np.clip(inc_ts - rs.ts.max(), 0, CHANGE_LOOKBACK_S))
            if len(rs)
            else float(CHANGE_LOOKBACK_S)
        )
        f["c_run_n_recent"] = n_recent
        f["c_share_of_recent"] = len(rs) / n_recent if n_recent else 0.0
        for ty, k in rs.change_type.value_counts().items():
            f[f"c_type_{ty}_recent"] = int(k)
    return feats


def add_relative(df: pd.DataFrame) -> pd.DataFrame:
    """Add ranks and ratios within one run only."""
    for col, direction in REL_COLS.items():
        if col not in df:
            continue
        df[f"rel_{col}_rank"] = df[col].rank(
            pct=True, ascending=(direction == "desc"), method="average"
        )
        if direction == "desc":
            df[f"rel_{col}_ratio_to_max"] = df[col] / max(df[col].abs().max(), 1e-9)
    return df
