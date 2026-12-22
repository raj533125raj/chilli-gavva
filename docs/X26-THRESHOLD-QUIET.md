# Old threshold notices

The remaining literal “below threshold” no-work notice was `notify.py check`'s
console output, not a current Telegram sender. Its unsuccessful/no-work branch
is now silent; successful notification output remains.

The shared automatic-message budget also drops standalone Draft/Idea/Trend/Score
“below threshold” notes, including the old literal notice, before reserving a
delivery or queuing another card event. Reason: these require no owner action;
the normal Draft/rejection card counts and stored checker reasons already own
the facts. Explicit owner commands can still show those saved reasons.
Error/save alarms, unrelated thresholds, morning/evening cards and approval
requests are retained. No score, council, trend or approval gate was changed.

The job's A31 identifier has no matching implementation in this checkout; this
change removes the surviving literal and prevents that routine notice class
from returning through the common automatic Telegram transport.
