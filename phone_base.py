"""Phone, the base: the frame of the core owner cards and the last cleaning of every outgoing text (secrets, e-mails, length).
Cut out of telegram_inbox.py (Y3-L-11); nothing here talks to Telegram."""

MAX_MESSAGE = 3500          # Enforced maximum outgoing message limit


def owner_card(next_step):
    """Keep core owner cards readable using the same renderer as plugins."""
    import functools
    def decorate(function):
        @functools.wraps(function)
        def render(*args, **kwargs):
            from tg_menu import owner_reply_pages
            from owner_words import card
            return card("\n\n".join(owner_reply_pages(function(*args, **kwargs), next_step)))
        return render
    return decorate


def _scrub_outgoing(text: str) -> str:
    """Scrub secrets, tokens, API keys, emails, and truncate to <= MAX_MESSAGE chars."""
    if not text:
        return ""
    import public_export
    from owner_private import OwnerPrivateText
    if isinstance(text, OwnerPrivateText):
        import secret_guard
        scrubbed = secret_guard.scrub_text(text)
        scrubbed = public_export.SECRET_PATTERN.sub("[redacted]", scrubbed)
        scrubbed = secret_guard.EMAIL.sub("[redacted]", scrubbed).strip()
    else:
        scrubbed = public_export.scrub_text(text)
    if len(scrubbed) > MAX_MESSAGE:
        cut_suffix = "\n\n...(cut, message length limit)"
        scrubbed = scrubbed[:MAX_MESSAGE - len(cut_suffix)] + cut_suffix
    from owner_words import clean
    scrubbed = clean(scrubbed, dedupe=False)
    return scrubbed
