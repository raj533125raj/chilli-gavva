"""V5 endless list: a card for a family member who helps; safe to forward: no links into accounts, no numbers of the shop, nothing to sign in to."""

JOBS = (('Photos chudadam', 'Store photos phone lo chadavagaligela unnaya? Chinna letters unte screenshot pampandi.'),
        ('File teravadam', 'Oka file phone lo teravandi. Teravakapothe leda ardam kaakapothe cheppandi.'),
        ('Maatalu chadavadam', 'Store page okati chadavandi. Ye maata ardam kaaledo cheppandi.'),
        ('Print chudadam', 'Oka page print chesi, letters baaga kanipistunnaya cheppandi.'),
        ('Post chudadam', 'Ee roju post chusi, spelling tappu unte cheppandi.'))


def card(day):
    """(text to forward, what the owner does with it) for one date; the job changes every day."""
    name, what = JOBS[day.toordinal() % len(JOBS)]
    return (f'Naaku 5 nimishalu sahayam kavali: {name}\n{what}\nPassword, code, bank adigithe aapeyandi, naaku cheppandi. Mana products ki stars ivvakandi.',
            'Paina message ni intlo vaallaki forward cheyandi. Vaallu cheppindi ikkada rayandi.\nNext: tarvata mee pani /today')
