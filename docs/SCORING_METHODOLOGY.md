# Scoring methodology

| Protocol | Inputs and scope |
| --- | --- |
| fixture-dom-0.2 | Five fixture headline metrics: time to usable and stable content, element count, landmark/title/heading structure and button names. Three fresh offline contexts, 5-second sampling window and no CPU shaping. |
| brokered-dom-experimental-0.3 | Seven APS and seven AWS identifiers. Public pages use a network-disabled renderer and an isolated gateway, with 4x CPU slowdown and a 20-second sampling window. Public interaction latency is inapplicable. |

For each measured metric, take the median of three raw values, then compute 100 × clamp((median − poor)/(good − poor), 0, 1). The public registry in awps.py and fixture registry in scoring.py supply the weights and endpoints. Versions 0.2 (fixture) and 0.3 (public) introduce token-set similarity for text stability. Older observations retain their original protocol IDs.

A deadline missed in all three readiness observations is censored and scores zero. Mixed missing observations are unknown. Applicable measured or censored weight divided by total applicable weight determines coverage. Inapplicable dimensions drop out of the denominator. Coverage below 80% suppresses the headline. Public critical measurements and resource completeness can also suppress it. Round only the final weighted mean, using Python nearest-even rounding.

The UI may display a separately labeled estimate for captured content when the only withholding reason is incomplete resources. The JSON headline remains null. Passing a dimension means its applicable checks scored well; different pages can have different applicable checks. Missing optional structured data or Markdown alternatives carries no automatic penalty. Word-and-punctuation counts and multiset overlap are representation diagnostics. They cannot establish real model billing or prove task success.
