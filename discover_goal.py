"""T5-G-1: how far the shop is from Gumroad's own recommendations ('Discover').

Gumroad's public code (app/modules/product/recommendations.rb, read 23 Dec 2026) recommends a product only after that product
has at least one counted sale. The help page did not state a rule, so this is a goal line, never a promise.
"""


def numbers(db_path=None):
    """(listed paid products, how many of them have at least one real sale that was kept)."""
    import gumroad_sales
    import store_write
    listed = {aid for aid, _pid, _title in store_write.targets(db_path)}
    sold = {}
    for row in gumroad_sales.counts(db_path):
        sold[row['id']] = sold.get(row['id'], 0) + int(row['sales'] or 0)
    return len(listed), sum(1 for aid in listed if sold.get(aid, 0) > 0)


def line(db_path=None):
    total, ready = numbers(db_path)
    if not total:
        return ''
    left = total - ready
    return f'Discover: {ready}/{total} products ki sale undi' + (f'; inka {left} sales kavali (prathi product ki 1)' if left else ' ✅')


def evening_line(db_path=None, now=None):
    """Only when the number changed since the last card."""
    import gumroad_autolist as auto
    text = line(db_path)
    return '' if not text or auto.get('discover_goal', '', db_path) == text else text


def mark_reported(db_path=None):
    import gumroad_autolist as auto
    auto.put('discover_goal', line(db_path), db_path)
