# Research decisions

## Fetch public HTML and plain text

**Decision.** Resolve the destination, validate all returned address candidates,
and make a direct socket connection to a validated numeric address. Apply the
same policy to each redirect before any connection. Keep the URL hostname for
the HTTP Host header and HTTPS certificate identity. Require the system trust
store and hostname verification for HTTPS. Admit HTTP and HTTPS using their
default ports. Reject user information and non-global, multicast, reserved, scoped and
transition addresses. Normalize IPv4-mapped IPv6 before classification. Cover
special-purpose ranges explicitly where Python 3.12 patch releases differ. Disable
environment proxies, automatic redirects and compressed response bodies for
this reader. Send no credentials or cookies to sources.

**Rationale.** The same approved address must be used for the connection. A URL
can change at every redirect, and normal hostname-based transport can resolve
again after validation. Restricting the transport keeps the approved boundary
explicit. [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
[Python IP address classification](https://docs.python.org/3.12/library/ipaddress.html),
and [Python TLS documentation](https://docs.python.org/3.12/library/ssl.html).

**Limits.** Use a per-source deadline from a monotonic clock for socket I/O
across addresses and redirects, including bounded reads that observe the
remaining budget. With the system resolver, check the deadline immediately
after resolution returns. DNS latency is subject to the OS resolver. Use bounded
body reads even when Content-Length is available. Extract plain text from
HTML while omitting scripts and styles. Treat empty or recognizable login-only
content as unusable. The model may return insufficient evidence if the visible
content does not answer the question.

**Alternatives considered.** Automatic redirects and a preflight DNS check
with ordinary hostname-based transport would leave enforcement outside the
socket connection. Browser rendering expands the fetch boundary and runtime
requirements beyond the proposed command.

## Synthesize once and verify locally

**Decision.** Use a strict JSON schema for the existing Groq model. Pass the
question, source IDs and bounded source text. Use `answered` or
`insufficient_evidence` as the model status. Enforce that every finding has a
citation with an existing source ID and an exact substring of submitted source
text. Use application-recorded URLs when rendering.

**Rationale.** Groq lists GPT-OSS 20B as supporting strict schema output.
An application check establishes that the quotations appeared in the fetched
text. Whether they support the model's interpretation remains a matter for
review. [Groq Structured Outputs](https://console.groq.com/docs/structured-outputs).

**Alternatives considered.** Free-form Markdown complicates citation validation.
Giving the model browsing tools adds permission and scheduling responsibilities
to a workflow whose input already defines the source set.
