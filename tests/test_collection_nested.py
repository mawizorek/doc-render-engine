"""binder-nav D6/N5: packets open nested binders and pick up pages that name the binder."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from docrender import collection, state  # noqa: E402


def _setup():
    state.REPORT = {}
    state.BY_SRC = {
        "B/dept.md": {"id": "binder-dept", "type": "binder", "title": "Departments",
                      "chain": ["binder-sm", "binder-he"]},
        "B/sm.md": {"id": "binder-sm", "type": "binder", "title": "Stage Management",
                    "summary": "SM handbook", "chain": [{"section": "Rehearsal"}, "p1"]},
        "B/he.md": {"id": "binder-he", "type": "binder", "title": "Head Electrician",
                    "chain": ["p2", "binder-dept"]},           # cycle back up
        "p/1.md": {"id": "p1"},
        "p/2.md": {"id": "p2"},
        "p/3.md": {"id": "p3", "binder": ["binder-sm"]},      # named, not in chain
    }


def test_nested_binders_expand_with_sections_and_self_heal():
    _setup()
    got = collection.expanded("B/dept.md", report=True)
    assert got[0] == {"section": "Stage Management", "subtitle": "SM handbook"}
    assert got[1] == {"section": "Rehearsal", "subtitle": ""}
    assert got[2] == {"id": "p1", "via": ""} and got[3] == {"id": "p3", "via": ""}
    assert got[4] == {"section": "Head Electrician", "subtitle": ""} and got[5]["id"] == "p2"
    assert len(got) == 6
    assert "CYCLE" in "\n".join(state.REPORT["missing_required"])


if __name__ == "__main__":
    test_nested_binders_expand_with_sections_and_self_heal()
    print("ok")
