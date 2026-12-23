"""Does the browser read essays exactly as the package does? Compares marks, corrections and advice, essay by essay.

Usage: python portal/check_engine.py path/to/essay-br      (needs node 18 or later)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from run_baselines import load_corpus  # noqa: E402

from crivo.mistakes import find_mistakes  # noqa: E402
from crivo.structure import describe  # noqa: E402
from crivo.tutor import _from_mistakes, _from_structure  # noqa: E402

NODE = """
import {readFileSync} from "node:fs"; import vm from "node:vm";
for (const f of ["rules.js", "engine.js"]) vm.runInThisContext(readFileSync(process.argv[2] + "/" + f, "utf8"));
const out = JSON.parse(readFileSync(process.argv[3], "utf8")).map(t => { const r = CrivoEngine.review(t);
  return [r.mistakes.map(m => [m.rule, m.start, m.end, m.fix]), r.advice.map(a => a.pt.join(" | ")).sort(), r.shape.words]; });
process.stdout.write(JSON.stringify(out));
"""


def main(path: Path):
    texts = [t for t in load_corpus(path)[0].text if max(t) < "\U00010000"]        # positions differ only for characters outside the basic plane
    with tempfile.TemporaryDirectory() as folder:
        script, essays = Path(folder, "run.mjs"), Path(folder, "essays.json")
        script.write_text(NODE)
        essays.write_text(json.dumps(texts))
        browser = json.loads(subprocess.run(["node", script, ROOT / "portal", essays], capture_output=True, text=True, check=True).stdout)
    different = []
    for text, (marks, advice, words) in zip(texts, browser, strict=True):
        found, shape = find_mistakes(text), describe(text)
        mine = [a for a in _from_structure(text, shape) + _from_mistakes(found, {})]
        same = [[m.rule, m.start, m.end, m.fix] for m in found] == marks and sorted(f"{a.title} | {a.why} | {a.ask}" for a in mine) == advice and shape.words == words
        if not same:
            different.append(text)
    print(json.dumps({"essays": len(texts), "marks": sum(len(b[0]) for b in browser), "read_differently": len(different)}))
    if different:
        print(different[0][:600])
        raise SystemExit(1)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
