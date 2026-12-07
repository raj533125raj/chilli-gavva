"""Check instant-reply readiness; enable/disable only with an explicit command."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def check(call=None, source_version=None):
    import always_on
    import deploy_worker
    call=call or always_on.call
    state=call('/status')
    mode=call('/telegram-mode')
    expected=source_version or deploy_worker.source_version()
    latest=isinstance(state,dict) and state.get('code_hash') == expected
    return dict(latest=latest,queue=isinstance(mode,dict) and mode.get('ok') is True,
                enabled=isinstance(mode,dict) and mode.get('enabled') is True,
                telegram=isinstance(state,dict) and state.get('telegram_token_ok') == 'yes')


def main(argv=None, call=None):
    import always_on
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--enable',action='store_true')
    group.add_argument('--disable',action='store_true')
    args=parser.parse_args(argv)
    call=call or always_on.call
    facts=check(call)
    if args.enable or args.disable:
        if not facts['latest'] or not facts['queue'] or not facts['telegram']:
            print('Instant setup ready kaaledu; mode marchaledu.\nNext: Cloudflare token lo Workers Scripts:Edit permission check cheyandi.')
            return 2
        result=call('/telegram-mode',dict(enabled=args.enable))
        if not isinstance(result,dict) or result.get('ok') is not True or result.get('enabled') is not args.enable:
            print('Instant mode confirm kaaledu.\nNext: setup check malli run cheyandi.')
            return 2
        facts['enabled']=args.enable
    print('Door bell code: '+('latest' if facts['latest'] else 'update pending'))
    print('Telegram queue: '+('ready' if facts['queue'] and facts['telegram'] else 'check pending'))
    print('Instant replies: '+('ON' if facts['enabled'] else 'OFF'))
    print('Next: '+('Telegram lo /status pampandi.' if facts['enabled'] else 'Ready ayyaka --enable run cheyochu.'))
    return 0 if all(facts[k] for k in ('latest','queue','telegram')) else 2


if __name__=='__main__':
    raise SystemExit(main())
