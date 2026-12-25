# Would the short lane have been enough?

The last 40 real changes, against a map of 831 test files (147 minutes of work).

- Changes that need all tests: 1.
- Work of the others in the middle: 111 minutes of 147.
- Tests written or changed together with the code: 21. Not found by the map alone: 0.
- Tests that import a changed file but were not chosen: 0.

What this means, in plain words:

- The short lane is safe: in these 40 changes it missed nothing that can be seen from the file record.
- It is not short yet. 166 test files (104 of the 147 minutes) are chosen for almost every change, because they play the
  whole shop and really open almost every file. 26 of them take over a minute each: 67 minutes together.
- So the lane saves about a quarter of the work. It gets shorter only when those 26 files get faster (path B), not by leaving them out.
- Limit of the record: a test that only asks "is this file there?" about a missing file is not seen. All tests run once a night for that.
- Measured without the shared folder of finished packs. Not checked: the 12-minute goal on GitHub's own machines.

| Change | Files | Tests in the lane | Work (min) | Own tests | Possible misses |
|---|---|---|---|---|---|
| 47d6b7543 | 5 | 351 | 122 | 1 | - |
| 45ac23790 | 10 | 546 | 140 | 3 | - |
| 0b821c5ba | 7 | 390 | 123 | 2 | - |
| 077bde7cc | 1 | 288 | 128 | 0 | - |
| a3d3c026a | 12 | 361 | 119 | 0 | - |
| 77f786f27 | 4 | 212 | 108 | 1 | - |
| fcf39ec1b | 7 | 168 | 105 | 0 | - |
| 8e2a3c04a | 2 | 211 | 108 | 1 | - |
| 0e5adbe5a | 13 | 202 | 109 | 1 | - |
| 55dcddddc | 4 | 197 | 109 | 0 | - |
| ffe0ce147 | 9 | 341 | 115 | 2 | - |
| 158e75fb3 | 235 | 199 | 109 | 0 | - |
| 5cf5bf7f2 | 4 | 193 | 108 | 0 | - |
| 553c4c5c0 | 21 | 273 | 112 | 0 | - |
| 09230af8f | 5 | 267 | 111 | 2 | - |
| 6f83b2851 | 5 | all: core file: tests/u6_store.py | 147 | 0 | - |
| 07d8adb1d | 6 | 357 | 114 | 0 | - |
| 1f45bfe55 | 5 | 360 | 121 | 0 | - |
| 1229489e5 | 5 | 168 | 105 | 0 | - |
| 7a397428b | 1 | 195 | 108 | 0 | - |
| 8c7804c93 | 2 | 283 | 109 | 0 | - |
| 7239275bf | 3 | 229 | 111 | 0 | - |
| 4d494622a | 1 | 204 | 108 | 0 | - |
| b0a6b7c4b | 3 | 222 | 109 | 0 | - |
| ce18c0849 | 4 | 309 | 112 | 0 | - |
| e62a33148 | 12 | 391 | 123 | 4 | - |
| 52ed8367d | 2 | 277 | 112 | 0 | - |
| 7d10fcc09 | 1 | 167 | 105 | 0 | - |
| 939997da6 | 7 | 328 | 115 | 0 | - |
| 89e82ccaa | 8 | 388 | 127 | 0 | - |
| 29f7bad44 | 3 | 272 | 112 | 1 | - |
| 1937e6ea9 | 1 | 175 | 105 | 0 | - |
| 29d6b2a8d | 352 | 267 | 112 | 0 | - |
| 9831782a4 | 2 | 202 | 109 | 0 | - |
| ba6a858cc | 2 | 175 | 105 | 0 | - |
| 6e4a068a8 | 6 | 285 | 110 | 2 | - |
| 96aeb8912 | 2 | 278 | 109 | 0 | - |
| b94d9d138 | 2 | 174 | 105 | 0 | - |
| ee6d37ca5 | 5 | 265 | 112 | 1 | - |
| aef115e4a | 7 | 327 | 120 | 0 | - |
