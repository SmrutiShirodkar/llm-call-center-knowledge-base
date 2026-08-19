"""Provenance-preserving issue → action → outcome → resolution graph utilities."""

from __future__ import annotations

import ast
import re

import pandas as pd


def _as_list(value):
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = ast.literal_eval(value)
            return parsed if isinstance(parsed, list) else []
        except (ValueError, SyntaxError):
            return []
    return []


def _label(value):
    """Normalize formatting only; it does not infer an action taxonomy."""
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _issue_label(record):
    primary = _label(record.get("primary_issue"))
    sub_issue = _label(record.get("sub_issue"))
    status = _label(record.get("sub_issue_verification_status"))
    if sub_issue and status in {"", "verified"}:
        return f"{primary} :: {sub_issue}", "sub_issue"
    return primary, "primary_issue"


def build_evidence_resolution_graph(df_in: pd.DataFrame, min_transition_support: int = 3):
    """Return nodes, provenance-carrying edges, paths, transition counts, and metrics.

    Outcome → resolution edges mean both were observed in one call. They are not
    causal claims. Each edge contains the issue/action/resolution evidence needed
    to audit it back to a transcript.
    """
    required = {"file_id", "primary_issue", "issue_evidence", "resolution_status", "action_attempts"}
    missing = required - set(df_in.columns)
    if missing:
        raise ValueError(f"Missing graph columns: {sorted(missing)}")

    records = df_in.copy()
    if "extraction_status" in records:
        records = records.loc[records["extraction_status"].eq("success")]
    records = records.loc[
        records["primary_issue"].notna() & records["issue_evidence"].astype(str).str.strip().ne("")
    ].copy()

    nodes, edges, paths = {}, [], []

    def add_node(node_id, node_type, label):
        nodes.setdefault(node_id, {"node_id": node_id, "node_type": node_type, "label": label})

    for _, record in records.iterrows():
        file_id = str(record["file_id"])
        issue, issue_level = _issue_label(record)
        if not issue:
            continue
        resolution = _label(record.get("resolution_status"))
        resolution = resolution if resolution in {"resolved", "unresolved", "unknown"} else "unknown"
        issue_id, resolution_id = f"issue::{issue}", f"resolution::{resolution}"
        issue_evidence = str(record.get("issue_evidence") or "").strip()
        resolution_evidence = str(record.get("resolution_evidence") or "").strip() or None
        uncertainty = _label(record.get("uncertainty_level")) or "not_scored"
        add_node(issue_id, "issue", issue)
        add_node(resolution_id, "resolution", resolution)

        attempts = [x for x in _as_list(record.get("action_attempts")) if isinstance(x, dict)]
        attempts = [x for x in attempts if _label(x.get("action")) and str(x.get("evidence") or "").strip()]
        if not attempts:
            edges.append({
                "file_id": file_id, "source_id": issue_id, "target_id": resolution_id,
                "relation": "no_recorded_action_to_resolution", "action_position": None,
                "issue_level": issue_level, "issue_label": issue, "action_label": None,
                "action_outcome": "no_recorded_action", "resolution_status": resolution,
                "issue_evidence": issue_evidence, "action_evidence": None,
                "resolution_evidence": resolution_evidence, "uncertainty_level": uncertainty,
                "causal_interpretation": "not_applicable",
            })
            paths.append({
                "file_id": file_id, "issue_label": issue, "issue_level": issue_level,
                "action_label": None, "action_outcome": "no_recorded_action",
                "resolution_status": resolution, "path_observation_status": "no_recorded_action",
                "issue_evidence": issue_evidence, "action_evidence": None,
                "resolution_evidence": resolution_evidence, "uncertainty_level": uncertainty,
            })
            continue

        for position, attempt in enumerate(attempts, start=1):
            action, outcome = _label(attempt["action"]), _label(attempt.get("outcome"))
            outcome = outcome if outcome in {"successful", "unsuccessful", "unknown"} else "unknown"
            action_id, outcome_id = f"action::{action}", f"outcome::{outcome}"
            action_evidence = str(attempt["evidence"]).strip()
            common = {
                "file_id": file_id, "action_position": position, "issue_level": issue_level,
                "issue_label": issue, "action_label": action, "action_outcome": outcome,
                "resolution_status": resolution, "issue_evidence": issue_evidence,
                "action_evidence": action_evidence, "resolution_evidence": resolution_evidence,
                "uncertainty_level": uncertainty,
            }
            add_node(action_id, "action", action)
            add_node(outcome_id, "action_outcome", outcome)
            edges.extend([
                {**common, "source_id": issue_id, "target_id": action_id,
                 "relation": "observed_issue_to_action", "causal_interpretation": "observed_action_in_call"},
                {**common, "source_id": action_id, "target_id": outcome_id,
                 "relation": "observed_action_to_outcome", "causal_interpretation": "action_outcome_as_extracted"},
                {**common, "source_id": outcome_id, "target_id": resolution_id,
                 "relation": "co_observed_outcome_to_resolution", "causal_interpretation": "not_causal"},
            ])
            paths.append({
                "file_id": file_id, "issue_label": issue, "issue_level": issue_level,
                "action_label": action, "action_outcome": outcome,
                "resolution_status": resolution,
                "path_observation_status": "fully_observed" if resolution != "unknown" else "partial_resolution_unknown",
                "issue_evidence": issue_evidence, "action_evidence": action_evidence,
                "resolution_evidence": resolution_evidence, "uncertainty_level": uncertainty,
            })

    node_df, edge_df, path_df = pd.DataFrame(nodes.values()), pd.DataFrame(edges), pd.DataFrame(paths)
    keys = ["issue_label", "action_label", "action_outcome", "resolution_status"]
    observed = path_df.loc[path_df["action_label"].notna()].copy() if not path_df.empty else path_df
    if observed.empty:
        transitions = pd.DataFrame(columns=[*keys, "observed_paths", "calls", "support_eligible"])
    else:
        transitions = (observed.groupby(keys, dropna=False).agg(
            observed_paths=("file_id", "size"), calls=("file_id", "nunique")
        ).reset_index())
        transitions["support_eligible"] = transitions["calls"].ge(min_transition_support)
        transitions = transitions.sort_values(["calls", "observed_paths"], ascending=False).reset_index(drop=True)
    metrics = pd.Series({
        "input_records": len(df_in), "included_calls": records["file_id"].nunique(),
        "nodes": len(node_df), "edges": len(edge_df), "path_observations": len(path_df),
        "observed_action_events": len(observed),
        "fully_observed_paths": int(path_df["path_observation_status"].eq("fully_observed").sum()) if not path_df.empty else 0,
        "unknown_resolution_paths": int(path_df["resolution_status"].eq("unknown").sum()) if not path_df.empty else 0,
    }, name="value")
    return node_df, edge_df, path_df, transitions, metrics
