"""phone_numbers.py - big amounts in the words he counts with: 1 25 000 is "1 lakh 25 veyyi". Only in his private texts."""
import re

UNITS = ((10_000_000, 'kotlu', 'koti'), (100_000, 'lakhs', 'lakh'), (1000, 'velu', 'veyyi'))
AMOUNT = re.compile(r'(?:(?P<before>₹|\$|€|£|\b(?:INR|USD|EUR|GBP|Rs\.?))\s?(?P<one>\d[\d,]*(?:\.\d+)?)|(?P<two>\d[\d,]*(?:\.\d+)?)\s?(?P<after>INR|USD|EUR|GBP|rupees|dollars)\b)(?!\s*\()', re.I)


def words(number):
    """'1 lakh 25 velu 300'; '' below one thousand (there the digits are clear enough)."""
    left, out = int(number), []
    if left < 1000:
        return ''
    for size, many, one in UNITS:
        count, left = divmod(left, size)
        if count:
            out.append(f'{count} {one if count == 1 else many}')
    if left:
        out.append(str(left))
    return ' '.join(out)


def say(text):
    """Every amount of a thousand or more gets its words behind it; text and private mark stay the same."""
    def add(match):
        spoken = words(float((match.group('one') or match.group('two')).replace(',', '')))
        return match.group(0) + (f' ({spoken})' if spoken else '')
    said = AMOUNT.sub(add, str(text))
    from owner_private import OwnerPrivateText
    return OwnerPrivateText(said) if isinstance(text, OwnerPrivateText) else said
