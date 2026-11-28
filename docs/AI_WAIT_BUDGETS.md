# Bounded AI waits

Ordinary requests allow ten seconds; larger draft/spec replies allow twenty.
A complete text fallback chain gets thirty seconds, or forty-five for larger
requests. Every transport recalculates the remaining time before network IO.
A timeout rests that provider for two minutes so the rest of a large queue does
not repeat the same wait. Existing rate-limit reset times, model breakers, daily
caps and global owner budgets remain in force. A provider gets at most two HTTP
attempts in one chain, leaving room for other helpers.

Atomic per-provider reservations space fast requests by half a second. A busy
provider yields to another instead of creating a long queue of sleeps. The
spacing ledger, cooldowns and replies survive separate runner processes in the
private encrypted database.

Identical scrubbed prompts cache successful scrubbed replies for fifteen minutes
(five for research). Cache keys are SHA256 identities of prompt, size, task and
guard policy; prompt text is not stored as a cache key. At most one hundred
bounded replies are retained. Cache hits still respect the owner's router gate.
Tests can request use_cache=False when measuring real transport fallback/caps.

Hosted runs skip the local-only Ollama fallback. An explicitly configured local
Ollama call has a twenty-second timeout. The workflow keeps the file builder and
page steps reachable after AI failures, and repairs missing kits before new AI
builds. Offline tests prove a real gated buyer kit completes while AI helpers rest;
no replacement draft or fabricated product is used.
