# Auto-fix — owner guide

Robot kotha code lo test fail aithe ade run lo paatha manchi code tho cycle
continue chestundi. Ivaalti database, Drafts, Packs mariyu approvals alage untayi.
Meeru alert ni worker lo copy cheyakkarledu.

Kotha code lo oka test fail ayyindi. Robot paatha manchi code tho nadusthondi — meeru emi cheyakkarledu. Auto-fix try chestondi.
Next: /health chudandi.

Auto-fix try chestondi; meeru emi cheyakkarledu. Next: /status

Robot problem ni gurthinchindi; safe code check chesthundi. Next: /health

Auto-fix poorthi kaaledu; robot safe code check chesthundi. Next: /health

Auto-fix ki lead check kavali. Robot manchi code tho nadusthondi. Next: /status

Kotha code same step lo rendu cycles fail aithe, mundu Save pass ayina code
record unte robot code changes ni thirigi teesesthundi. Database, Packs mariyu
approvals ni thakadu. Oka code commit ki okasare; revert ni malli revert cheyadu.

Ade problem notice 24 hours lo okasari matrame vastundi. Fix ayyaka:

Auto-fix pani chesindi ✅
Next: /health chudandi.

Robot full suite, 12 actual Packs, 3 UTC clocks tests pass ayina proof chustundi.
PR current commit same undali; patch 5 files / 200 changed lines lopala undali.
Secrets, workflow, deployment, private state mariyu test runner changes automatic
merge avvavu. Ee checks anni pass aithe small safe fix automatic ga merge avutundi.
Leka PR open ga untundi; lead review chestaru. Owner ki Merge button pressure ledu.
Problem ki maximum 3 attempts. Already exhausted problem malli start avvadu.

Paatha messages nundi button pampithe ee compact replies undochu:

Fix tests pass ayyayi; robot check chestondi. Next: /status

Ee button paathadi. Next: /status

Ee fix already close leda merge ayyindi. Next: /status

## Offline drill

Reduced offline drill full parity proof ani claim cheyadu. Adi code ni temporary
folder lo break chesi, real detection / proposal / focused tests run chesi,
proof leni PR open ga undani check chestundi. Full parity separate ga run avutundi.

| # | Drill | Problem | Evaru check chestaru |
|---|-------|---------|----------------------|
| 1 | `import_error` | Import crash | **Robot**, full proof tarvata merge |
| 2 | `failing_test` | Wrong product result | **Robot**, full proof tarvata merge |
| 3 | `timeout` | Code timeout | **Robot**, full proof tarvata merge |
| 4 | `syntax_error` | Code syntax error | **Robot**, full proof tarvata merge |
| 5 | `control_copy` | Workflow copy incomplete | **Lead**, review kavali |
| 6 | `bad_workflow_step` | Workflow command wrong | **Lead**, review kavali |
| 7 | `flaky_test` | One failure then pass | **Evaru vaddu**, quiet retry |
| 8 | `money_string` | Public copy guard failure | **Robot**, full proof tarvata merge |
| 9 | `broken_builder` | Builder crash | **Robot**, full proof tarvata merge |
| 10 | `plugin_none` | Command reply missing | **Robot**, full proof tarvata merge |

Local check: `python3.11 tools/autofix_drill.py`.
Technical review details: `docs/robot-fix-runbook.md`. Passwords, tokens mariyu
private API details chat lo pampakandi.
