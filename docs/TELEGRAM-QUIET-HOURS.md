# Owner quiet hours

Automatic, non-urgent notifications are deferred from 22:00 until 07:30 India
time. Commands still receive immediate replies and urgent error/repair notices
remain available. Product work, automatic decisions and listing keep running;
the quiet-hours rule applies to messages rather than the robot's work.

Waiting-draft counts appear only inside the daily morning card, once per India
day. The standalone twelve-hour reminder was retired. Deferred delivery does not
mark a draft or sale notice as sent, so existing durable queues retry in daytime.
Automatic trend digests retain pending items and show at most five lines; `/trends`
continues to show the detailed view.

Legacy reminder tests now require a morning card, and digest tests use an explicit
daytime clock. The new tests verify the exact quiet-hour boundaries, queued morning
delivery, short digests, continued night work and immediate command replies.
