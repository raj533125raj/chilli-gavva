# Two failures at once

30 December 2026. Played with `python3 tools/safety_pairs.py`: the real steps of the workflow, a fake outside world, patches y2, y3 and y6 in.

200 of 200 random pairs end well. Half broke two steps of the same run, half one step now and one in the next run.
In 160 of the 200 both steps were really used; in the other 40 one of them was asleep in that run, so those test only one failure.
Every time the first normal run after it was good again. No button press lost, nothing said twice, the saved database whole.

Not shown: failures of the real services, and three or more failures at once.
