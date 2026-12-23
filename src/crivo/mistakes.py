"""Finds mistakes with rules a teacher can read and extend (rules/pt.yaml). Works offline, without a language model."""
import re
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

RULES = Path(__file__).parent / "rules"


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    kind: str                    # what the student would call it: crase, vírgula, concordância...
    criterion: str = "c1"        # formal writing, unless the rule says otherwise
    pattern: str
    why: str
    ask: str
    fix: str | None = None
    fix_map: dict[str, str] = {}
    wrong: list[str]
    right: list[str]
    known_miss: str | None = None   # a `right` example the rule wrongly flags, kept visible instead of hidden


class Mistake(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rule: str
    kind: str
    criterion: str
    start: int                   # character positions in the text, so the interface can mark the passage
    end: int
    passage: str
    why: str
    ask: str
    fix: str | None


@lru_cache
def load_rules(language: str) -> tuple[tuple[Rule, re.Pattern], ...]:
    raw = yaml.safe_load((RULES / f"{language}.yaml").read_text(encoding="utf-8"))
    rules = [Rule.model_validate(item) for item in raw]
    if len({r.id for r in rules}) != len(rules):
        raise ValueError("rule ids must be unique")
    return tuple((r, re.compile(r.pattern, re.IGNORECASE | re.MULTILINE)) for r in rules)


def _fix(rule: Rule, match: re.Match) -> str | None:
    if rule.fix is None:
        return None
    groups = [g or "" for g in match.groups()]
    groups = [rule.fix_map.get(g.lower(), g) for g in groups]
    fixed = rule.fix.format(match.group(0), *groups)
    return fixed[:1].upper() + fixed[1:] if match.group(0)[:1].isupper() else fixed


_QUOTED = re.compile(r'“[^”\n]{1,400}”|"[^"\n]{1,400}"|«[^»\n]{1,400}»')


def find_mistakes(text: str, language: str = "pt") -> list[Mistake]:
    """Passages inside quotation marks belong to someone else and are skipped."""
    quoted = [m.span() for m in _QUOTED.finditer(text)]
    found = [Mistake(rule=r.id, kind=r.kind, criterion=r.criterion, start=m.start(), end=m.end(), passage=m.group(0),
                     why=r.why, ask=r.ask, fix=_fix(r, m))
             for r, pattern in load_rules(language) for m in pattern.finditer(text)
             if not any(a <= m.start() and m.end() <= b for a, b in quoted)]
    return sorted(found, key=lambda x: (x.start, -x.end))
