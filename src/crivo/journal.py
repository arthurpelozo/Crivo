"""The student's drafts and the mistakes found in them, in one SQLite file on the student's computer. Nothing is sent anywhere.

Drafts with the same task are versions of one essay. A habit is a mistake seen in different essays, so rewriting the same essay
five times does not turn one mistake into a habit.
"""
import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .mistakes import Mistake

_SCHEMA = """
create table if not exists drafts (id integer primary key, written_at text not null, task text not null, body text not null, words integer not null);
create table if not exists mistakes (draft integer not null references drafts(id) on delete cascade, rule text not null, kind text not null, passage text not null, sentence text not null);
"""


class Journal:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._open() as db:
            db.executescript(_SCHEMA)

    def _open(self):
        db = sqlite3.connect(self.path)
        db.execute("pragma foreign_keys = on")
        db.row_factory = sqlite3.Row
        return closing(db)

    def add(self, task: str, text: str, words: int, mistakes: list[Mistake]) -> int:
        """Saving the same text twice in a row does not count it twice."""
        if not task.strip():
            raise ValueError("a draft needs its task: it is what tells one essay from another")
        with self._open() as db, db:
            last = db.execute("select id, task, body from drafts order by id desc limit 1").fetchone()
            if last and (last["task"], last["body"]) == (task, text):
                return last["id"]
            draft = db.execute("insert into drafts (written_at, task, body, words) values (?, ?, ?, ?)",
                               (datetime.now(timezone.utc).isoformat(timespec="seconds"), task, text, words)).lastrowid
            db.executemany("insert into mistakes values (?, ?, ?, ?, ?)", [(draft, m.rule, m.kind, plain(m.passage), sentence_around(text, m.start, m.end)) for m in mistakes])
            return draft

    def drafts(self) -> list[dict]:
        with self._open() as db:
            rows = db.execute("select d.id, d.written_at, d.task, d.words, "
                              "(select json_group_array(kind) from mistakes where draft = d.id) kinds from drafts d order by d.id")
            return [{**dict(r), "kinds": json.loads(r["kinds"])} for r in rows]

    def body(self, draft: int) -> str:
        with self._open() as db:
            row = db.execute("select body from drafts where id = ?", (draft,)).fetchone()
        if row is None:
            raise KeyError(draft)
        return row["body"]

    def returning(self, draft: int, last: int) -> dict[str, int]:
        """Rules broken in other essays, among the `last` ones started before this draft: {rule: number of essays}."""
        with self._open() as db:
            rows = db.execute("""with others as (select task from drafts where id < :d and task <> (select task from drafts where id = :d)
                                                 group by task order by max(id) desc limit :n)
                                 select m.rule, count(distinct d.task) n from mistakes m join drafts d on d.id = m.draft
                                 where d.id < :d and d.task in (select task from others) group by m.rule""", {"d": draft, "n": last})
            return {r["rule"]: r["n"] for r in rows}

    def since_last_version(self, draft: int) -> dict[str, int] | None:
        """What changed from the previous version of the same essay: mistakes solved, still there, and new. None for a first version."""
        with self._open() as db:
            before = db.execute("select max(id) from drafts where id < ? and task = (select task from drafts where id = ?)", (draft, draft)).fetchone()[0]
            if before is None:
                return None
            old, new = (Counter((r["rule"], r["passage"]) for r in db.execute("select rule, passage from mistakes where draft = ?", (d,))) for d in (before, draft))
        return {"solved": (old - new).total(), "still": (old & new).total(), "new": (new - old).total()}

    def sentences(self, rule: str, limit: int) -> list[str]:
        """The student's own sentences where this rule was broken, newest first."""
        with self._open() as db:
            return [r["sentence"] for r in db.execute("select sentence, max(draft) d from mistakes where rule = ? group by sentence order by d desc limit ?", (rule, limit))]

    def erase(self) -> None:
        with self._open() as db:
            with db:
                db.execute("delete from drafts")
            db.execute("vacuum")              # the text leaves the file, not only the table


def plain(passage: str) -> str:
    return " ".join(passage.split()).strip(" ,;.").casefold()


def sentence_around(text: str, start: int, end: int) -> str:
    left = max(text.rfind(c, 0, start) for c in ".!?\n") + 1
    ends = [i for i in (text.find(c, end) for c in ".!?\n") if i != -1]
    right = min(ends) + 1 if ends else len(text)
    return " ".join(text[left:right].split())
