"""Honest product-copy rules shared by writers, rewrites and the council."""
import re

RULES = """Product copy requirements:
Never invent credentials, expert endorsement, reviews, results or technical features.
A printable/PDF cannot sync calendars, send reminders, or automate workflows.
Do not claim a resolution or other specification without evidence from actual files.
Return clean buyer copy only: no meta-commentary, edit notes, revision explanations or instructions to an editor.
State FILE FORMAT (PDF, XLSX, DOCX, Markdown/CSV as applicable), a concrete page/sheet count,
ORIENTATION (portrait or landscape; for screen-only templates state screen layout),
WHAT'S INSIDE (named pages/sheets and useful fields), LICENSE (personal use), and
DELIVERY (instant download). These are a build plan: do not pretend files exist yet.
PRICE: [amount] (owner sets it). Never write a money amount.
Preserve the actual product and supported builder; do not invent features to fill missing details.
"""
META = re.compile(r'(?i)^\s*(?:\*\*)?(?:here(?:\'s| is) (?:the |your |a )?(?:revised|updated|clean|final)|'
                  r'(?:editor(?:ial)?|edit|revision|rewrite) notes?\s*:|note to (?:editor|designer)\s*:|'
                  r'changes? made\s*:|i (?:have |\'ve )?(?:revised|rewritten|removed|updated)\b)')
EDIT = re.compile(r'(?is)\[(?:edit|editor|rewrite|revision|note to editor)\s*:[^\]]*\]')
CLAIMS = (
    ('invented authority claim', re.compile(r'(?i)\b(?:designed|created|developed|approved|endorsed) by\b[^.\n]{0,100}\b(?:experts?|educators?|professionals?|specialists?)\b')),
    ('unsupported resolution specification', re.compile(r'(?i)\b\d[\d,]*\s*dpi\b')),
    ('unsupported printable automation', re.compile(r'(?i)\b(?:syncs?|synchroni[sz]es?)\b[^.\n]{0,60}\bcalendar\b|\b(?:automatic(?:ally)?|automated)\s+(?:reminders?|notifications?|calendar sync)\b')),
)


class DraftRejected(ValueError):
    pass


def clean(text):
    from listing_fields import MONEY_PATTERNS
    value=re.sub(r'^\s*```(?:markdown|text|md)?\s*\n','',str(text or '').strip(),flags=re.I)
    value=re.sub(r'\n```\s*$','',value)
    for pattern in MONEY_PATTERNS:
        value=pattern.sub(lambda match: re.match(r'^\s*',match.group(0)).group(0)+'[amount]'
                          + re.search(r'\s*$',match.group(0)).group(0),value)
    lines = [line for line in value.splitlines() if not META.search(line)]
    value = EDIT.sub('', '\n'.join(lines)).strip().strip('`').strip()
    import draft_labels   # P1-B-1: '**WHAT'S INSIDE:**' / '## How To Use' -> the fixed labels; words unchanged
    import brain_duty
    return draft_labels.normalize(brain_duty.fix_spelling(value))


def validate(text, metadata=True):
    from draft_titles import health_reasons
    reasons = health_reasons(text) + [reason for reason, pattern in CLAIMS if pattern.search(text or '')]
    if any(META.search(line) for line in str(text or '').splitlines()) or EDIT.search(text or ''):
        reasons.append('meta-commentary or edit notes')
    if not metadata:
        return reasons
    if not re.search(r'(?i)\b(?:PDF|XLSX|DOCX|Markdown|CSV)\b', text or ''):
        reasons.append('missing file format')
    if not re.search(r'(?i)\b[1-9]\d*\s*(?:pages?|sheets?|tabs?)\b', text or ''):
        reasons.append('missing concrete page or sheet count')
    if not re.search(r'(?i)\b(?:portrait|landscape|screen layout)\b', text or ''):
        reasons.append('missing orientation')
    if not re.search(r"(?im)^\s*(?:\*\*)?WHAT['’]?S INSIDE\s*:\s*\S.{8,}", text or ''):
        reasons.append('missing named contents')
    if not re.search(r'(?i)personal[- ]use', text or ''):
        reasons.append('missing personal-use license')
    if not re.search(r'(?i)instant download', text or ''):
        reasons.append('missing instant-download delivery')
    return reasons


def prepare(text, topic, ask, extra_validate=None):
    """Clean, reject with precise reasons and request at most one real rewrite."""
    candidate = clean(text)
    reasons = validate(candidate) + (extra_validate(candidate) if extra_validate else [])
    if reasons:
        reply = ask('Rewrite the product draft once. Fix these validation failures: ' + '; '.join(reasons)
                    + '\n' + RULES + '\nTopic: ' + str(topic) + '\nDraft:\n' + candidate)
        if not reply:
            raise DraftRejected('; '.join(reasons))
        candidate = clean(reply)
        reasons = validate(candidate) + (extra_validate(candidate) if extra_validate else [])
        if reasons:
            raise DraftRejected('; '.join(reasons))
    return candidate
