# Nine doors to the outside, fourteen days each

Written by `python3 tools/sell_doors.py --table`. Nothing real is called.

Cases for a door that posts: 14 days ON; wrong key; refused; service limit; answer lost after the post; OFF in the middle; no key; opened again after it closed itself.

| Door | Who sends | A day | 14 days |
|---|---|---|---|
| Pinterest | posts by itself | 5 | right |
| Buyer channel | posts by itself | 3 | right |
| YouTube | posts by itself | 1 | right |
| Instagram | posts by itself | 1 | right |
| Memes | posts by itself | 3 | right |
| Facebook | the owner sends | 1 | right |
| Partners | the owner sends | 5 | right |
| Amazon books | the owner sends | own rule | right |
| Custom orders | the owner sends | own rule | right |

What the stand-ins do is taken from the services' own pages, read on 30 December 2026:
  Telegram   https://core.telegram.org/bots/api and /bots/faq      ok false + error_code; about one message a second in one chat, then 429
  YouTube    https://developers.google.com/youtube/v3/docs/errors  401 authError; 403 quotaExceeded, forbidden; 400 refused
  Instagram  https://developers.facebook.com/docs/instagram-platform/content-publishing
             container FINISHED, IN_PROGRESS, ERROR, EXPIRED after 24 hours; 50 or 100 posts a day (the page names both numbers)
  Amazon     https://kdp.amazon.com/en_US/help/topic/G202172740    two new titles a week per format, the week starts Sunday 00:00 UTC
  Pinterest  its page needs a script to show anything: codes 400, 401, 403, 429 are taken from our own client. Not checked.

