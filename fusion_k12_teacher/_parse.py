# LLM JSON parsing — single implementation (E1).
#
# The 7 engines used to each carry a copy of _parse_json, already diverged into two
# implementations (split-based / regex-based); the CLAUDE.md note "intentional per-module
# isolation" masked the DRY violation and copy drift. Consolidated here into a single
# implementation imported by all engines, eliminating fix-here-forget-there.
#
# Implementation uses analytics' balanced-brace scan (most robust, not fooled by multiple
# objects across text boundaries), plus ```json``` fence extraction and bounded length protection.

from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

_MAX_PARSE_LEN = 200000
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)
# Backslash not starting a valid JSON escape (\" \\ \/ \b \f \n \r \t \uXXXX).
_INVALID_ESCAPE_RE = re.compile(r'\\(?!["\\/bfnrtu])')
# \f/\b immediately followed by a letter: LaTeX command fragment (\frac, \binom),
# not a formfeed/backspace escape — LLMs never emit real control characters there.
# \t needs 2+ following letters (\times, \triangle) so a legit tab before one letter
# ("a\tb") stays a tab.
_LATEX_ESCAPE_RE = re.compile(r'\\([bf])(?=[A-Za-z])')
_LATEX_T_RE = re.compile(r'\\t(?=[A-Za-z]{2})')


def _repair_invalid_escapes(candidate: str) -> str:
    # LLMs frequently emit LaTeX like \(\pi\) or \frac{1}{2} inside JSON strings with
    # single backslashes — invalid JSON escapes that make json.loads fail on otherwise
    # well-formed replies, or silently degrade (\frac loads as formfeed + "rac").
    # Double the backslash so json.loads keeps the LaTeX verbatim.
    out = _INVALID_ESCAPE_RE.sub(r"\\\\", candidate)
    out = _LATEX_ESCAPE_RE.sub(r"\\\\\1", out)
    return _LATEX_T_RE.sub(r"\\\\t", out)


# Balanced-brace scan, returns the first complete JSON object/array.
#     The greedy regex \{.*\} crosses object boundaries in multi-object text and grabs invalid
#     spans; this method slices precisely by brace depth.
def _extract_first_json(text: str) -> str:
    start = -1
    close_ch = ""
    depth = 0
    in_str = False
    escape = False
    for i, c in enumerate(text):
        if in_str:
            if escape:
                escape = False
            elif c == "\\":
                escape = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
            continue
        if c in "{[":
            if depth == 0:
                start = i
                close_ch = "}" if c == "{" else "]"
            depth += 1
        elif c in "}]":
            if depth > 0:
                depth -= 1
                if depth == 0 and start >= 0 and c == close_ch:
                    return text[start : i + 1]
    return ""


# Parse JSON returned by the LLM — tolerates None/empty/code fences/overlong input (ENG-5/6/7/20).
#
#     E1: single implementation, imported by all engines. Returns dict/list or None (parse failure).
def parse_json(text: Any) -> Any:
    if not isinstance(text, str) or not text.strip():
        return None
    if len(text) > _MAX_PARSE_LEN:
        logger.warning("LLM response too long (%d chars), truncating before parse", len(text))
        text = text[:_MAX_PARSE_LEN]
    text = text.strip()
    # Prefer the ```json``` code block, otherwise balanced-brace scan takes the first complete JSON
    match = _FENCE_RE.search(text)
    if match:
        candidate = match.group(1).strip()
    else:
        candidate = _extract_first_json(text)
    if not candidate:
        return None
    if "\\" in candidate:
        # Repaired-first: rescues LaTeX-laden replies; identical output when the
        # candidate has no suspicious escape sequences.
        for attempt in (_repair_invalid_escapes(candidate), candidate):
            try:
                return json.loads(attempt)
            except json.JSONDecodeError:
                continue
        return None
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None
