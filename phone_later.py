"""phone_later.py - work that an answer asks for but that he must not wait for: the robot run does one step at a time."""
import json

KEY = 'phone_later'


def _samples(db_path, products, now):
    import free_sample
    free_sample.ensure_all(products, db_path)


def _copies(db_path, products, now):
    import selltest_listings
    selltest_listings.ensure_all(products, db_path)


def _buyers(db_path, products, now):
    import buyer_check
    buyer_check.prepare_all(db_path, products)


def _site(db_path, products, now):
    import selltest_site
    selltest_site.prepare(products_dir=products, db_path=db_path)


def _posts(db_path, products, now):
    import post_planner
    import selltest
    post_planner.refresh_ready_plan(selltest.products_root(products), now=now, db_path=db_path)


def _selfcheck(db_path, products, now):
    import telegram_selfcheck
    telegram_selfcheck.run(db_path, now, force=True)


def _month(db_path, products, now):
    import os
    if os.environ.get('CHILLI_TEST') == '1':              # second lock: a rehearsal inside a rehearsal would never end
        return
    if os.environ.get('GITHUB_ACTIONS') != 'true':        # up to four minutes: only on the robot's own machine, never in a quick local run
        return
    import phone_month
    phone_month.measure(db_path, now)


STEPS = {'selfcheck': _selfcheck, 'month': _month, 'samples': _samples, 'copies': _copies, 'buyers': _buyers, 'site': _site, 'posts': _posts}
SELLTEST = ('samples', 'copies', 'buyers', 'site', 'posts')


def waiting(db_path=None):
    import telegram_inbox as inbox
    try:
        saved = json.loads(inbox.get_state(KEY, '[]', db_path))
    except (ValueError, TypeError):
        return []
    return [name for name in saved if name in STEPS] if isinstance(saved, list) else []


def _save(names, db_path):
    import telegram_inbox as inbox
    inbox.set_state(KEY, json.dumps(names), db_path)


def ask(names, db_path=None):
    _save(list(dict.fromkeys(waiting(db_path) + list(names))), db_path)


def run(db_path=None, now=None, products_dir=None):
    """One step. It leaves the list before it starts, so a step that breaks can never stop every following run."""
    import os
    import product_builder
    names = waiting(db_path)
    if not names:
        return ''
    _save(names[1:], db_path)
    STEPS[names[0]](db_path, products_dir or os.environ.get('CHILLI_PRODUCTS_DIR') or product_builder.PRODUCTS_DIR, now)
    return names[0]
