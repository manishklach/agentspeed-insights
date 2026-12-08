# Innovation and validation

AgentSpeed starts from a practical distinction. A page can render useful text quickly while exposing controls with identical names, or it can describe every control well while requiring a long wait for stable content. Separate efficiency and structural scores let an engineer see which change to test.

## What the implementation measures

| Design choice | Mechanism in the repository | Interpretation boundary |
| --- | --- | --- |
| Semantic readiness sampling | The collector samples visible text, headings and button signatures. Consecutive qualifying observations establish stability. | The measured time depends on sampling cadence, rendering load and the readiness predicate. Late mutations can follow a stable sample. |
| Representation cost | The public pipeline tokenizes accessibility roles and names, then relates that count to useful text tokens. Initial-to-rendered content overlap estimates how much useful text was available before rendering. | The word-and-punctuation tokenizer is reproducible. Its counts are specific to that representation and tokenizer. |
| Independent structural evidence | The worker combines browser-computed accessibility names with DOM checks for headings, links, controls, structured data and state. Link ambiguity is scoped by landmark. | Passing a static check supports an interpretation of the observed page. Actual task completion needs a separate behavioral experiment. |
| Evidence-aware scoring | Per-run records distinguish measured, unknown, censored and inapplicable observations. Coverage and critical evidence gate the headline. | Full metric coverage can coexist with a partial page capture. The dashboard labels estimates calculated from that capture. |
| Controlled comparisons | Paired fixtures vary render delay, markup complexity or control labeling. Saved observations can be rescored, and compatible audits can be compared in raw units. | A paired fixture isolates a mechanism under controlled conditions. Differences between live sites have multiple possible causes. |

## Worked example

The semantic and unlabeled fixtures share a document structure. Removing the button text changes the accessible-name evidence while preserving the presence of the button. The regression suite checks the direction of the AWS change. This makes the first diagnostic question concrete: did Chromium expose a usable name for that button? A later task trial could ask whether an agent actually chose the correct control. [Fixture definitions](../fixtures.py) and [regression assertions](../test_lab.py)

## Research experiments

| Hypothesis | Experiment | Evidence to retain |
| --- | --- | --- |
| Semantic stabilization predicts when a page can answer a fact lookup | Vary a known content reveal time, separately vary sampling cadence, and compare the detected time with a fixture oracle. | Absolute timing error, missed reveals, early detections and variance by host class |
| Representation overhead predicts observation cost | Hold the answer text constant, add redundant accessible nodes, and evaluate a pinned representation and tokenizer. | Raw tokens, useful tokens, overhead ratio and answer accuracy |
| Specific structural repairs improve task reliability | Change one accessible label or navigation landmark in a matched pair and run repeated authorized tasks with an independent success oracle. | Success counts, uncertainty intervals, retries and wrong-control selections |
| Weights generalize across page types | Separate calibration and holdout sites, stratify by site type, and perturb weights and thresholds. | Rank stability, missingness, correlation among metrics and sensitivity to protocol changes |

The shipped tests establish implementation behavior on fixtures and exercise the collection pipeline. Corpus-wide predictive validity, prior-art review, novelty and patentability remain unestablished. Record future experiments with the commit, protocol version, browser version, input observations and environment so another engineer can reproduce the result. [Research programme](RESEARCH_AND_IP.md)
