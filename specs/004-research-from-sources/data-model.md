# Data model

| Entity | Data and invariants |
| --- | --- |
| Research request | Nonblank trimmed question and one to three URL arguments. Validate syntax before fetching. Remove fragments when identifying duplicates and preserve input order. |
| Source outcome | Requested URL and either a failure reason or a successful read with a run-local ID, final validated URL and extracted text. Each validated source ID refers to exactly one successful read in the current run. |
| Synthesis result | Status, answer and findings. When answered, the answer and findings are nonempty, and each finding has one or more citations. An insufficient result produces no report. |
| Citation | Run-local source ID and non-whitespace quotation. The quotation must be an exact substring of the source text supplied to the model. |
| Report | Answer, findings with verified citations, and a unique list of cited sources ordered by first appearance. URLs come from successful reads. Render untrusted text as inert Markdown text. |

Flow: validate request → collect source outcomes → synthesize from successful
reads → validate result → render report. Invalid input, lack of usable sources,
provider failure, insufficient evidence or an invalid citation terminates the
run before rendering. Source failures can coexist with successful reads.
