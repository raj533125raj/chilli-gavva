"""Classify a failed step from its own output; persist fixed labels, never raw log text."""
import hashlib
import re


def classify(step, output):
    import run_failure
    step = step if step in run_failure.STEPS else 'workflow'
    text = str(output)[-256*1024:]
    low = text.lower()
    if step == 'save' and re.search(r'fail|error|reject|denied|could not|fatal:', low):
        kind = 'save_error'
    elif re.search(r'(?m)^(?:FAIL|ERROR):\s|AssertionError:|FAILED \(failures=', text):
        kind = 'test_fail'
    elif re.search(r'time limit|timed out|timeout after|step stopped before it finished', low):
        kind = 'time_limit'
    elif re.search(r'HTTP(?: Error)? (?:429|50[234])\b|URLError:|connection (?:reset|refused)|temporary failure in name resolution', text, re.I):
        kind = 'api_down'
    else:
        kind = 'unknown'
    action = {'test_fail': 'existing_test_repair', 'time_limit': 'last_green_retry',
              'api_down': 'retry_next_run', 'save_error': 'existing_save_recovery',
              'unknown': 'owner_check'}[kind]
    return dict(step=step, kind=kind, action=action)


def record(state_path, step, output, summary):
    import run_failure
    document = run_failure.state_document(state_path)
    facts = document.get('operational_health')
    if not isinstance(facts, dict):
        facts = document['operational_health'] = {}
    diagnosis = classify(step, output)
    diagnosis['summary_hash'] = hashlib.sha256(summary.encode()).hexdigest()
    import safety_book
    diagnosis['code'] = safety_book.code_of(diagnosis['step'], str(output) + '\n' + summary)
    facts['red_diagnosis'] = diagnosis
    run_failure.write_state(state_path, document)
    return diagnosis


def for_summary(state_path, summary):
    import run_failure
    facts = run_failure.state_document(state_path).get('operational_health') or {}
    if not isinstance(facts, dict):
        return None
    saved = facts.get('red_diagnosis') or {}
    if not isinstance(saved, dict):
        return None
    digest = hashlib.sha256(summary.encode()).hexdigest()
    if saved.get('summary_hash') == digest and saved.get('step') in run_failure.STEPS:
        expected = {'test_fail': 'existing_test_repair', 'time_limit': 'last_green_retry',
                    'api_down': 'retry_next_run', 'save_error': 'existing_save_recovery', 'unknown': 'owner_check'}
        if expected.get(saved.get('kind')) == saved.get('action'):
            return saved
    return None
