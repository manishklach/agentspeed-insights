"""AWPS report labels and actionable diagnostics."""
RULES = {
    "APS-01": ("First readable text or actionable control","Render essential content in the initial document."),
    "APS-02": ("Semantic readiness","Reduce changes to headings and controls during initial rendering."),
    "APS-03": ("Actionable readiness","Expose a visible, named control as soon as it can be used."),
    "APS-04": ("Observation token cost","Remove repeated labels and redundant semantic wrappers."),
    "APS-05": ("Transfer to readiness","Reduce bytes required before the main content stabilizes."),
    "APS-06": ("Initial content coverage","Include primary content in the server-rendered HTML."),
    "APS-07": ("Safe interaction latency","Reduce work performed during the authorized interaction."),
    "AWS-01": ("Semantic structure","Review the title, main landmark and heading order."),
    "AWS-02": ("Discoverability","Provide valid link destinations and appropriate navigation landmarks."),
    "AWS-03": ("Link clarity","Give links descriptive, distinguishable accessible names."),
    "AWS-04": ("Control actionability","Review control names, semantics and hit targets."),
    "AWS-05": ("Structured data","Check JSON-LD syntax, recognized fields and visible content agreement."),
    "AWS-06": ("State observability","Associate labels and expose required, expanded and error states."),
    "AWS-07": ("Ambiguity and recovery","Distinguish repeated controls and expose recovery guidance."),
}
