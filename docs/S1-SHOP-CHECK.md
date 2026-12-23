# S1-SHOP-CHECK: why the card said "0/25 ready"

Counted on 16 listings the robot itself made in a 9-day simulated shop (`tools/supply_sim.py`): 11 packs and 5 free samples.
The real Gumroad shop was not read (no login used here), so the real counts will come from the next evening card.

| kind | reason | listings | real defect or a check that can never pass? | what was done |
|---|---|---|---|---|
| pack | no free sample link | 6 of 11 | can never pass: no sample of that pack exists | asked only when a live sample exists; then the link is required |
| free sample | no free sample link | 5 of 5 | can never pass: a sample has no sample of itself | must link to its full pack instead, and cost nothing |
| free sample | name cannot be checked | 5 of 5 | can never pass: the check looked in the wrong folder | read from the sample's own folder |
| free sample | no cover, square picture, previews | 5 of 5 | real defect | its own checked pictures are added, inside the 3-a-day limit |
| free sample | name cut in a word ("... Spreadsheet for F") | 2 of 5 | real defect | whole words only; live ones are renamed on the same path |
| bundle | files not found, sample link | not in this run | can never pass | own folder, no sample, its members' real covers |
| bundle | text lacks who / how / format / FAQ | not in this run | real defect | added; the bundle text repair also could never find its link, fixed |

After the fix, before any repair: 11 of 11 packs ready, 0 of 5 samples ready (only the real picture and name defects remain).
A listing with a wrong name, no pictures, no price or an empty text still fails in every kind (`tests/test_s1_b_shop_check.py`).
Products whose files are not on the robot stay "not ready", because their name cannot be checked. The card names the top reason and its count.
