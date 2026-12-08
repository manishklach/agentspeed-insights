# Implementation status

The local dashboard supports offline fixtures and opt-in public URL collection, metric breakdowns, comparisons between compatible audits, JSON exports and reader-trace JSONL. Local qualification includes real public URL smoke tests and worker isolation checks. Hosted deployment remains a separate milestone.

| Phase | Available | Outstanding |
| --- | --- | --- |
| Foundation | Python 3.11, SQLite, vanilla JS, versioned protocols, fixture CI | Dependency security scanning and release packaging |
| Instrumentation | HTML/DOM/AX observations, readiness samples, public gateway transfers, desktop lab timing and trace events | Network shaping, screenshot-based profile, stronger coverage of custom controls |
| Scoring | Five fixture headline metrics and fourteen public metric identifiers with explicit applicability | Full atomic-check coverage, task-predictive calibration, held-out validation |
| Local product | Dashboard, single concurrent job, saved reports, comparisons, trace export | Cancellation, idempotent submissions and richer interrupted-job diagnostics |
| Hardening | Per-job renderer isolation, gateway IP/host pinning, bounded resources, loopback API | Multi-user authentication, retention policy and service operations |

Run the suite with `python -m unittest -v`. Set `AGENTSPEED_TEST_PUBLIC=1` after building both Docker images to include the live dashboard smoke test. Dashboard tests bind a temporary loopback port. Verify the current machine separately with `python verify_isolation.py` and `python verify_worker.py`. Historical run counts in commit history describe those individual executions.
