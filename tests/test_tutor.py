"""Rules, structure, journal and advice."""
import pytest

from crivo.journal import Journal
from crivo.mistakes import find_mistakes, load_rules
from crivo.structure import describe
from crivo.tutor import check_rewrite, exercises, review

RULES = [r for r, _ in load_rules("pt")]
hits = lambda rule, text: [m for m in find_mistakes(text) if m.rule == rule.id]


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r.id)
def test_rule_examples(rule):
    for text in rule.wrong:
        found = hits(rule, text)
        assert found, text
        if found[0].fix:                                     # the correction removes the mistake it corrects
            fixed = text[:found[0].start] + found[0].fix + text[found[0].end:]
            assert len(hits(rule, fixed)) < len(found), fixed
    for text in rule.right:
        assert bool(hits(rule, text)) == (text == rule.known_miss), text


def test_positions_point_at_the_passage_and_quotations_are_left_alone():
    text = 'Portanto é preciso agir.\nO poeta disse: "a gente quer paz".'
    assert [(m.rule, text[m.start:m.end]) for m in find_mistakes(text)] == [("virgula-conectivo", "Portanto ")]


def test_proposal_elements_come_from_the_ending():
    opening = "O problema é antigo.\nO Estado deve agir por meio de leis, a fim de mudar.\n"
    assert describe(opening).proposal_elements == 4
    assert describe(opening + "Nada mudou.\nFim do texto.").proposal_elements == 0


DRAFT = "Os jovens tem pressa. Portanto é preciso calma."


def test_versions_of_one_essay_are_not_a_habit(tmp_path):
    journal = Journal(tmp_path / "j.db")
    for extra in ("", " Um.", " Um. Dois."):
        last = review("tema A", DRAFT + extra, journal)
    assert all(a.returning == 0 for a in last.later)
    assert last.changes == {"solved": 0, "still": 2, "new": 0}
    other = review("tema B", DRAFT, journal)
    assert {a.returning for a in other.later} == {1} and other.changes is None


def test_changes_count_what_was_solved(tmp_path):
    journal = Journal(tmp_path / "j.db")
    review("tema", DRAFT, journal)
    assert review("tema", "Os jovens têm pressa. Portanto é preciso calma. A gente espera.", journal).changes == {"solved": 1, "still": 1, "new": 1}


def test_sending_the_same_text_twice_keeps_one_draft(tmp_path):
    journal = Journal(tmp_path / "j.db")
    assert review("tema", DRAFT, journal).draft == review("tema", DRAFT, journal).draft
    assert len(journal.drafts()) == 1


def test_a_draft_needs_text_and_task(tmp_path):
    journal = Journal(tmp_path / "j.db")
    with pytest.raises(ValueError):
        review("tema", "  \n ", journal)
    with pytest.raises(ValueError):
        review(" ", DRAFT, journal)


def test_practice_uses_the_students_sentences(tmp_path):
    journal = Journal(tmp_path / "j.db")
    review("tema", DRAFT, journal)
    done = exercises(journal, 6)
    assert {e.sentence for e in done} == {"Os jovens tem pressa.", "Portanto é preciso calma."}
    assert check_rewrite("tem-plural", "Os jovens tem pressa.", "Os jovens têm pressa.")[0]
    assert not check_rewrite("tem-plural", "Os jovens tem pressa.", "Os jovens tem muita pressa.")[0]
    assert not check_rewrite("tem-plural", "Os jovens tem pressa.", "Outra coisa.")[0]
    with pytest.raises(KeyError):
        check_rewrite("unknown", "a", "a")


def test_erase_removes_the_text_from_the_file(tmp_path):
    path = tmp_path / "j.db"
    journal = Journal(path)
    review("tema", "Os jovens tem um segredo guardado.", journal)
    assert b"segredo guardado" in path.read_bytes()
    journal.erase()
    assert journal.drafts() == [] and b"segredo guardado" not in path.read_bytes()
