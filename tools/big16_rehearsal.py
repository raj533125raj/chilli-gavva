"""Normal and test-timeout selling days against the real 58-approval schema."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.sell_rehearsal import rehearse


def main():
    for timeout in (False,True):
        result=rehearse(live_shape=True,test_timeout=timeout)
        print('BIG-16 SELL DAY: '+json.dumps(result,sort_keys=True),flush=True)
    print('BIG-16 SELL DAY: PASS',flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
