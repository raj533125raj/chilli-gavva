# Robot cubes

`/cubes` sends pages of at most five lines, using actual `workforce.AGENTS`,
registered marketing runner functions, the marketing captain and Instagram draft/API functions.
Planned pack names and office exports are excluded from this robot interface.
`/cube <id> on|off` writes the existing operational switch. This does not enable
an independent publishing switch or bypass approval, pause, caps or quality gates.

Only the configured owner can use the plugin. Changes require a slash command,
record prior/new state, owner and UTC time in `robot_cube_audit`, and offer
`/cube <id> undo`. Undo is transactional and refuses a switch changed elsewhere.
The latest un-undone change is restored, and undo itself is also logged.
No command or button deletes/archives a cube. Old deletion callbacks are ignored;
old on/off callbacks pass through the same owner-checked plugin and audit path.

The underlying shared registry/office export helpers retain their interface.

Final parity exposed the week replay's obsolete one-long-message expectation.
The test now requires the complete actual roster and states, five-line pages,
and no deletion/planned-agent text, through the real inbox transport. Its old
message-count assertion contradicted this job's explicit size/roster requirements.
