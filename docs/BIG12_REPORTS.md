# Reports and the owner's decision clock

The daily card uses the alarm's successful-run age. If unavailable, it reads the
restored run-failure cache's saved successful-run timestamp. A dispatch timestamp
is never treated as a successful run. Without either record, the card states
exactly which timestamp is missing. Button medians use recorded press-to-result
measurements only; without recent results the card says so and offers /buttontest.

With auto-approval ON and no owner pause, every product draft reaches a decision
at twenty-four hours. Passing unique drafts can be approved within the owner's
chosen daily approval limit. Duplicates, incomplete reviews, unreliable repeated
scores and drafts over that limit are rejected with a reason instead of waiting
indefinitely. There is no later escape that exceeds the owner's daily limit.
The owner can keep auto-approval OFF or pause the robot; those choices still win.
Previously decided owner approvals are untouched. Scout proposals keep their
separate archive policy.

Rejected buyer checks use short buyer words, while internal review records remain
available for diagnosis. Missing optional OpenRouter, FreeLLMAPI and GitHub Models
setup appears once in the weekly report rather than on every daily card. Actual
configured provider failures still appear in daily diagnostics.

Old tests that required seventy-two-hour waiting, indefinite duplicate/revise
waiting, or the literal word 'unknown' were updated to the new owner requirement.
Approval caps, checker refusals, owner switches, exact UTC boundaries and genuine
measurement assertions remain tested.
