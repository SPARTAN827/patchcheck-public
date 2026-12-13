# AI use and reference judgments

## Scope of the current analysis

OpenAI Codex through OpenClaw helped screen sources, develop analysis code, reconstruct the pipeline and prepare and test the public replays. The working manuscript also records ChatGPT and Claude assistance with writing and analysis. This repository note describes the research artifacts, not a complete manuscript prompt log.

**Machine decisions.** In S1 the recorded runtime was `openai/gpt-6-astra`. The [original prompt](evaluations/2026-11-02/evidence/context-assessor-prompt.txt) assessed 2,899 pairs in 97 batches without retrieval method, score or rank. S3 and S4 used both the original and [revised](replay/revised-assessor-prompt.txt) instructions. S7 used the revised instructions on a later deployment. These are model outputs, not reference labels. Original texts were processed by a third-party service; distinctive wording can identify a public review. The public replays use stored codes, not the original hosted environment.

**Human and mixed records.** The reader of the 105 early AI drafts reportedly reconsidered the entries individually after seeing the drafts. The historical wording below does not establish that all initial answers were adopted. The records do not map these entries to the 306 or 909 groups, and they are not additional pairs. For the 306, a human reviewed the text before an AI recheck with the answer visible. The recheck tool and scope are unknown. The 909 carried codes lack a documented independent first reading.

One author adopted the S2 reference. Three drafts had documented AI assistance; the other 147 have unknown drafting origins. S4 had one self-reported independent reader. The December 12 S1 recheck and the two sets of S7 readings are separate supplements. AI helped prepare the forms, tabulate returns and check calculations. These checks are not additional human readings. See [the study guide](docs/STUDIES.md).

## Historical Report 4 wording

OpenAI Codex through OpenClaw was used for source screening, code development and analysis checks and revision for this report. In the experiment, Codex (recorded runtime: openai/gpt-6-astra) assessed 2,899 full fix-statement/review pairs using a frozen prompt that separately classified issue identity and reported experience; only "yes" and "ongoing" predictions entered the context method's results. As detailed under Labeling, 105 earlier responses were initially Codex-generated and later human-confirmed, while the 306-pair final round involved human review followed by an AI recheck. We also used Claude for this report as it helped us polish and fix errors in our rough draft so that it would read and flow better.
