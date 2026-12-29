"""Y6-F: the plug. Everything the robot wants from a shop, in one short list; gumroad_api.Client is the shop behind it.

A second shop needs one class with these functions that speaks this simple form:
  a product   dict with id, name, description, price (whole cents), currency, published, short_url, custom_permalink, tags, category, covers, files
  a failure   gumroad_api.APIError; .status None = 'the answer was lost, it may have worked', a number = the shop said no
Nothing outside the shop's class knows an address, a page number or a field name of the shop (tests/test_y6_plug.py reads the code).
"""
LIST = (
    ('check_token', 'is the key good?'),
    ('list_products', 'all products'), ('get_product', 'one product, freshly read'), ('list_categories', 'the shelves of the shop'),
    ('list_sales', 'the sales, page by page'),
    ('upload_file', 'bring a file'), ('create_product', 'make a draft (never published)'), ('replace_files', 'give it a new file'),
    ('update_product', 'name and text'), ('update_listing', 'name, text, words, shelf'), ('set_fields', 'one small fact (refund days, details)'),
    ('set_price', 'the price; only after the owner\'s yes'),
    ('upload_image', 'bring a picture'), ('add_cover', 'a picture from an address'), ('order_pictures', 'which picture is first'),
    ('remove_picture', 'take one picture away'), ('remove_square', 'take the small picture away'),
    ('enable', 'publish'), ('disable', 'hide'), ('delete', 'delete a draft of our own'),
    ('list_offer_codes', 'the codes'), ('create_offer_code', 'a first-week code'), ('make_code', 'a code for the whole shop'),
    ('change_code', 'change a code'), ('delete_offer_code', 'end a code'),
    ('refund_policy', 'the refund days of the shop'), ('set_refund_policy', 'change them; only after the owner\'s yes'),
    ('shop_page', 'the own page of the shop'), ('check_shop_page', 'would the shop take this page?'), ('set_shop_page', 'save the page'),
)
NAMES = tuple(name for name, _words in LIST)


def do(shop, name, *args, **more):
    """One thing from the list. A stand-in that only knows Gumroad's own calls still works: the words are then said in Gumroad's way."""
    if name not in NAMES:
        raise ValueError('not on the list: ' + name)
    if callable(getattr(type(shop), name, None)):
        return getattr(shop, name)(*args, **more)
    import gumroad_api
    return getattr(gumroad_api.Client, name)(shop, *args, **more)


def missing(kind):
    """What a shop class cannot do yet."""
    return [name for name in NAMES if not callable(getattr(kind, name, None))]
