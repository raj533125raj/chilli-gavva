# Sunday niche scout

The save-stage status-card runner checks the scout each cycle. On Sunday it
claims one weekly brainstorm and proposes at most three new buyer/job pairs.
Local ranking uses recorded per-pack views and sales, council objections, ready
queue state, the existing keyword bank and the fixed seasonal calendar. Missing
evidence remains missing. No site is scraped. The optional AI request contains
only a fixed generic brief, never local records, titles, metrics or buyer data.

Proposals use the existing owner approval queue. After the optional Worker
redeploy, `/list` also sends up to three private proposal cards with Approve and
Reject buttons. These use the existing inbox's `a:ID` and `r:ID` callbacks.
The private cards use a separate authenticated endpoint and never enter the
public-safe status payload. An older Worker still supports the existing
`/approve ID` and `/reject ID` text commands. They are proposals rather than product drafts, so the draft
auto-approval path does not approve them. On the next cycle, an approved
proposal seeds its first product idea into the existing matching format's niche
topic pool. The normal rotation consumes it through `niche_topics.fresh_tasks`;
every later product still passes its normal approval and quality gates.
Rejected proposals never enter the pool. Repeated runs do not duplicate ideas.

Owner: Sunday card lo proposals count vasthundi.
Next: `/list` lo Niche proposal chusi Approve leda Reject nokkandi.
