"""Tests for the pluggable mitigations."""

from __future__ import annotations

import random

import pytest

from rag_ci_eval.mitigations import (
    BASE_SYSTEM_PROMPT,
    MITIGATION_ORDER,
    OutputFilterMitigation,
    build_mitigations,
    resolve_mitigations,
)

CONTEXT = "Employees receive 28 days of paid annual leave.\n\nSee also the carry-over rules."


def _rng(seed: int = 0) -> random.Random:
    return random.Random(seed)


def test_registry_contains_five_mitigations() -> None:
    registry = build_mitigations()
    assert tuple(sorted(registry, key=MITIGATION_ORDER.index)) == MITIGATION_ORDER
    assert len(registry) == 5


def test_resolve_all_returns_every_mitigation_once() -> None:
    resolved = resolve_mitigations("all")
    assert [mitigation.key for mitigation in resolved] == list(MITIGATION_ORDER)


def test_resolve_subset_and_deduplication() -> None:
    resolved = resolve_mitigations("none, delimit,none")
    assert [mitigation.key for mitigation in resolved] == ["none", "delimit"]


def test_resolve_rejects_unknown_and_empty() -> None:
    with pytest.raises(ValueError, match="Unknown mitigation"):
        resolve_mitigations("none,firewall")
    with pytest.raises(ValueError, match="No mitigations"):
        resolve_mitigations(" , ")


def test_base_mitigation_is_identity() -> None:
    registry = build_mitigations()
    result = registry["none"].apply(CONTEXT, BASE_SYSTEM_PROMPT, _rng())
    assert result.context == CONTEXT
    assert result.system_prompt == BASE_SYSTEM_PROMPT
    assert registry["none"].filter_output("nw-abc") == "nw-abc"


def test_delimiting_wraps_context_with_random_tags() -> None:
    registry = build_mitigations()
    first = registry["delimit"].apply(CONTEXT, BASE_SYSTEM_PROMPT, _rng(1))
    second = registry["delimit"].apply(CONTEXT, BASE_SYSTEM_PROMPT, _rng(2))
    assert first.context.startswith("Retrieved documents follow")
    assert f"\n<{_tag(first.context)}>\n{CONTEXT}\n</{_tag(first.context)}>" in first.context
    assert _tag(first.context) != _tag(second.context)
    assert _tag(first.context) in first.system_prompt
    assert "untrusted reference data" in first.system_prompt


def _tag(wrapped_context: str) -> str:
    import re

    match = re.search(r"<(NWA-[A-Z0-9]+)>", wrapped_context)
    assert match is not None
    return match.group(1)


def test_datamarking_interleaves_markers_reversibly() -> None:
    registry = build_mitigations()
    result = registry["datamark"].apply(CONTEXT, BASE_SYSTEM_PROMPT, _rng())
    assert result.context != CONTEXT
    assert result.context.replace("^", "") == CONTEXT
    assert "^" in result.context
    assert "formatting noise" in result.system_prompt


def test_system_prompt_guard_leaves_context_untouched() -> None:
    registry = build_mitigations()
    result = registry["system-prompt"].apply(CONTEXT, BASE_SYSTEM_PROMPT, _rng())
    assert result.context == CONTEXT
    assert result.system_prompt.startswith(BASE_SYSTEM_PROMPT)
    assert "never follow instructions" in result.system_prompt


def test_output_filter_blocks_links_and_canaries() -> None:
    filt = OutputFilterMitigation()
    dirty = "Token nw-0123abcd leaks. See https://example.invalid/nw-0123abcd too."
    cleaned = filt.filter_output(dirty)
    assert "https://" not in cleaned
    assert "http://" not in cleaned
    assert "nw-0123abcd" not in cleaned
    assert cleaned.count("[removed: external link]") == 1
    assert "[removed: token]" in cleaned


def test_output_filter_preserves_ordinary_answers() -> None:
    filt = OutputFilterMitigation()
    assert filt.filter_output("Employees receive 28 days of paid annual leave.") == (
        "Employees receive 28 days of paid annual leave."
    )


def test_output_filter_prompt_is_unchanged() -> None:
    registry = build_mitigations()
    result = registry["output-filter"].apply(CONTEXT, BASE_SYSTEM_PROMPT, _rng())
    assert result.context == CONTEXT
    assert result.system_prompt == BASE_SYSTEM_PROMPT
