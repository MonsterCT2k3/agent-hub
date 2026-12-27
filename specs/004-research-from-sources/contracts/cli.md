# Research CLI contract

```text
agenthub research QUESTION --source URL [--source URL] [--source URL]
```

Provide a nonblank question and up to three public HTTP(S) URLs. Repeated URLs
are read once. The page reader accepts public HTML and plain text. The command
uses the existing `GROQ_API_KEY` configuration.

| Exit code | stdout | stderr |
| --- | --- | --- |
| 0 | One Markdown report | Progress and a diagnostic for each skipped source, if any |
| 1 | Empty | Failed fetches, missing configuration, insufficient evidence, provider errors, or citation errors as applicable |
| 2 | Empty | Usage or input syntax error |

The report contains **Answer**, **Findings**, and **Sources**. Every finding
includes at least one verified quotation with a source label. The source list
uses the final validated URLs recorded by the application. Diagnostics avoid
response bodies, credentials and URL query strings.
