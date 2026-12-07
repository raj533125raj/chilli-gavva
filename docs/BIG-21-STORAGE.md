# Storage evidence, 7 December 2026

The development branch contains the six-save migration and corrected Release upload negotiation. The live main observed at e9c013d2ab8da7d6b968ca2984f7c2120fddf214 still has the older transport and three-save implementation. Therefore a live switch cannot honestly be claimed before the lead deploys the pending code. No push or workflow dispatch was made by this job.

Read-only GitHub evidence:

- [Successful live run 1486](https://github.com/raj533125raj/chilli-gavva/actions/runs/47823274247), job 146642990716, completed 7 December 12:51 UTC. Its Save state step ran 12:50:21–12:50:59 UTC. The log executes state_store.py prepare-save but the old implementation suppresses the specific failure; it prints no successful Release counter.
- The [live pointer](https://github.com/raj533125raj/chilli-gavva/blob/e9c013d2ab8da7d6b968ca2984f7c2120fddf214/products.version) has mode parts, dual true, successful_saves 0 and size 174458608 bytes. It has no release_ok/release_error fields. The read-only robot-state Release response had ID 462079192 and no assets.
- The live workflow already grants contents: write and passes GITHUB_TOKEN to Save state. The configured asset size is below GitHub's 2 GB limit. Its upload URL matches the official uploads.github.com release URL. The old binary POST requests an octet-stream response; the corrected branch requests JSON metadata, uses a streamed body and a longer upload timeout, and recovers incomplete starter assets. The old silent log cannot prove which failure occurred; permission failure is not invented.

Offline proof uses the real official-transport client with fake GitHub, actual encrypted-fixture bytes and committed pointer/database pairs. Output from the completed focused run:

```
Ran 48 tests in 8.559s
OK
Storage proof save 1: successful_saves=1 dual=True mode=release
Storage proof save 2: successful_saves=2 dual=True mode=release
Storage proof save 3: successful_saves=3 dual=True mode=release
Storage proof save 4: successful_saves=4 dual=True mode=release
Storage proof save 5: successful_saves=5 dual=True mode=release
Storage proof save 6: successful_saves=6 dual=True mode=release
Storage proof save 7: successful_saves=7 dual=False mode=release
Storage proof save 8: successful_saves=8 dual=False mode=release
```

The proof asserts that the committed parts tree stops changing after save six, and the retained pointer has its exact paired database revision. Outages reset the success streak and retain parts. The new preflight refuses assets at or above 2 GB before contacting GitHub. /health includes Storage: release ✅ with dual progress, or Storage: parts with a bounded reason. The public cached Products field keeps its existing schema.

After deployment, observe six successful saves followed by release-only save seven and an unchanged parts tree. If the count stays zero, the new Save log and /health now identify the safe HTTP/access/upload reason. This live observation is pending deployment, not part of the offline proof.
