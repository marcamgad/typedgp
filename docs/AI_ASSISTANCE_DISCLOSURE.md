# How AI was used

*Started on 27 December 2026, corrected on 31 December 2026, continued on 1 and 2 January 2027. The last column is for **Marc Youssef to complete** before any paper or release: only they know what they reviewed.*

Marc Youssef is the author. They set the goals and the rules, chose and approved each step, and are responsible for the content.

An AI coding agent, Claude by Anthropic, used through Claude Code, wrote most of the code, tests, experiments and documents under those instructions. The commits carry only the author's name; this file is the record of the AI's part.

| Part | When (2026) | AI's role | Reviewed by a person |
|---|---|---|---|
| Version 1: the engine, tests, benchmark, README | 8 August to 23 September | written by the agent | *to complete* |
| Version 2: least squares and the new search | December | written by the agent | *to complete* |
| Version 3: finding the law | December | written by the agent | *to complete* |
| Version 4: exact layer, Lean, ζ, comparison with other programs | December | written by the agent | *to complete* |
| Version 5: audit, repairs (C1), documents | 27 to 31 December | written by the agent | *to complete* |
| Version 5: the table reader, and the rules, the judge, the run script and the report of the real-data study | 31 December to 1 January 2027 | written by the agent; the questions, the thresholds and the stop rule were approved by the author | *to complete* |
| Version 5: the run on real data, the report, the reading of the worst cases by hand, and the plan for the chain | 1 and 2 January 2027 | done and written by the agent. "By hand" means read by the agent, not by a person. The decision to accept the stop rule is the author's | *to complete* |
| Version 5: five attacks on the table reader | 31 December to 1 January 2027 | by separate sessions of the same agent | *to complete* |
| Version 5: claims, forged files and pass rules of the red-team gates | 28 to 31 December | written by separate sessions of the same agent, which had not seen the repair | *to complete* |

Where this comes from: the first two rows are taken from the agent's own session logs, which record it writing these files. Whether a person also wrote or changed parts by hand is not recorded there, so it is not stated here.

What this means for a reader:
- **The gates are not an independent review.** The code, the audit and the red-team claims come from the same kind of source, and could share a blind spot. Lean and the arithmetic checks inside the gates do not depend on the agent's judgement; the choice of what to test does.
- The agent knows the published physics equations. Problems from that list cannot show that a law was found without prior knowledge guiding the design (W20). The same holds for well-known data sets.
- **The real-data study was set up by the agent that wrote TypedGP.** It also chose the settings of the other programs, from their own documentation. That is why the rules, the settings and the code are published before the run.
- No language model takes part when TypedGP runs. It uses no network.
- Papers were opened before being cited in [STATE_OF_THE_ART_COMPARISON.md](STATE_OF_THE_ART_COMPARISON.md). The references of [PAPER_DRAFT.md](PAPER_DRAFT.md) have **not** been checked in this way.
