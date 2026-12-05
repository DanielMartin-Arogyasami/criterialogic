"""Which atoms of the ClinicalTrials.gov pool the v3 designs compose over, and why.

The pattern extractor in :mod:`criterialogic.data.loaders.ctgov` keeps whatever noun
phrase its regular expressions capture. In the committed snapshot that includes pieces
of sentences rather than clinical concepts: "well", "following agents", "by a
board-certified dermatologist". A reviewer reading a generated item sees those pieces
verbatim, so the v3 designs leave them out.

The exclusions are an explicit, reviewed list rather than a heuristic, for two reasons.
The pool is a fixed, dated snapshot, so every entity text in it can be read once and
decided; and a heuristic broad enough to catch "it as soc" also removes good concepts
such as "at least one cardiovascular risk factor". :func:`looks_like_fragment` is kept
only as a tripwire: if the pool is ever rebuilt, a test lists any new text that looks
like a fragment and is not yet decided, so nothing slips in unread.

The released v0.2/v0.3 item sets were generated from the unfiltered pool and are left
exactly as they were; only the v3 generators apply this filter.
"""
from __future__ import annotations

import hashlib
import json
import re

from criterialogic.data.atom_pool import AtomPool
from criterialogic.schema.logical_form import Atom

#: Bump when either list changes. Recorded on every v3 item.
FILTER_VERSION = "1"

#: Pieces of sentences left by the extractor. None names a clinical concept on its own.
FRAGMENTS: frozenset[str] = frozenset({
    "affect blood glucose levels",
    "and/or physical examination",
    "antibiotic three months",
    "as hepatocellular carcinoma without metastasis",
    "as isolated diabetic nephropathy",
    "by a board-certified dermatologist",
    "by a board-certified rheumatologist",
    "by a preoperative electrocardiogram",
    "by ct/mri",
    "by the treating ophthalmologist",
    "by transrectal ultrasonography",
    "cane does not exclude the participant",
    "cardiovascular",
    "cause significant weight gain",
    "duloxetine defined as any use",
    "following",
    "following agents",
    "following conditions will be excluded",
    "following therapies",
    "for more than 2 years",
    "in the institutional electronic health record",
    "it as soc",
    "no more than 2 years",
    "on hysterosalpingography",
    "se in the 3 months",
    "severe malaria according",
    "significantly affect sexual function",
    "suspected",
    "verbally by the patient",
    "well",
})

#: Grammatical, but too generic to be judged against a patient record as a condition.
TOO_GENERIC: frozenset[str] = frozenset({
    "behaviors",
    "conditions",
    "drugs",
    "medication",
    "treatment",
    "treatments",
})

#: Every text in the committed pool that was read and kept. Together with the two lists
#: above this covers the whole pool, which is what the tripwire test checks.
REVIEWED_AND_KEPT_NOTE = (
    "All 369 distinct entity texts in data/ctgov_atom_pool.json (snapshot of 2026-08-29) "
    "were read; the 36 in FRAGMENTS and TOO_GENERIC are excluded, the rest are kept."
)

_LEADING_FUNCTION_WORD = re.compile(
    r"^(and/or|as|by|following|for|in|it|of|on|than|that|to|verbally|well|which|who|with)\b",
    re.IGNORECASE,
)
_TRAILING_FUNCTION_WORD = re.compile(r"\b(according|and|by|for|of|or|the|to|with)$", re.IGNORECASE)


def excluded_reason(text: str) -> str | None:
    """'fragment', 'too_generic', or None if the text is kept."""
    t = text.strip().lower()
    if t in FRAGMENTS:
        return "fragment"
    if t in TOO_GENERIC:
        return "too_generic"
    return None


def looks_like_fragment(text: str) -> bool:
    """Tripwire heuristic for texts nobody has decided on yet. Not used to filter."""
    t = text.strip()
    return bool(_LEADING_FUNCTION_WORD.search(t) or _TRAILING_FUNCTION_WORD.search(t))


def filtered_atoms(pool: AtomPool) -> tuple[list[Atom], list[dict]]:
    """The pool's atoms minus the excluded texts, in pool order, plus what was removed."""
    kept: list[Atom] = []
    removed: list[dict] = []
    for entry in pool.entries:
        reason = excluded_reason(entry.atom.entity.text)
        if reason is None:
            kept.append(entry.atom)
        else:
            removed.append({"text": entry.atom.entity.text, "reason": reason, "nct_id": entry.nct_id})
    return kept, removed


def atom_set_digest(atoms: list[Atom]) -> str:
    """SHA-256 of the atoms' canonical JSON.

    Unlike ``AtomPool.sha256``, which hashes the pool file's bytes, this does not change
    when a Windows checkout converts the file to CRLF line endings, so an item set built
    on any platform carries the same digest.
    """
    blob = json.dumps([a.model_dump(mode="json") for a in atoms], sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
