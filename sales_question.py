"""R1-PATH-C: "epati varaku enni sell chesavu" — how many were really sold, how many are live, what stops sales.

A question about a sales COUNT in any everyday spelling is answered from saved facts (no AI, no network, no amounts).
Actions ("sell cheyyi", "pack 3 sell chey"), sale notes ("pack 5 ki 2 sales Etsy") and one-pack or one-period reports
("sales week") keep their old meaning.
"""
import re

# sell / sold / sale(s) and the Telugu "ammu" family (ammav, ammamu, ammaru, ammindha, ammudayyayi, ammakalu, ammesav).
_SOLD = re.compile(r"\b(?:sell|sells|sel|sold|sale|sales|seles|selling|orders?|"
                   r"am+[aeiu](?:v|vu|vaa?|mu|ru|ka+m|kalu|nu|yi|yayi|ledu|l[ae]du)|"
                   r"am+in(?:d(?:h)?i|d(?:h)?aa?|av?u?|adi)|am+ud+[a-z]*|am+es[a-z]*|am+akalu)\b", re.I)
_COUNT = re.compile(r"\b(?:y?enn?i|y?entha|entho|how\s+many|how\s+much|count|total|motham|"
                    r"emaina|eamaina|emanna|emina|edaina|okkati|okati|any|"
                    r"evar(?:aina|anna|u|ina))\b", re.I)
# The question can sit in the verb itself: ammindha / ammaya / vachaya / ayyaya / jarigaya.
_ASKING = re.compile(r"\b(?:am+ind(?:h)?aa?|am+(?:ud+)?(?:ay|av)+aa?ya+|(?:vach|ayy|jarig|unna|pady|poy)(?:aa?ya+|ind(?:h)?aa?))\b", re.I)
_ACTION = re.compile(r"\b(?:cheyy?i|chey|cheyandi|cheyyandi|cheyy?ali|cheyaali|cheddam|chedham|cheseyyi|cheseyi|pettu|"
                     r"pettali|pettandi|start|aapu|pampu|ammali|ammandi|ammadaniki|ammataniki)\b", re.I)
_OTHER = re.compile(r"\b(?:sell\s*test|selltest|price|dhara|rate|note)\b|"
                    r"\bpack\s*#?\d+|\b(?:today|week|month|undo|vaaram|nela|ivala|ninna|roju)\b", re.I)


def asks(text):
    raw = " ".join(str(text or "").split())
    if not raw or raw.startswith("/") or len(raw) > 160 or "http" in raw.lower():
        return False
    if not _SOLD.search(raw) or _ACTION.search(raw) or _OTHER.search(raw):
        return False
    return bool(_COUNT.search(raw) or _ASKING.search(raw))


def real_sales(db_path=None):
    """Paid sales only: free samples, free downloads, refunds and test orders are saved as 0 in the ledger."""
    import guardrails
    conn = guardrails.connect(db_path)
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sales'").fetchone():
            return 0
        import money_count
        twice = money_count.notes(db_path)                       # Y6-E: a typed Gumroad sale that the shop's list has too counts once
        return sum(int(count or 0) for number, count in conn.execute("SELECT id,count FROM sales") if number not in twice)
    finally:
        conn.close()


def _read_ok(db_path=None):
    import weekly_score
    return weekly_score._has_sales_data(db_path)


def reply(db_path=None, now=None):
    import tg_listed
    import weekly_score
    sold = real_sales(db_path)
    live = len(tg_listed.listed_ids(db_path))
    first = (f"Ippati varaku {sold} ammudayyayi 🎉" if sold else "Ippati varaku 0 sales; okkati kuda inka ammudavvaledu.")
    if not _read_ok(db_path):
        first += " (Gumroad sales robot inka chadavaledu)"
    api, public = weekly_score.live(db_path)
    second = f"Store lo {live} products live unnayi"
    if public is not None and api is not None and public < api:
        second += f"; store page lo {public} matrame kanipistunnayi"
    words, where = weekly_score.blocker(db_path, now, weekly_score.listed(*weekly_score._days(now)[0], db_path))
    third = (f"Sales ni aaputunnadi: {words}." if words else
             "Setup lo pedda problem kanipinchaledu; ippudu buyers ni teesukuravali (traffic).")
    return {"text": "\n".join([first, second + ".", third, "Next: " + (where or "/traffic")])}
