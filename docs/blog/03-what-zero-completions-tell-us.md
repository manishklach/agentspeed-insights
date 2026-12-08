# What zero completed tasks can tell us

In our first [local-model smoke study](../../benchmarks/verified-local-model-2026-12-08/DATASET_CARD.md), a small Qwen model completed zero of six verified tasks. The Chromium worker returned all six results, ran six real local model calls, and kept a verdict and trace for every attempt. The result is a measured zero, not a collection error.

The trace split what looked like one error into three:

- The price task produced an answer before visiting the pricing page.
- The refund task stopped without an answer.
- The documentation task asked to follow a link but omitted the link index the action contract requires.

The scripted reader completed all three tasks on the improved variant in its separate [Chromium study](../../benchmarks/verified-chromium-2026-12-08/README.md). That does not make it the better general agent. It shows that the fixture is usable by the reference reader and that a controlled task outcome depends on the reader and interface as well as the page.

## Separate the next two experiments

First, freeze the pages and change only the agent interface: use explicit action examples or a constrained tool schema, and track malformed actions and premature answers. Then freeze the corrected interface and vary only the page label. Run several models and hold out entire site templates. Mixing these experiments would make it impossible to tell whether the site or the harness changed the outcome.

The trace package matters because it retains what the model could see, what action it chose, whether it reached evidence, and how the result was scored. It still cannot tell us what the model privately reasoned, and it does not need to.
