"""Deterministic bijection checker between Lifecycle DSL profiles and JSON blueprints."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lifecycle import Lifecycle, embedded_catalog, read_regular_bytes, validate_text

BIJECTION_SCHEMA = "lifecycle.blueprint-bijection/v1"


@dataclass(frozen=True)
class GraphProjection:
    """Canonical normalized projection of a lifecycle graph and rejection matrix."""

    identifier: str
    initial_state: str | None
    terminal_states: frozenset[str]
    states: frozenset[str]
    events: frozenset[str]
    transitions: dict[tuple[str, str], str]
    explicit_rejects: frozenset[tuple[str, str]]
    non_fail_closed: tuple[tuple[str, str], ...] = ()

    @property
    def rejection_matrix(self) -> frozenset[tuple[str, str]]:
        """Every ``(state, event)`` pair not accepted by a transition."""
        return frozenset(
            (state, event)
            for state in self.states
            for event in self.events
            if (state, event) not in self.transitions
        )


def _norm(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip().upper().replace("-", "_")


def _strict_json_object(raw: bytes) -> dict[str, Any]:
    def strict_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(token: str) -> Any:
        raise ValueError(f"non-finite JSON constant: {token}")

    data = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=strict_pairs,
        parse_constant=reject_constant,
    )
    if not isinstance(data, dict):
        raise ValueError("blueprint JSON must be an object")
    return data


def project_lifecycle(model: Lifecycle) -> GraphProjection:
    """Project a validated Lifecycle DSL model into its canonical graph form."""
    initials = sorted(state.name for state in model.states.values() if state.initial)
    if len(initials) != 1:
        raise ValueError(
            f"lifecycle {model.name!r} must have exactly one initial state, found {initials}"
        )
    terminals = frozenset(
        state.name for state in model.states.values() if state.terminal
    )
    transitions: dict[tuple[str, str], str] = {}
    for tr in model.transitions:
        key = (tr.source, tr.event)
        if key in transitions:
            raise ValueError(
                f"duplicate transition for {key} in lifecycle {model.name!r}"
            )
        transitions[key] = tr.target
    explicit_rejects = frozenset((rej.state, rej.event) for rej in model.rejects)
    return GraphProjection(
        identifier=model.name,
        initial_state=initials[0],
        terminal_states=terminals,
        states=frozenset(model.states),
        events=frozenset(model.events),
        transitions=transitions,
        explicit_rejects=explicit_rejects,
    )


def project_blueprint(blueprint: dict[str, Any]) -> GraphProjection:
    """Project a Wellmanifest JSON lifecycle blueprint into canonical graph form."""
    if not isinstance(blueprint, dict):
        raise ValueError("blueprint must be a mapping")
    blueprint_id = blueprint.get("blueprintId") or blueprint.get("id")
    if not isinstance(blueprint_id, str) or not blueprint_id.strip():
        raise ValueError("blueprintId must be a non-empty string")
    raw_stages = blueprint.get("stages")
    raw_transitions = blueprint.get("transitions")
    if not isinstance(raw_stages, list) or not raw_stages:
        raise ValueError("blueprint stages must be a non-empty list")
    if not isinstance(raw_transitions, list):
        raise ValueError("blueprint transitions must be a list")

    states: set[str] = set()
    terminals: set[str] = set()
    for stage in raw_stages:
        if not isinstance(stage, dict):
            raise ValueError("blueprint stage entry must be an object")
        stage_id = _norm(stage.get("id"), "stage.id")
        if stage_id in states:
            raise ValueError(f"duplicate blueprint stage: {stage_id}")
        states.add(stage_id)
        if stage.get("terminal") is True:
            terminals.add(stage_id)

    initial_state = _norm(blueprint.get("initialStage"), "initialStage")
    if initial_state not in states:
        raise ValueError(f"initialStage {initial_state!r} is not declared in stages")

    events: set[str] = set()
    transitions: dict[tuple[str, str], str] = {}
    non_fail_closed: list[tuple[str, str]] = []
    for entry in raw_transitions:
        if not isinstance(entry, dict):
            raise ValueError("blueprint transition entry must be an object")
        src = _norm(entry.get("from"), "transition.from")
        dst = _norm(entry.get("to"), "transition.to")
        action = _norm(entry.get("action"), "transition.action")
        if src not in states or dst not in states:
            raise ValueError(
                f"transition {src} -> {dst} on {action} references unknown stage"
            )
        key = (src, action)
        if key in transitions:
            raise ValueError(f"duplicate blueprint transition for {key}")
        transitions[key] = dst
        events.add(action)
        if entry.get("failClosed") is not True:
            non_fail_closed.append(key)

    explicit_rejects: set[tuple[str, str]] = set()
    raw_rejects = blueprint.get("rejects")
    if raw_rejects is not None:
        if not isinstance(raw_rejects, list):
            raise ValueError("blueprint rejects must be a list")
        for rej in raw_rejects:
            if not isinstance(rej, dict):
                raise ValueError("blueprint reject entry must be an object")
            state = _norm(rej.get("state"), "reject.state")
            action = _norm(rej.get("action"), "reject.action")
            explicit_rejects.add((state, action))
            events.add(action)

    return GraphProjection(
        identifier=blueprint_id.strip(),
        initial_state=initial_state,
        terminal_states=frozenset(terminals),
        states=frozenset(states),
        events=frozenset(events),
        transitions=transitions,
        explicit_rejects=frozenset(explicit_rejects),
        non_fail_closed=tuple(sorted(non_fail_closed)),
    )


def _pair_list(pairs: set[tuple[str, str]] | frozenset[tuple[str, str]]) -> list[str]:
    return sorted(f"{state}:{event}" for state, event in pairs)


def check_bijection(model: Lifecycle, blueprint: dict[str, Any]) -> dict[str, Any]:
    """Verify exact bijection across start, terminals, graph and rejection matrix."""
    dsl = project_lifecycle(model)
    bp = project_blueprint(blueprint)
    findings: list[dict[str, str]] = []

    initial_match = dsl.initial_state == bp.initial_state
    if not initial_match:
        findings.append({
            "code": "LFC-BIJ-001",
            "detail": f"initial state mismatch: dsl={dsl.initial_state} blueprint={bp.initial_state}",
        })

    terminal_match = dsl.terminal_states == bp.terminal_states
    if not terminal_match:
        findings.append({
            "code": "LFC-BIJ-002",
            "detail": (
                f"terminal states mismatch: dsl={sorted(dsl.terminal_states)} "
                f"blueprint={sorted(bp.terminal_states)}"
            ),
        })

    missing_states = sorted(dsl.states - bp.states)
    extra_states = sorted(bp.states - dsl.states)
    if missing_states or extra_states:
        findings.append({
            "code": "LFC-BIJ-003",
            "detail": f"state set mismatch: missing={missing_states} extra={extra_states}",
        })

    missing_events = sorted(dsl.events - bp.events)
    extra_events = sorted(bp.events - dsl.events)
    if missing_events or extra_events:
        findings.append({
            "code": "LFC-BIJ-004",
            "detail": f"event set mismatch: missing={missing_events} extra={extra_events}",
        })

    dsl_keys = set(dsl.transitions)
    bp_keys = set(bp.transitions)
    missing_transitions = _pair_list(dsl_keys - bp_keys)
    extra_transitions = _pair_list(bp_keys - dsl_keys)
    target_mismatches = sorted(
        f"{state}:{event} dsl={dsl.transitions[(state, event)]} blueprint={bp.transitions[(state, event)]}"
        for state, event in (dsl_keys & bp_keys)
        if dsl.transitions[(state, event)] != bp.transitions[(state, event)]
    )
    if missing_transitions or extra_transitions or target_mismatches:
        findings.append({
            "code": "LFC-BIJ-005",
            "detail": (
                f"transition mismatch: missing={missing_transitions} "
                f"extra={extra_transitions} targets={target_mismatches}"
            ),
        })

    reject_collisions = _pair_list(dsl.explicit_rejects & bp_keys)
    if reject_collisions:
        findings.append({
            "code": "LFC-BIJ-006",
            "detail": f"explicit DSL REJECT allowed by blueprint: {reject_collisions}",
        })

    dsl_rej = dsl.rejection_matrix
    bp_rej = bp.rejection_matrix
    missing_rejects = _pair_list(dsl_rej - bp_rej)
    extra_rejects = _pair_list(bp_rej - dsl_rej)
    if missing_rejects or extra_rejects:
        findings.append({
            "code": "LFC-BIJ-007",
            "detail": f"rejection matrix mismatch: missing={missing_rejects} extra={extra_rejects}",
        })

    if bp.non_fail_closed:
        findings.append({
            "code": "LFC-BIJ-008",
            "detail": f"blueprint transitions missing failClosed=true: {_pair_list(set(bp.non_fail_closed))}",
        })

    return {
        "schema": BIJECTION_SCHEMA,
        "ok": not findings,
        "lifecycle": dsl.identifier,
        "blueprintId": bp.identifier,
        "initialMatch": initial_match,
        "terminalMatch": terminal_match,
        "stateDiff": {"missingInBlueprint": missing_states, "extraInBlueprint": extra_states},
        "eventDiff": {"missingInBlueprint": missing_events, "extraInBlueprint": extra_events},
        "transitionDiff": {
            "missingInBlueprint": missing_transitions,
            "extraInBlueprint": extra_transitions,
            "targetMismatches": target_mismatches,
        },
        "rejectionMatrixDiff": {
            "missingInBlueprint": missing_rejects,
            "extraInBlueprint": extra_rejects,
            "dslExplicitRejectsAllowed": reject_collisions,
        },
        "findings": findings,
    }


def check_bijection_files(
    profile_path: Path,
    lifecycle_name: str,
    blueprint_path: Path,
) -> dict[str, Any]:
    """Read and validate both pinned files safely before checking bijection."""
    profile_text = read_regular_bytes(profile_path).decode("utf-8")
    report = validate_text(
        profile_text,
        source=str(profile_path),
        catalog=embedded_catalog(),
    )
    if not report.valid:
        raise ValueError(f"lifecycle profile invalid: {report.diagnostics[0].code}")
    matches = [model for model in report.lifecycles if model.name == lifecycle_name]
    if len(matches) != 1:
        raise ValueError(f"lifecycle {lifecycle_name!r} not uniquely found in {profile_path}")
    blueprint = _strict_json_object(read_regular_bytes(blueprint_path))
    return check_bijection(matches[0], blueprint)
