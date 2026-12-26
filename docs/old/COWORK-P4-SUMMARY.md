# Cowork P4 summary (16 Dec, branch robot-p4)

1. A voice: owner voice note -> Whisper, else Gemini via the AI router -> Media Inbox row -> normal command (voice_command.py).
2. B instant replies: /instant on|off owner switch, OFF by default, changes mode only when every check passes; docs/INSTANT-REPLY-STEPS.md.
3. C channel queue: 85 gated Cowork posts, 1/day, link only every 3rd post (listed only), quiet hours, /channel preview (channel_queue.py).
4. D memes: /meme then forward (10 min), /meme stats, 1-3 a day, OFF until /memechannel is set.
5. E YouTube: truth-gated title/description, AI disclosure (line + containsSyntheticMedia), utm link; OFF by default; docs/YOUTUBE-STEPS.md.
6. F after-sale: buyer question reply drafts (support N, next to /question), rating watcher on official review fields only, drafts only; buyer-message API BLOCKED.
7. G Sunday score card: listed / visitors / sales vs last week + biggest blocker; details in /more sunday (weekly_score.py).
8. H Captain hands: right hand proposes one switch change a week, left hand dry-runs it on a DB copy; /team hands, /todo via patch.
9. I quality: tests/test_p4i_owner_tenglish.py fails on any new English-only, bookish or wrong-word owner line in P4 files.
10. Handoff patches for files P4 does not own: docs/old/P4-HANDOFF-channel-queue.patch, -aftersale-run.patch, -captain-hands-todo.patch. Never pushed.
