"""The v3 atom filter: an explicit, reviewed list, checked against the committed pool."""
import json

from criterialogic.data.atom_filters import (
    FRAGMENTS,
    TOO_GENERIC,
    atom_set_digest,
    excluded_reason,
    filtered_atoms,
    looks_like_fragment,
)
from criterialogic.data.atom_pool import load_pool
from criterialogic.schema.logical_form import Atom

#: Texts the tripwire heuristic flags that were read and kept. Empty for the committed pool.
FLAGGED_BUT_KEPT: set[str] = set()


def test_every_listed_text_is_in_the_pool():
    texts = {e.atom.entity.text for e in load_pool().entries}
    assert not (FRAGMENTS | TOO_GENERIC) - texts, "a listed exclusion no longer exists in the pool"


def test_no_undecided_text_looks_like_a_fragment():
    """If the pool is rebuilt, any new fragment-like text must be decided before use."""
    texts = {e.atom.entity.text for e in load_pool().entries}
    undecided = sorted(t for t in texts if looks_like_fragment(t)
                       and excluded_reason(t) is None and t not in FLAGGED_BUT_KEPT)
    assert not undecided, f"decide these in criterialogic/data/atom_filters.py: {undecided}"


def test_filter_removes_exactly_the_listed_texts():
    pool = load_pool()
    kept, removed = filtered_atoms(pool)
    assert len(kept) + len(removed) == len(pool)
    assert {r["text"] for r in removed} == FRAGMENTS | TOO_GENERIC
    assert len({a.entity.text for a in kept}) == 333
    assert excluded_reason("well") == "fragment" and excluded_reason("Treatment") == "too_generic"
    assert excluded_reason("at least one cardiovascular risk factor") is None


def test_atom_set_digest_does_not_depend_on_file_bytes():
    kept, _ = filtered_atoms(load_pool())
    round_tripped = [Atom.model_validate(json.loads(a.model_dump_json())) for a in kept]
    assert atom_set_digest(kept) == atom_set_digest(round_tripped)
    assert atom_set_digest(kept) != atom_set_digest(kept[1:])
