# COWORK-U4: videos and social, 24 December 2026

1. 30 different videos are planned, 26 December to 24 January, one a day: real pages and sheets that fill themselves. No music, no voice, no logos.
2. `/week on`, then `/week videos`: 7 videos, one table picture, and title, description, tags ready to copy. The robot uploads nothing.
3. The clicks for YouTube Studio and Business Suite: [WEEK-TENGLISH.md](../WEEK-TENGLISH.md), or `/week help` as two phone pictures.
4. `/week kit`: YouTube banner, profile picture, 5 name ideas, description, links, 3 playlists, first comment.
5. `/insta week`: 7 sets of 5 pictures (30 sets in all, 4 of them show a product when one is ready). `/week facebook`: cover, page texts, 14 posts. `/week linkedin`: 5 posts.
6. `/week invite`: QR picture and 10 invitation texts. `/week answers`: 40 answers to likely comments. `/week loop 3`: 6-second loop and pin picture.
7. The Telegram channel plan now has one post with a real page for each of the 12 free printables.
8. `/week seen 3 1200` stores views. From 6 numbers on, the next week shows more of what is watched; before that it says "too early".
9. YouTube by itself: one test video first, looked at after 24 hours; daily upload only when it is public and the owner says yes again.
10. The owner's part each week: save 7 videos, paste the texts, pick day and time. The goal is 10 minutes; nobody has timed it yet.

## Not checked
- GitHub's own machine: speed and the ffmpeg download there. No video was sent to a real chat.
- A real YouTube, Instagram, Facebook or LinkedIn account; button names can differ. Whether a channel name is free.
- Posting times are a suggestion. Whether people watch: nobody knows before the first weeks.
- Meta's own help page did not open, so how far ahead it schedules is not certain (7 days is inside both numbers found).

## Speed, measured on this Mac (24 December 2026)
| What | Measured | Limit |
|---|---|---|
| 7 videos of the first week, one after the other | 34 s | 6 minutes |
| Slowest video of that week | 6.0 s | 45 s |
| One page video on the Mac's slow background cores | 33 s | 45 s |
| Largest file | 2.8 MB | 15 MB |
| Memory at most: Python 491 MB, ffmpeg 407 MB | 898 MB together | 1 GB |

The Mac has 10 cores and was not limited to 4. A run makes videos for 200 seconds at most; the rest comes in the next run.

## For the lead
- `U4-HANDOFF-tests.patch`: a test counts 58 commands, there are 59 now. `U4-HANDOFF-rehearsal.patch`: the rehearsal needs a finished test video.
- Plain `/week` stays the weekly summary while the video week is OFF. When it is ON, the summary is `/post week`.
- Final run: 1,890 tests, 5 failed, 1 skipped, with both patches applied. All 5 fail the same way at the starting commit a4e7c152:
  `test_cxlg_rehearsal` (Sunday card), `test_cc1_talk` (daily report), `test_cca3_launch_plan` (owner only), `test_p4i_owner_tenglish` (two, an old word in tg_golive.py).
- Nothing was skipped. Three finished videos are in `.jobs/u4-videos/` (not in git).
