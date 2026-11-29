"""Small independent cycle record: never restored from the robot database."""
import argparse
import json
import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parent


def path_for(db_path=None):
    if os.environ.get('RUNNER_TEMP'):
        return Path(os.environ['RUNNER_TEMP']) / 'robot-cycle-safety.json'
    return Path(str(db_path or ROOT / 'agent_data.db') + '.cycle-safety.json')


def read(path=None):
    try:
        value = json.loads(Path(path or path_for()).read_text())
        return value if isinstance(value, dict) else {}
    except FileNotFoundError:
        return {}
    except (ValueError, OSError):
        # An unreadable record cannot grant permission to reuse failed code.
        return {'fallback_failures': 2, 'save_failures': 2}


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(value, stream)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


SAVE_PAUSED = 'Robot save avvatledu — auto-fix chestondi; messages aapanu'
SAVE_RECOVERED = 'Save malli pani chestondi ✅'


def paused(db_path=None):
    return int(read(path_for(db_path)).get('save_failures', 0)) >= 2


def send_notice(text):
    import message_diet
    import notify
    configured, token, chat_id = notify._telegram_configured()
    if not configured:
        return False
    return message_diet.dispatch(text + '\nNext: /health chudandi.',
        lambda value: notify._post(token, chat_id, value), kind='urgent')


def record_save(outcome, mode, revision='', path=None, send=None):
    path = path or path_for()
    state = read(path)
    was_paused = int(state.get('save_failures', 0)) >= 2
    if outcome == 'success':
        state['save_failures'] = 0
        if mode == 'fallback':
            state['fallback_failures'] = 0
    elif outcome in {'failure', 'cancelled'}:
        state['save_failures'] = int(state.get('save_failures', 0)) + 1
        if mode == 'fallback':
            state['fallback_failures'] = int(state.get('fallback_failures', 0)) + 1
    else:
        return state  # Gate skipped: no save attempt, no failure.
    state['last_mode'] = mode
    state['last_revision'] = revision
    notice = None
    if not was_paused and int(state['save_failures']) >= 2:
        notice = SAVE_PAUSED
    elif was_paused and outcome == 'success':
        notice = SAVE_RECOVERED
    # Reserve the transition before delivery; ambiguous delivery never repeats.
    write(path, state)
    if notice:
        (send or send_notice)(notice)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outcome', required=True)
    parser.add_argument('--mode', default='current')
    parser.add_argument('--revision', default='')
    args = parser.parse_args()
    record_save(args.outcome, args.mode, args.revision)


if __name__ == '__main__':
    main()
