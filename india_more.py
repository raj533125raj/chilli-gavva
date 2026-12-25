"""V4 endless list: more Indian workbooks, one file each (india_more_<key>.py) with BOOK (see india_books.py) and PACK (see india_packs.py)."""
from importlib import import_module

KEYS = ['medical', 'mobile', 'photocopy', 'dance', 'daycare', 'library', 'sports', 'cable', 'vegetable', 'bakery', 'pickle', 'bookshop', 'gym', 'driving', 'flower', 'travel', 'ngo', 'village']
BOOKS = [import_module(f'india_more_{key}').BOOK for key in KEYS]
PACKS = {key: import_module(f'india_more_{key}').PACK for key in KEYS}
