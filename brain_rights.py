"""brain_rights.py - what each of the 84 may do. Everything else is refused and written down.

An AI answer is only text: no role can run a command from it. These lists say what the CODE may do in the name of a role, so that a mistake
or an attack text in a review, a web page or a voice note cannot turn a reader into a seller.
"""
import brain_trace

ACTIONS = ('read', 'write_text', 'judge', 'build_file', 'queue_work', 'list_product', 'change_listing', 'post_public', 'ask_owner', 'decide_draft', 'switch', 'propose')
_TEAM = {'control': ('read', 'judge'), 'improve': ('read', 'judge', 'propose'), 'product': ('read', 'write_text', 'judge'), 'marketing': ('read', 'write_text'), 'after': ('read', 'write_text', 'judge')}
_EXTRA = {
    'manager': ('queue_work', 'decide_draft', 'ask_owner'), 'board': ('queue_work', 'decide_draft', 'ask_owner'), 'gates': ('queue_work', 'ask_owner'), 'clock': ('queue_work',),
    'desk': ('ask_owner', 'switch', 'decide_draft'), 'approvals': ('ask_owner', 'decide_draft'), 'approver': ('ask_owner', 'decide_draft'), 'reporter': ('ask_owner',), 'status': ('ask_owner',),
    'secrets': ('ask_owner',), 'scanner': ('ask_owner',), 'limits': ('ask_owner',), 'router': ('ask_owner',), 'doctor': ('queue_work', 'ask_owner', 'propose'), 'proposals': ('propose', 'ask_owner'),
    'trends': ('propose', 'queue_work'), 'niches': ('propose', 'queue_work'), 'rivals': ('queue_work',), 'writer': ('queue_work',), 'critic': ('queue_work',), 'last_gate': ('queue_work', 'decide_draft'),
    'packer': ('build_file', 'list_product'), 'updater': ('build_file', 'change_listing', 'queue_work'), 'title': ('change_listing',), 'description': ('change_listing',), 'price': ('propose',),
    'pins': ('build_file', 'post_public'), 'pin_plan': ('post_public',), 'channel': ('post_public',), 'memes': ('post_public',), 'bundles': ('build_file', 'propose'), 'samples': ('build_file',),
    'refunds': ('ask_owner',), 'support': ('ask_owner',), 'review_watch': ('ask_owner', 'queue_work'), 'community': ('propose',), 'outreach': ('propose',), 'affiliates': ('propose',),
}
_BUILDERS = ('layout', 'style', 'dates', 'pdf', 'sheet', 'document', 'page_pictures', 'cover', 'previews', 'examples', 'reels', 'captions', 'variants')
# the robot's task kinds (workforce) and who hands them on
KIND_ROLE = {'plan': 'manager', 'research': 'rivals', 'draft': 'writer', 'rewrite': 'writer', 'review': 'critic'}
FOLLOWS = {'plan': {'research'}, 'research': {'draft'}, 'draft': {'review'}, 'rewrite': {'review'}, 'review': {'rewrite'}}


def allowed(role):
    import brain_roster
    row = brain_roster.BY_ID.get(role)
    if not row:
        return set()                                       # an unknown name may do nothing
    return set(_TEAM.get(row[1], ('read',))) | set(_EXTRA.get(role, ())) | ({'build_file'} if role in _BUILDERS else set())


def may(role, action, item=None, db_path=None):
    """True, or False and one row in the diary. An action without a name in ACTIONS is refused as well."""
    if action in ACTIONS and action in allowed(role):
        return True
    brain_trace.note(role or 'unknown', False, item, 'refused_action', db_path=db_path)
    return False


def follow_ups(kind, items, db_path=None, item=None):
    """Only the next steps that belong to this kind of work. A kind without a list (recipes of the owner) is left as it is."""
    if kind not in FOLLOWS:
        return items
    # the same work again only as "not today" (supply): it must carry its later date, or an attack could make a task repeat itself for ever
    kept = [row for row in items if row.get('kind') in FOLLOWS[kind] or (row.get('kind') == kind and (row.get('payload') or {}).get('not_before'))]
    if len(kept) < len(items):
        brain_trace.note(KIND_ROLE[kind], False, item, 'refused_action', db_path=db_path)
    return kept if may(KIND_ROLE[kind], 'queue_work', item, db_path) else []


def refused(db_path=None, now=None, days=7):
    """[(role, how often)] of the last days."""
    return brain_trace._ask("SELECT role, COUNT(*) FROM brain_trace WHERE reason='refused_action' AND ts>=? GROUP BY role ORDER BY 2 DESC", (brain_trace._since(days, now),), db_path)
