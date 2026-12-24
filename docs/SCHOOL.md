# Crivo in a school

Early 2027, a school in Uberlândia, Minas Gerais, with more than 1,500 students. This is the plan. Its dates follow the school calendar, and the teachers can change any part of it.

## How an essay gets there and back

Each essay takes about three weeks.

| When | Who | What happens |
|---|---|---|
| Week 1, Monday | Teacher | Sets the theme and one or two criteria to focus on. Each student plans the essay: thesis, two arguments, a source and the parts of the proposal |
| Thursday | Student | Writes the first draft, on paper or typed |
| The same day | Teacher | Scans the pile. The code on each sheet carries the student, the essay and the draft |
| Next class | Student | Confirms the transcription |
| Within a day | Crivo | Returns the marks on language and structure: one thing to change first, a question, the correction on request |
| Week 2 | Student | Rewrites, and sees what was solved, what is still there and what is new |
| By Friday | Teacher | Reads for the ideas, chooses the comments, and gives a ten-minute lesson on what the class has in common |
| Week 3 | Student | Answers each comment with what they will do, hands in the final version, writes what changed and why, then sees the points |
| The weeks after | Crivo | Brings back the student's own sentences as short practice |

### Three ways in

1. **A printed sheet, in class.** This is the default. The exam is written by hand, every student can do it, and nobody needs a phone. Since January 2025, [Brazilian law](https://www2.camara.leg.br/legin/fed/lei/2025/lei-15100-13-janeiro-2025-796892-publicacaooriginal-174094-pl.html) allows phones in class only for teaching purposes, as directed by the staff.
2. **A computer at school.**
3. **At home**, typed.

### Handwriting

Handwriting becomes text, and the student confirms it before anything is read. Two rules:

- **The transcription keeps the student's mistakes.** Many systems correct what they read. Here that would hide exactly what the student needs to see.
- **It is measured on the school's own sheets first.** Two numbers decide whether a class may depend on it: the share of words read correctly, and how often it corrects a mistake without saying so. Until they are good enough, drafts are typed.

### The way back

On the portal, or on one printed page for a student who cannot open it: the first thing to change, and the question about it.

## Who may say what

| | Crivo alone | Only through the teacher |
|---|---|---|
| Spelling, agreement, commas, register | Yes | |
| Missing parts of the proposal, paragraphs, long sentences | Yes | |
| Argument, evidence, quality of ideas | | Yes. Suggestions reach her first; she keeps, edits or discards them |
| Points | | Yes |
| A draft that shows a student at risk | | The adult named by the school receives it the same day. The tool does not answer it and does not label the student |

Suggested comments stay closed until the teacher says she has read the essay, so that her reading comes before the tool's.

## What it does for the teacher

- **The class each morning:** who is at which step, who has stopped handing in, and what the class has in common, with three anonymous sentences ready for a ten-minute lesson.
- **A page for a five-minute conversation** with each student: what works, where the student's own check and the draft disagree, what keeps coming back, and one agreement for the next draft.
- **Reading for ideas**, because the marks on language are already with the student.

## The teaching method

| Decision | Evidence |
|---|---|
| Each essay has one or two criteria in focus, and the student plans it before writing | Specific goals: 0.70 on writing quality, in a [meta-analysis of 123 studies with adolescents](https://doi.org/10.1037/0022-0663.99.3.445) (Graham and Perin, 2007) |
| Feedback says where to go, how it is going, and what comes next | [Hattie and Timperley, 2007](https://doi.org/10.3102/003465430298487) |
| No praise, ranking or comparison with classmates | In [607 effects](https://doi.org/10.1037/0033-2909.119.2.254), more than a third of feedback interventions lowered performance, and results got worse as attention moved from the task to the self (Kluger and DeNisi, 1996) |
| Comments first, points after the final version | Comments led to [better achievement and motivation than grades](https://doi.org/10.1080/01443410.2019.1659939) (Koenka et al., 2021) |
| The student checks the draft before asking for a reading, and the teacher keeps the largest part | Feedback from adults 0.87, self-assessment 0.62, classmates 0.58, computers 0.38, in [grades 1 to 8](https://doi.org/10.1086/681947) (Graham, Hebert and Harris, 2015) |
| The ten-minute lesson: solve one aloud, rewrite in pairs, find it in your own draft | Strategy instruction 0.82 and peer assistance 0.75 (Graham and Perin, 2007) |
| No separate grammar drills: every exercise is the student's own sentence | Grammar taught apart from writing: −0.32 (Graham and Perin, 2007) |
| Practice returns after days | Spaced over massed recall: [g = 0.74](https://doi.org/10.1007/s10648-020-09572-8) (Latimier, Peyre and Ramus, 2021) |

Each effect comes from other tools, ages and countries. Together they justify the design. They do not show that Crivo works.

## The first year

1. **Before classes.** The teachers revise the rules and the comments and decide what the tool may say without them. Families receive a plain explanation of what is collected and why.
2. **First weeks.** Two classes, on paper. Do the sheets come back with the right names? Is the handwriting read well? Does each draft return within a day?
3. **First semester.** The other classes enter in two waves, in an order drawn by lot, so that classes using the portal can be compared with classes that are waiting.
4. **End of the year.** The teachers decide what stays.

**Followed from the start:** drafts returned within a day; students who rewrite after the feedback; suggestions kept, edited and discarded; minutes per draft. The first and last essays of the year are graded by two people who do not know when each class started. Those double grades also give the [grading test](PROTOCOL.md) a second set of data.

**What one school can show.** `evaluation/pilot_power.py` does the calculation. With 1,500 students in 40 classes, a comparison between classes detects effects of about 0.24 standard deviations or more. The trial in Espírito Santo found 0.09, and detecting that would take close to 290 classes. So the year will show whether the routine works, and will give an estimate of the effect, with its margin, for a larger study. The number of classes and the correlations in that script are assumptions until the school provides its own.

## Data

- A name, a class and the essays. Nothing else is collected.
- No advertising, no public ranking, no use of the essays to train models.
- A draft goes to a language model only if the school authorises it, and never with the student's name.
- Everything is erased at the end of the period agreed with the school.
- Most users are under 18. Brazil's data protection law requires their data to be handled in [their best interest](https://www.gov.br/participamaisbrasil/tscriancaeadolescente), and a [statute for children online](https://www.conjur.com.br/2026-mai-14/uso-de-imagem-de-menores-o-que-muda-e-o-que-nao-muda-com-o-eca-digital//?print=1) has applied since March 2026. The school's own legal review comes before the first class.
