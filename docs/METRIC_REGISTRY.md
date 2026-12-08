# Fixture DOM registry

Each metric uses three fresh contexts. The report retains input values, units, endpoints and normalized results.

| ID | Measurement | Unit | Good | Poor | Weight |
|---|---|---|---:|---:|---:|
| usable | First sample with at least 80 visible content characters or a qualifying named, hit-testable control | ms | 500 | 5000 | 15 APS |
| stable | First of two qualifying samples with at least 0.95 text-token Jaccard similarity and identical ordered heading and button signatures | ms | 1000 | 8000 | 20 APS |
| nodes | Rendered document element count | elements | 40 | 800 | 10 APS |
| structure | Fraction of title, main element and nonempty heading checks passing | ratio | 1 | 0 | 20 AWS |
| buttonNames | Named exposed AX buttons divided by all exposed AX buttons | ratio | 1 | 0 | 20 AWS |

Sampling interval is 250 ms, deadline five seconds. The host clock includes instrumentation overhead. Node count measures complexity and cannot estimate token cost. Structure checks detect presence only. AX names represent buttons only. See test_lab.py for paired direction, applicability and replay checks.

