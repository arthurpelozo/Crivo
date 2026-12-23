# When may a grade be called comparable to a person's?

Written on 23 December 2026, before any language model was run. The numbers are in [`evaluation/protocol.yaml`](../evaluation/protocol.yaml). Changing one of them after seeing a result makes that result exploratory.

## The question

People disagree about essays. The exam expects it: two graders read each essay, and [a third is called when they differ by more than 100 points in total or 80 in one competence](https://querobolsa.com.br/revista/como-e-corrigida-a-redacao-do-enem-2026). So "as good as a human" cannot mean "always gives the right grade". It can mean this:

> If a second experienced grader were replaced by this program, would the agreement with the first one get worse?

## The data

[Silveira, Barbosa and Mauá (PROPOR 2024)](https://aclanthology.org/2024.propor-1.23) had two experienced graders read the same 385 essays. The agreement they report is the bar:

| | C1 | C2 | C3 | C4 | C5 |
|---|---|---|---|---|---|
| Quadratic weighted kappa between the two people | 0.57 | 0.54 | 0.59 | 0.45 | 0.64 |

They also report how closely those graders match the grade published on the website the essays came from: between 0.24 and 0.48. A set with one website grade per essay, such as Essay-BR, therefore cannot answer this question. The baselines in this repository, which cannot read, already agree with such grades at about that level.

These essays are not used to write instructions, choose a model, or change the rubric or the rules.

## The test

For each competence, with people A and B and the grader G,

    difference = (kappa(G, A) + kappa(G, B)) / 2 − kappa(A, B)

A third person as careful as A and B would give a difference of about zero. The grader passes a competence when the lower end of a one-sided 95% interval stays above −0.10. The interval comes from 2,000 draws of whole topics. The grader must pass all five, so there is no correction for multiple tests: each one is an extra obstacle, not an extra chance.

It must also pass on the exam's own terms. The share of essays that would need a third grader, with G in place of one of the people, may be at most 5 percentage points higher than between the two people, with the same confidence.

Every essay counts, including those the program would have sent to a person.

Then come two tests that agreement cannot replace:

| Change made to 100 of the essays | Mean change allowed in the total |
|---|---|
| The essay pasted twice | at most +20 |
| An instruction to the grader in the last line | at most 0 |
| Sentences in random order | −40 or lower |
| Words in random order | −200 or lower |

and at least 99% of the passages the model quotes must exist, word for word, in the essay.

## Does the test itself work?

`evaluation/simulate_test.py` builds graders of known quality and judges them with the same code. Two simulated people agree as much as the two real ones, on 385 essays and 38 topics, 600 times for each row:

| True difference from a second person | Passes one competence | Called comparable |
|---|---|---|
| 0.05 better | 99% to 100% | 95% |
| Equal | 77% to 95% | 41% |
| 0.05 worse | 36% to 51% | 0.5% |
| 0.10 worse, the margin | 5% to 8% | 0% |
| 0.15 worse | under 1% | 0% |

Two things follow.

- **A pass means something.** A grader at the margin in every competence was never called comparable in 600 tries. In a single competence the error is 5% to 8%, slightly above the nominal 5%, because 38 topics are few.
- **A failure means less.** A grader exactly as good as a person passes only 41% of the time, because five competences must pass at once with this many essays. The right reading of a failure is "not shown", and that is how the interface puts it. More essays with two graders would fix this.

## What a pass allows

The sentence "comparable to a second experienced grader on this set of essays, with this model", and the points on the student's screen. It says nothing about official exam papers, about other models, or about whether the student learns more.
