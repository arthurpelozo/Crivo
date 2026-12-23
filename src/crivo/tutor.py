"""Turns what was found in a draft into advice for one student: one thing to change first, the rest for later, and practice with their own sentences.

The tutor asks before it corrects. Corrections travel in the answer only so that the interface can show them when the student asks.
"""
from collections import Counter

from pydantic import BaseModel, ConfigDict

from .grading import Grade
from .journal import Journal
from .mistakes import Mistake, find_mistakes, load_rules
from .rubric import Rubric
from .structure import Structure, describe

LOOK_BACK = 5            # essays
LONG_SENTENCE = 45       # words
SAME_CONNECTIVE = 3      # times
SHORT_DRAFT = 80         # words: too little to say anything about structure

_MISSING = {
    "agent": ("quem vai agir", "Quem, exatamente, vai fazer isso? Um ministério, a escola, a prefeitura?"),
    "action": ("o que será feito", "O que essa pessoa ou órgão vai fazer, na prática?"),
    "means": ("por que meio", "Como isso vai acontecer? Complete: por meio de..."),
    "effect": ("com que efeito", "Para quê? Complete: a fim de..."),
}


class Advice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    about: str                               # rubric criterion
    title: str
    why: str
    ask: str
    passages: list[tuple[int, int]] = []
    returning: int = 0                       # in how many of the student's recent essays the same mistake appeared
    source: str                              # "rule", "structure" or "model"


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    draft: int
    first: Advice | None
    later: list[Advice]
    mistakes: list[Mistake]
    structure: Structure
    changes: dict[str, int] | None           # since the previous version of the same essay


def _from_structure(text: str, s: Structure) -> list[Advice]:
    out = []
    if s.words < SHORT_DRAFT:
        return [Advice(about="c2", title="Continue escrevendo", source="structure", why=f"O rascunho tem {s.words} palavras. Ainda é cedo para avaliar a estrutura.",
                       ask="Qual é a sua tese? Escreva em uma frase o que você quer que o leitor aceite.")]
    if s.paragraphs < 3:
        out.append(Advice(about="c2", title="Separe o texto em parágrafos", source="structure",
                          why="Introdução, desenvolvimento e conclusão fazem trabalhos diferentes, e o parágrafo mostra ao leitor onde cada um começa.",
                          ask="Onde você passa de uma ideia para outra?"))
    missing = [k for k, found in s.proposal.items() if not found]
    if len(missing) == len(s.proposal):
        out.append(Advice(about="c5", title="Falta a proposta de intervenção", source="structure",
                          why="Não encontrei, nos dois últimos parágrafos, quem age, o que faz, por que meio e com que efeito.",
                          ask="Quem poderia mudar esse problema amanhã, e fazendo o quê?"))
    elif missing:
        out.append(Advice(about="c5", title="Complete a proposta: " + ", ".join(_MISSING[k][0] for k in missing), source="structure",
                          why="A proposta fica completa quando o leitor sabe quem age, o que faz, por que meio, com que efeito e com algum detalhe.",
                          ask=" ".join(_MISSING[k][1] for k in missing)))
    if s.longest_sentence_words > LONG_SENTENCE:
        out.append(Advice(about="c1", title=f"Uma frase com {s.longest_sentence_words} palavras", source="structure", passages=[s.longest_sentence],
                          why="Em frase muito longa, o leitor perde o sujeito no caminho, e a pontuação fica mais difícil de acertar.",
                          ask="Quantas ideias há nessa frase? Daria um ponto final entre elas?"))
    for word, n in s.connectives.items():
        if n >= SAME_CONNECTIVE and word not in ("mas", "como", "porque", "pois"):
            out.append(Advice(about="c4", title=f"“{word.capitalize()}” aparece {n} vezes", source="structure",
                              why="Repetir o mesmo conectivo sugere que as ideias se ligam sempre do mesmo jeito.",
                              ask="Em cada caso, a relação é de soma, de contraste, de causa ou de conclusão?"))
    return out


def _from_mistakes(mistakes: list[Mistake], returning: dict[str, int]) -> list[Advice]:
    by_rule: dict[str, list[Mistake]] = {}
    for m in mistakes:
        by_rule.setdefault(m.rule, []).append(m)
    order = sorted(by_rule.values(), key=lambda g: (-returning.get(g[0].rule, 0), -len(g), g[0].start))
    return [Advice(about=g[0].criterion, title=f"{g[0].kind.capitalize()}: “{' '.join(g[0].passage.split()).strip(' ,')}”" + (f" e mais {len(g) - 1}" if len(g) > 1 else ""),
                   why=g[0].why, ask=g[0].ask, passages=[(m.start, m.end) for m in g], returning=returning.get(g[0].rule, 0), source="rule") for g in order]


def _from_grade(grade: Grade, rubric: Rubric, text: str) -> list[Advice]:
    """The criteria with the most to gain, in the model's words. Anything that needs a person is left out."""
    if grade.review:
        return []
    room = lambda c: rubric.criterion(c.criterion).points[-1] - c.points
    out = []
    for c in sorted((c for c in grade.criteria if not c.review and room(c) > 0), key=lambda c: -room(c)):
        places = [(i, i + len(q)) for q in c.evidence if (i := text.find(q)) >= 0]
        out.append(Advice(about=c.criterion, title=rubric.criterion(c.criterion).name, why=c.rationale, ask=c.next_step, passages=places, source="model"))
    return out


def review(task: str, text: str, journal: Journal, grade: Grade | None = None, rubric: Rubric | None = None) -> Review:
    """Order of the advice: what the text as a whole lacks, then mistakes that keep coming back, then the rest."""
    mistakes, shape = find_mistakes(text), describe(text)
    draft = journal.add(task, text, shape.words, mistakes)
    structure = _from_structure(text, shape)
    rules = _from_mistakes(mistakes, journal.returning(draft, last=LOOK_BACK))
    model = _from_grade(grade, rubric, text) if grade is not None else []
    whole = [a for a in structure if a.about in ("c2", "c5")]
    advice = whole[:1] + model + [a for a in rules if a.returning] + whole[1:] + [a for a in rules if not a.returning] + [a for a in structure if a not in whole]
    return Review(draft=draft, first=advice[0] if advice else None, later=advice[1:], mistakes=mistakes, structure=shape,
                  changes=journal.since_last_version(draft))


class Exercise(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rule: str
    kind: str
    sentence: str        # written by the student, or the rule's own example when there is none
    own: bool
    why: str
    ask: str


def exercises(journal: Journal, count: int) -> list[Exercise]:
    """Practice with the sentences the student got wrong, starting with the rule broken most often."""
    rules = {r.id: r for r, _ in load_rules("pt")}
    broken = Counter()
    for r in rules:
        broken[r] = len(journal.sentences(r, 50))
    out = []
    for depth in range(count):                                   # one sentence per rule before the second of any rule
        for rule, n in broken.most_common():
            if n > depth and len(out) < count:
                r = rules[rule]
                out.append(Exercise(rule=rule, kind=r.kind, sentence=journal.sentences(rule, 50)[depth], own=True, why=r.why, ask=r.ask))
    return out


def check_rewrite(rule: str, before: str, after: str) -> tuple[bool, str]:
    """Is the mistake gone, and is it still the same sentence?"""
    if rule not in {r.id for r, _ in load_rules("pt")}:
        raise KeyError(rule)
    words = lambda s: {w.strip(".,;:!?\"“”").casefold() for w in s.split()} - {""}
    if len(words(before) & words(after)) < len(words(before)) / 3:
        return False, "Reescreva a mesma frase, mudando só o que for preciso."
    if any(m.rule == rule for m in find_mistakes(after)):
        return False, "O mesmo ponto continua na frase. Releia a pergunta."
    return True, "Resolvido."
