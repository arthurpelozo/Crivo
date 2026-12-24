# Crivo

A writing tutor for students, built to work with their teacher. It reads a draft, points at one thing to change first, asks a question before it gives an answer, and remembers which mistakes keep coming back. Comments about ideas, and every grade, belong to the teacher.

*Crivo* is Portuguese for a sieve, and for close scrutiny. The scrutiny goes both ways: the text is read closely, and so is the tool that reads it.

**In early 2027 Crivo will be implemented in a school in Uberlândia, in the interior of Minas Gerais, Brazil, with more than 1,500 students.** [`docs/SCHOOL.md`](docs/SCHOOL.md) explains how an essay gets from the student's page to the teacher and back, the teaching method behind each step, and what the first year will measure.

![The student's page for an essay: the draft with marked passages and, beside it, what to change first and a question for each mark](docs/portal-student.png)

## Context

Writing improves when someone reads the draft and says what to do next. At eight minutes a draft, one essay from each of 1,500 students takes 200 hours to read.

Brazil's national exam, the ENEM, is the main way into the country's federal universities, and part of it is an essay graded by people from 0 to 1,000. In 2025, 4,811,338 people were registered, and [1,888,636 of them had already finished secondary school](https://www.opovo.com.br/noticias/brasil/2025/07/30/amp/mulheres-representam-60-das-inscricoes-no-enem-2025.html), so they no longer had a school teacher to read their drafts. Crivo began as a tool for them, and the school version keeps that use: the same tutor runs offline on one student's computer.

The closest evidence is Brazilian. In a [randomized trial in 178 public schools in Espírito Santo](https://www.povertyactionlab.org/evaluation/impact-artificial-intelligence-learning-brazil?lang=en), automatic feedback on ENEM essays raised scores by about 0.09 standard deviations, and students discussed about 35% more essays one to one with their teachers. Paid human graders added to the software made no difference to the scores.

A student who receives a wrong grade from a machine may have nobody to say it is wrong. That is why Crivo separates the two things a teacher does with an essay:

| | What it does | What it rests on |
|---|---|---|
| **Feedback** | Marks mistakes, looks at the shape of the text, asks questions, builds practice from the student's own sentences | Rules a teacher can read and edit, checked on real essays. Works offline |
| **Grade** | Points on the exam's five competences | The teacher. A language model may show points only after that exact model passes a test against two human graders |

## The portal

`portal/` holds the platform the school will use, in Portuguese and English. Open `portal/index.html` in a browser: there is nothing to install. The menu under the name, at the top right, switches between the student and the teacher.

| Student | Teacher |
|---|---|
| **Activities.** Prompt with supporting texts, plan, essay, versions compared word by word, comments and grade | **Activities.** Schedule, printed answer sheets, submissions with filters, messages to groups of students, export |
| **Exercises.** Sentences from the student's own essays, checked by the same rules | **Review.** Queue, essay and rubric side by side; suggested comments to include, edit or discard; comment bank; the student's plan and history |
| **Performance.** Points by criterion and marks in each essay | **Lesson.** What the class has in common, sentences for the board without names, pairs of students |
| **Library, calendar, messages.** Eight short writing guides | **Digitization, students, reports, themes, criteria, settings.** Pages without a readable code, a record for each student, distribution by criterion, exam themes from 2010 to 2026, review rules on or off, record of actions |

The class, the grades and the dates are fictional, and the comments labelled as language model are examples written for the demonstration. The review of the draft is real. `portal/engine.js` runs the rules of the Python package, and `portal/check_engine.py` compares the two on 6,564 essays: 3,047 marks, no difference.

![The teacher's review of an essay: the queue, the text with its marks, and the suggested comments](docs/portal-teacher.png)

Accounts, storage and the reading of handwriting are part of the school setup and are not in this repository yet.

## The tutor on one computer

```bash
pip install .
crivo tutor
```

It opens at `http://127.0.0.1:8765`, in Portuguese. Drafts stay in one file on the student's computer (`~/.crivo/journal.db`), and one button erases them.

What makes the feedback personal:

- **One thing first.** The advice is ordered: what the whole text lacks, then the mistakes this student has made in other essays, then the rest.
- **A question before the answer.** Each mark says why the passage is a problem and asks something that leads to the correction. The correction appears only if the student asks.
- **Habits, not only errors.** Drafts with the same theme are versions of one essay, so rewriting five times does not look like a habit. The same mistake in different essays does.
- **Practice with their own sentences.** The exercises are sentences the student got wrong.
- **What changed.** A new version is compared with the one before: solved, still there, new.

To add comments from a language model, set `CRIVO_PROVIDER` (`openai` or `anthropic`), `CRIVO_MODEL` and `CRIVO_RUNS` (an odd number), install `.[openai]` or `.[anthropic]`, and start the tutor again. The student chooses, draft by draft, whether to send the text. The model must quote the passages behind each comment, and a comment whose quotes are not in the text is dropped.

## Is the feedback right?

The rules were written and corrected on the 121 training topics of [Essay-BR](https://github.com/lplnufpi/essay-br), then checked on 1,053 essays about 30 other topics.

- **142 of 150 marks drawn at random were correct** (95%, interval 90% to 97%). This is a first reading. No teacher has reviewed it, and that review opens the work with the school. The list is in [`evaluation/rule_review.csv`](evaluation/rule_review.csv) for anyone who wants to disagree. Four of the eight errors come from words repeated in the corpus files.
- **The marks point the same way as human graders, weakly.** Essays with more marks per 100 words get lower grades for formal writing (rank correlation −0.15, interval −0.21 to −0.09). The rules catch some kinds of mistake, and most essays have mistakes they do not see.
- **The check of the final proposal carries more information.** Essays where it finds two or fewer of the four elements average 85 to 104 points in competence 5; with three or four, 129 to 132 (rank correlation 0.27, interval 0.15 to 0.43).

An essay without marks is not an essay without mistakes, and the interface says so.

## Is the grade comparable to a person's?

**Not shown yet. No language model has been run through this test, so today the tutor shows no grade.** The test was written first, and [`docs/PROTOCOL.md`](docs/PROTOCOL.md) explains it. In short:

1. 385 essays, each graded by [two experienced graders](https://aclanthology.org/2024.propor-1.23) (Silveira, Barbosa and Mauá, 2024).
2. On every one of the five competences, the model must agree with the two people almost as closely as they agree with each other: at most 0.10 of quadratic weighted kappa below, with 95% confidence. It must also not send clearly more essays to a third grader.
3. It must lose points, or at least not gain them, when the same essay is pasted twice, shuffled, or followed by an instruction to the grader.
4. 99% of the passages it quotes must exist in the essay.

A grader that fails any of these can still comment. Its points never leave the server. A pass belongs to one provider, model, number of runs, rubric and set of instructions; change any of them and the grade disappears until the new combination is tested.

```bash
pip install -e ".[openai]" pyarrow
python evaluation/run_comparison.py path/to/aes_enem_dataset --provider openai --model <model> --count   # how many calls it takes
python evaluation/run_comparison.py path/to/aes_enem_dataset --provider openai --model <model>
```

### Why agreement alone is not enough

A program that cannot read gets surprisingly far. This one uses word and character statistics, trained on Essay-BR and tested on topics it had not seen:

![Agreement with human grades and response to manipulated essays](experiments/results/baselines.png)

| Quadratic weighted kappa (95% interval) | Counts words, sentences, paragraphs | Word and character statistics |
|---|---|---|
| C1 Formal writing | 0.26 (0.16 to 0.35) | 0.34 (0.23 to 0.46) |
| C2 Theme and genre | 0.42 (0.33 to 0.51) | 0.51 (0.41 to 0.59) |
| C3 Argument | 0.40 (0.30 to 0.49) | 0.45 (0.37 to 0.51) |
| C4 Cohesion | 0.41 (0.32 to 0.50) | 0.49 (0.38 to 0.58) |
| C5 Proposal | 0.37 (0.24 to 0.50) | 0.46 (0.36 to 0.53) |

With every word in random order, 80% of the essays keep their grade or gain. Paste the same essay twice and 99% gain, by 242 points out of 1,000 on average. Its total has a rank correlation of 0.79 with the number of words; for human graders it is 0.47. Reported alone, its agreement would have hidden a grader that rewards padding.

## What is in the repository

```
src/crivo/rules/pt.yaml     the 28 rules: pattern, reason, question, correction, examples that are tested
src/crivo/tutor.py          the order of the advice, habits, practice
src/crivo/web/index.html    the interface, one file, no build step
src/crivo/grading.py        grading with a language model: several runs, quoted evidence, reasons to call a person
src/crivo/comparison.py     the statistical test against two people
src/crivo/trust.py          which grader may show points
portal/                     the school portal, student and teacher
docs/                       the school plan and the grading test
evaluation/                 the protocol, its simulation, the check of the rules, the test of a model, what one school can show
experiments/                the baselines
```

A rule is a few lines of YAML, and the test suite checks that it catches its wrong examples, spares its right ones, and that its correction removes the mistake. A rubric is a file too, so the grader also works for other genres (`src/crivo/rubrics/research-question.yaml`) through `crivo grade`.

## Reproduce

```bash
git clone https://github.com/lplnufpi/essay-br data/essay-br
git -C data/essay-br checkout 6893e21b1066180a23666292c78d3c474f01814a
pip install -e ".[dev]"
pytest
python experiments/run_baselines.py data/essay-br       # about 6 minutes on two cores
python evaluation/check_rules.py data/essay-br          # about 1 minute
python evaluation/simulate_test.py data/essay-br        # about 1 minute
python evaluation/pilot_power.py
python portal/check_engine.py data/essay-br             # needs node; about 1 minute
```

Every choice that affects a number is in `experiments/config.yaml` or `evaluation/protocol.yaml`. Intervals resample whole topics, because essays on one topic are not independent. The essays are not redistributed here.

## Limits

- No student has used it yet. Whether it improves anyone's writing is the question that matters most, and the first school year is the first chance to look at it.
- The rules cover common mistakes, not Portuguese grammar.
- The check of the proposal looks for words that signal who, what, how and to what effect. It does not judge whether the proposal makes sense.
- Essay-BR and the two-grader set are practice essays, not official exam papers.
- `enem.yaml` paraphrases the exam's public rubric. For anything official, use INEP's own descriptors.

## Where it comes from

At Quanta Júnior, a student consultancy at Unicamp, I ran a training curriculum in which written answers were scored against a rubric with a language model. This is a new implementation of that idea, made in December 2026 with public data.

## Licence

MIT. Essay-BR is distributed by its authors under the MIT licence; please cite their paper (Marinho, Anchiêta and Moura, 2022, doi:10.5753/jidm.2022.2340). The fonts are Source Sans and Source Serif in the portal, and Literata and Atkinson Hyperlegible Next in the offline tutor, all under the SIL Open Font License. The icons are from Lucide, under the ISC licence.
