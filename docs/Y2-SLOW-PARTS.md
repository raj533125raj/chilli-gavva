# Where the seconds of one robot run go (Y2-C-2, 26 December 2026)

**How it was measured**

- "GitHub" = the public run pages of the repository (api.github.com, read 26 December 2026): 44 finished runs of 25 and 26 December. Middle value and longest value.
- "Mac" = `tools/workflow_rehearsal.py` with 12 finished practice packs, no network, two rounds in a row, a stopwatch in every program. The robot has more packs, so parts that grow with every pack are larger there.
- The inside of a GitHub step cannot be seen from outside (the logs need a login). Where the Mac does not explain the GitHub seconds, this page says "not checked".
- In the rehearsal every program starts with an empty practice database. Work that only happens because of that is left out here.

A run took 486 s in the middle. The goal is 240 s.

| Step (owner) | GitHub middle / longest | Slowest parts and exact cause | What helps |
|---|---|---|---|
| Gumroad autolist and free traffic (Y6) | 118 / 322 s | 1. `db_crypt.py pack-products` packs and compresses every product file again (Mac 3.6 to 9 s), the second time in the same run. 2. `cowork_channel.queue` → `robot_day`: `_all_specs`, `planner_2027_shop.specs` and `app_packs.specs` are each worked out twice (1.4 of 1.6 s of the script on the Mac). 3. Answers of Gumroad and other sites, one after the other: not checked. | 1: skip when no product file changed since the step "Pack private products". 2: work the lists out once per run. 3: print the seconds of each part of `gumroad_autolist.main` once, without names. |
| Build product files (lead, Y6) | 75 / 187 s | 1. `selltest_doctor.kit_ok` opens every finished pack in every new process: text checks, truth check, zip and pictures (Mac 0.29 s a pack). It is asked by `complete_missing_kits` and by `pending`. 2. Once a day `design_check.daily` (Mac 47.8 s for 12 packs). 3. Once a day `sheet_check.daily` (Mac 6.6 s for 12 packs). | 1: remember the fingerprint of a kit that passed; look again only when a file or a rule changed. 2 and 3: a few packs in each run instead of all in one run. |
| Save state (Y1) | 61 / 113 s | 1. `backup_check.py` decrypts and unpacks all products again (Mac 2.4 s). 2. `secret_guard.py --save` for the second time in the run (Mac 0.6 s). 3. Upload of the product archive and `git push`: not checked. | 1: compare fingerprints when the archive did not change. |
| Update the alarm Worker (Y5) | 40 / 53 s | A second full save in every run: database, guard, backup check, commit and push. Proof: of the last 100 robot commits on the public page, 50 are "private alarm rollback state", one after every normal save. | Already repaired in this code (`deploy_worker.content_mark`: a second save only when something new was written). Not live yet. |
| Run tests first (Y2) | 27 / 3776 s | 1. `test_secret_guard` 6.0 s. 2. `test_atomic_saved_state` 3.2 s. 3. `test_message_diet` 2.8 s. The long value was the full test set inside a robot run. | The full set no longer runs inside a robot run (Y2-A). Guard: docs/Y2-HANDOFF-guard.patch. |
| Telegram inbox (Y3) | 24 / 56 s | On the Mac 0.1 s without network, so nearly all of it is waiting for Telegram and other answers. Which ones: not checked. | Print the seconds of each part once, without texts. |
| Run one agent cycle (Y5) | 21 / 60 s | 1. `secret_guard.scrub_text`, 5,301 calls (0.7 s). 2. `cubes.load_registry` reads and checks all cube files 27 times (0.55 s). 3. `scout.run_scout` (0.4 s). The rest is AI and web answers: not checked. | 2: read the cube files once per process. |
| Install test dependencies (Y2) | 16 / 32 s | pip, the package list and two packages were fetched in every run. | Done: finished tools are kept in a cache and copied. Seconds: only a real run can show them. |
| Pack private products (Y1) | 16 / 21 s | 1. Compressing everything (2.0 of 3.3 s). 2. Decrypting the old archive only to compare (0.8 s). 3. Checking the archive. This happens also when nothing changed. | Keep a fingerprint of the product files from "Unpack private products"; the same fingerprint means: say so and stop. |
| Check for approved product builds (Y6) | 14 / 20 s | One cause: `product_pipeline.pending` runs `kit_ok` for every pack ever built, also for those recorded as ready. | docs/Y2-HANDOFF-waiting.patch: 3.4 s → 0.03 s with 12 packs, same answer. |
| Secret guard (report) (Y5) | 11 / 16 s | 1. `scan_text` line by line: 4.2 of 5.4 s. 2. Product zips: 1.5 s. | docs/Y2-HANDOFF-guard.patch: 8.2 → 3.5 s, no planted fake was missed. |
| Unpack private products (Y1) | 8 / 11 s | Decrypt (0.5 s), check (0.2 s), write the files (0.3 s). | Nothing doubled was found. |

## Three things to know

- **`secret_guard` in a strange repository:** when the folder has no `.git` of its own but lies inside another git repository (a home folder can be one), the guard finds no file and says "clean". The robot's real folder has its own `.git`, so it is not touched. For Y5.
- **`git apply` in a strange repository** says "fits" to a change that does not fit. docs/Y2-HANDOFF-apply.patch repairs `improver` (Y4) and `coder` (lead).
- **Same work in one run:** product files are compressed twice, the products are decrypted three times or more, and the finished packs are fully checked in at least two programs. These three cost the most after the network.
