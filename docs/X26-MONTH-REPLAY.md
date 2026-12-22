# Thirty-day owner message replay

The replay uses one temporary database across thirty dated days, the real card builder, shared send ledger, saved GitHub failure reports and recovery state machine. Its only message transport records text locally. No Telegram or GitHub API request is made.

Covered: normal days, three AI-down days, a three-day save incident, a three-day GitHub red incident, recovery, all Sundays, night sales, quiet-hour alarm messages, and each scheduled card attempted twice.

Assertions: sixty morning/evening cards, every card at most 3800 characters, no duplicate delivery within a dated day, one save incident message plus one fixed message, one GitHub failure message plus one fixed message, and quiet hours reserved for actual failure alarms.

Found and fixed: save and GitHub incidents could remind every day without recovery. They now stay one incident until recovery; a later new incident can alert again. Routine urgent updates such as sale/listing notices now wait during quiet hours. Actual failure alarms remain allowed. Held details remain in the normal card queue.

Two old assertions explicitly expected a repeat after a day. They were updated for X26-O's one-incident requirement. The GitHub regression also verifies recovery and a fresh subsequent incident, and the save regression still verifies held details and a new incident after a fix.

Validation: Ran 134 tests in 55.623s OK: thirty-day replay, original diet/quiet/receipt/save-incident/run-failure suites, extended failure-alert regressions, and mandatory guards.
