"""crivo tutor: the interface, served to one student on their own computer. Python's standard library only.

Without a language model the tutor works offline. With one (CRIVO_PROVIDER, CRIVO_MODEL, CRIVO_RUNS), the draft is sent to that provider,
and the points reach the interface only if this exact grader has a record of passing the comparison with people.
"""
import json
import os
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .grading import RubricGrader
from .journal import Journal
from .providers import AnthropicProvider, OpenAIProvider
from .rubric import load_rubric
from .trust import find_record
from .tutor import check_rewrite, exercises, review

HERE = Path(__file__).parent
WEB = HERE / "web"
RUBRIC = HERE / "rubrics/enem.yaml"
FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/fonts/literata.woff2": ("fonts/literata.woff2", "font/woff2"),
         "/fonts/literata-italic.woff2": ("fonts/literata-italic.woff2", "font/woff2"), "/fonts/atkinson.woff2": ("fonts/atkinson.woff2", "font/woff2")}
LARGEST = 200_000        # bytes in a request


def grader_from(env) -> RubricGrader | None:
    """Either all three variables are set or none is. A half-configured model stops the program instead of being ignored."""
    given = {k: env.get(k) for k in ("CRIVO_PROVIDER", "CRIVO_MODEL", "CRIVO_RUNS")}
    if not any(given.values()):
        return None
    missing = [k for k, v in given.items() if not v]
    if missing:
        raise SystemExit(f"to use a language model, set also: {', '.join(missing)}")
    makers = {"openai": OpenAIProvider, "anthropic": lambda model: AnthropicProvider(model, max_tokens=4000)}
    if given["CRIVO_PROVIDER"] not in makers:
        raise SystemExit(f"CRIVO_PROVIDER must be one of {sorted(makers)}")
    return RubricGrader(makers[given["CRIVO_PROVIDER"]](given["CRIVO_MODEL"]), load_rubric(RUBRIC), int(given["CRIVO_RUNS"]))


@dataclass
class Tutor:
    journal: Journal
    grader: RubricGrader | None

    def __post_init__(self):
        g = self.grader
        self.record = find_record(g.provider.name, g.provider.model, g.runs, g.rubric) if g else None

    def state(self, _) -> dict:
        g = self.grader
        model = None if g is None else {"provider": g.provider.name, "model": g.provider.model, "comparable": bool(self.record and self.record.passed), "tested": self.record is not None}
        return {"model": model, "drafts": self.journal.drafts(), "exercises": [e.model_dump() for e in exercises(self.journal, 6)]}

    def review(self, sent) -> dict:
        grade = self.grader.grade(sent["task"], sent["text"]) if self.grader and sent["use_model"] else None
        done = review(sent["task"], sent["text"], self.journal, grade, self.grader.rubric if grade else None).model_dump()
        done["grade"] = None
        if grade is not None:
            shown = self.record is not None and self.record.passed and not grade.needs_person
            done["grade"] = {"shown": shown, "needs_person": grade.needs_person,
                             "points": {c.criterion: c.points for c in grade.criteria} if shown else None, "total": grade.total if shown else None}
        return done

    def practice(self, sent) -> dict:
        solved, message = check_rewrite(sent["rule"], sent["before"], sent["after"])
        return {"solved": solved, "message": message}

    def draft(self, sent) -> dict:
        return {"body": self.journal.body(sent["id"])}

    def erase(self, _) -> dict:
        self.journal.erase()
        return {}


def handler(tutor: Tutor, port: int):
    actions = {f"/api/{name}": getattr(tutor, name) for name in ("state", "review", "practice", "draft", "erase")}
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, kind, body: bytes):
            self.send_response(status)
            for name, value in {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'"}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status, value):
            self._send(status, "application/json; charset=utf-8", json.dumps(value, ensure_ascii=False).encode())

        def _local(self) -> bool:
            """Other websites open in the same browser must not reach the student's drafts."""
            if self.headers.get("Host") in hosts:
                return True
            self._json(HTTPStatus.FORBIDDEN, {"error": "only this computer can open the tutor"})
            return False

        def do_GET(self):
            if not self._local():
                return
            if self.path not in FILES:
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            name, kind = FILES[self.path]
            self._send(HTTPStatus.OK, kind, (WEB / name).read_bytes())

        def do_POST(self):
            if not self._local():
                return
            size = int(self.headers.get("Content-Length", 0))
            if self.path not in actions:
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            if self.headers.get("Content-Type") != "application/json" or not 0 < size <= LARGEST:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "send JSON, up to 200 kB"})
            sent = json.loads(self.rfile.read(size))
            try:
                answer = actions[self.path](sent)
            except (ValueError, KeyError) as problem:        # a blank text or an unknown draft; anything else is a bug and shows in the terminal
                return self._json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": str(problem)})
            except Exception as problem:
                self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"{type(problem).__name__}: {problem}"})
                raise
            self._json(HTTPStatus.OK, answer)

        def log_message(self, *_):
            pass

    return Handler


def make_server(tutor: Tutor, port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), BaseHTTPRequestHandler)
    server.RequestHandlerClass = handler(tutor, server.server_address[1])
    return server


def run(port: int, journal: Path):
    server = make_server(Tutor(Journal(journal), grader_from(os.environ)), port)
    print(f"Crivo: http://127.0.0.1:{server.server_address[1]}  (Ctrl+C para sair)\nSeus rascunhos ficam em {journal}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
