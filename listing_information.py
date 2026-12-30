"""Evidence-only buyer details for existing listings, through the shared repair ledger."""
import re
import zipfile


def plan(product, folder, live=()):
    if not str(product.get('name') or '').strip():
        return {}
    import claim_check
    import draft_quality
    import file_facts
    import listing_truth
    try:
        facts = file_facts.read(folder)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return {}
    plain = listing_truth._plain(product.get('description'))
    expected = [file_facts.file_line(n, facts) for n in facts.get('buyer_files', [])]
    if not expected:
        return {}
    if ('what you get' in plain.casefold() and plain.count('Q:') >= 3
            and all(listing_truth._plain(line) in plain for line in expected)
            and all(line in plain[:900] for line in file_facts.intro(facts)[1:])):   # S1-D-1: the first 3 lines
        return {}
    facts['delivered'] = file_facts.delivered(product)
    text = file_facts.description(facts)
    # Y6: every line of our text stands on the page already (a short text has fewer than three questions): nothing is missing. Without this a true
    # sentence the owner had added by hand was taken away again.
    if all(listing_truth._plain(line) in plain for line in text.splitlines() if line.strip()):
        return {}
    import listing_description
    _, dropped = claim_check.check(text, facts)
    peers = [p for p in live if str(p.get('id')) != str(product.get('id'))]
    if (dropped or listing_description.UNSUPPORTED.search(text) or draft_quality.validate(text, metadata=False)
            or listing_truth.check(str(product.get('name') or ''), text, facts, peers, facts['delivered'])):
        return {}
    # Preserve the existing sample and cross-sell links using the same truth
    # repair builder. They name other products and are outside this pack's facts.
    import listing_repairs
    import listing_crosssell
    old = str(product.get('description') or '')
    description = listing_repairs._html(text)
    sample = [a for a in re.findall(r'<a\s[^>]*>[^<]*</a>', old) if 'sample' in a.lower()]
    if sample:
        description += '\n<p>' + sample[0] + '</p>'
    cross = listing_crosssell.LINE_RX.search(old)
    if cross:
        description += '\n' + cross.group(0).strip()
    return {'description': description}
