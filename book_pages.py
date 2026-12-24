"""book_pages.py - /books/ on the public site: one page for each of our how-to books with a whole free chapter (V3-E).

The chapter comes from the same text as the book. A page names a shop only when the owner has marked the book as online there
(second_shelves.book_links); before that it says that the book is not for sale yet. Plain Python, no Pillow.
"""

import ebook_kit
import ebook_words
import site_extras as sx

FOLDER = "books"
CSS = ("<style>.chapter{max-width:44rem;margin-top:1.6rem}.chapter table{border-collapse:collapse;width:100%;font-size:.94rem}.chapter th,.chapter td{border:1px solid #cfd8d2;padding:.45rem .55rem;text-align:left;vertical-align:top}"
       ".chapter th{background:#e6efe9}.chapter .total td{font-weight:700}.chapter .card{background:#fff;border:1px solid #dfe5df;border-left:5px solid #175749;border-radius:10px;padding:.8rem 1rem;margin:1.2rem 0}.chapter .card p{margin:.3rem 0}"
       ".chapter h3{margin:1.8rem 0 .4rem;font-size:1.2rem}.chapter figure{margin:1.2rem 0}.chapter figure img{aspect-ratio:auto;height:auto;border:1px solid #cfd8d2;max-width:min(100%,360px)}.chapter figcaption{font-size:.93rem;color:#43524e}"
       ".book-top{display:grid;gap:1.4rem;grid-template-columns:minmax(0,240px) minmax(0,1fr);align-items:start}.book-top img{width:100%;height:auto;aspect-ratio:5/8;border-radius:6px;box-shadow:0 8px 26px #1d2b2a33}"
       "@media(max-width:560px){.book-top{grid-template-columns:1fr}.book-top img{max-width:210px;margin:auto}}</style>")


def words(text):
    """Escaped text, **bold** kept, with printed quotation marks."""
    return ebook_kit._x(text)


def chapter_html(ctx, chapter):
    out = []
    for block in chapter["blocks"]:
        kind = block[0]
        if kind == "h":
            out.append(f"<h3>{words(block[1])}</h3>")
        elif kind == "p":
            out.append(f"<p>{words(block[1])}</p>")
        elif kind in ("ul", "ol"):
            out.append(f"<{kind}>" + "".join(f"<li>{words(i)}</li>" for i in block[1]) + f"</{kind}>")
        elif kind == "check":
            out.append("<ul>" + "".join(f"<li>\u2610 {words(i)}</li>" for i in block[1]) + "</ul>")
        elif kind == "table":
            head, *rows = block[1]
            out.append('<div class="scroll" tabindex="0" role="region" aria-label="Table"><table><thead><tr>' + "".join(f'<th scope="col">{words(c)}</th>' for c in head) + "</tr></thead><tbody>" + "".join(
                ('<tr class="total">' if r[0].lower().startswith("total") else "<tr>") + "".join(f"<td>{words(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")
        elif kind == "box":
            out.append(f'<div class="card"><p><strong>{words(block[1][0])}</strong></p>' + "".join(f"<p>{words(i)}</p>" for i in block[1][1:]) + "</div>")
        elif kind == "pic":
            picture = sx.copy_asset(ctx, f"printables/{block[1]}.jpg", f"{FOLDER}/{block[1]}.jpg")
            if picture:
                out.append(f'<figure><img src="{sx.e(picture)}" width="600" height="776" loading="lazy" alt="{sx.e(ebook_kit.plain(block[2]))}"><figcaption>{words(block[2])}</figcaption></figure>')
        else:
            out.append(f"<p><strong>For your notebook:</strong> {words(block[2])}</p>")
    return "\n".join(out)


def shop_links(ctx, key):
    """{shop name: link} of shops where the owner said this book is online."""
    try:
        import second_shelves
    except ModuleNotFoundError:
        return {}
    return second_shelves.book_links(ctx["db"]).get(key, {})


def buy(ctx, key, title):
    model = next((m for m in ctx["models"] if title.lower() in m["title"].lower()), None)
    links = shop_links(ctx, key)
    if model is None and not links:
        return "<p>The whole book is finished and not for sale yet. This chapter is complete, and it is free to read.</p>"
    rows = [(sx.shop_link(model, "book", key), "our shop")] if model else []
    rows += [(url, name) for name, url in links.items()]
    return '<p>The whole book:</p><p class="acts">' + "".join(f'<a class="button" rel="noopener" href="{sx.e(u)}">See it at {sx.e(n)}</a>' for u, n in rows) + "</p>"


def free_things(ctx, names):
    found = [i for name in names for i in ctx["items"] if i["slug"] == name and i["kind"] in ("printable", "tool")]
    return [(i["link"], i["title"].split(":")[0], i["line"], i["picture"]) for i in found]


def book_page(ctx, key):
    data, book, base = ebook_words.BOOKS[key], ebook_kit.load(key), ctx["base"]
    title, sub, slug = book["meta"]["title"], book["meta"]["subtitle"], f"{FOLDER}/{key}"
    if slug in ctx["skip"]:
        return None
    url, chapter = f"{base}/{slug}/", book["chapters"][data["sample"] - 1]
    picture = sx.copy_asset(ctx, f"books/{key}.jpg", f"{slug}/cover.jpg")
    share = sx.copy_asset(ctx, f"share/book-{key}.jpg", f"{slug}/share.jpg")
    body = CSS + '<section class="book-top">' + (f'<img src="{sx.e(picture)}" width="480" height="768" alt="{sx.e("Cover of the book " + title)}">' if picture else "") + "<div>"
    body += f"<h2>{sx.e(title)}</h2><p><strong>{sx.e(sub)}</strong></p><p>{sx.e(data['about'])}</p>" + buy(ctx, key, title)
    body += '<p><a href="#chapter">Read the free chapter</a></p></div></section>'
    body += f'<article class="chapter" id="chapter"><h2>Chapter {data["sample"]}: {words(chapter["title"])}</h2>{chapter_html(ctx, chapter)}</article>'
    rows = free_things(ctx, data["free"])
    if rows:
        body += "<h2>Free sheets and tools that fit</h2>" + sx.tiles(rows).replace("<h2>", "<h3>").replace("</h2>", "</h3>")
    body += '<section class="text"><h2>In the whole book</h2><ul>' + "".join(f"<li>{sx.e(p)}</li>" for p in data["points"]) + "</ul><h3>All chapters</h3><ol>" + "".join(
        f"<li>{words(c['title'])}</li>" for c in book["chapters"]) + f"</ol><p>{sx.e(data['honest'])}</p><p>The book was written with the help of an AI tool. The people in the examples are invented.</p></section>"
    schema = {"@context": "https://schema.org", "@type": "Book", "name": title, "alternativeHeadline": sub, "url": url, "inLanguage": "en", "bookFormat": "https://schema.org/EBook",
              "author": {"@type": "Organization", "name": sx.SHOP_NAME}, "description": data["about"],
              "isPartOf": {"@type": "CollectionPage", "name": "Short How-To Books", "url": f"{base}/{FOLDER}/"}}
    if picture:
        schema["image"] = picture
    page_title, description = data["page"]
    sx.write_page(ctx, slug, page_title, description, body, [("Books", f"{base}/{FOLDER}/"), (title, url)], share or picture, (schema,), kind="article")
    ctx["items"].append(dict(kind="book", slug=key, title=title, line=data["line"], topic=data["topic"], picture=share or picture, link=url))
    return url


def hub(ctx, keys):
    if FOLDER in ctx["skip"] or not keys:
        return None
    base, url = ctx["base"], f"{ctx['base']}/{FOLDER}/"
    mine = {i["slug"]: i for i in ctx["items"] if i["kind"] == "book"}
    body = "<p>Short books for people who want a working page tonight. Each one has a whole chapter here that you can read without an e-mail address.</p>"
    body += sx.tiles([(mine[k]["link"], mine[k]["title"], mine[k]["line"], sx.copy_asset(ctx, f"books/{k}.jpg", f"{FOLDER}/{k}/cover.jpg") or mine[k]["picture"]) for k in keys])
    body += ('<section class="about-tool"><h2>What these books are like</h2><p>Every chapter has a filled example, a small task and an answer for the day it goes wrong. '
             "The people in them are invented and make ordinary mistakes. Amounts have no currency sign, so you can read them in your own money.</p>"
             "<p>They were written with the help of an AI tool and checked by our own programs for doubled sentences and wrong sums. They are not advice on law, tax, health or investments.</p></section>")
    schema = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": n, "name": mine[k]["title"], "url": mine[k]["link"]} for n, k in enumerate(keys, 1)]}
    image = sx.copy_asset(ctx, "share/books.jpg", f"{FOLDER}/share.jpg")
    return sx.write_page(ctx, FOLDER, "Short How-To Books, Each With a Free Chapter", "Practical books about budgets, bills, job search, study, freelancing, small shops, weddings and home. Read one whole chapter of each here.",
                         body, [("Books", url)], image, (schema,))


def build_pages(ctx):
    done, urls = [], []
    for key in ebook_words.BOOKS:
        url = book_page(ctx, key)
        if url:
            done.append(key)
            urls.append(url)
    first = hub(ctx, done)
    return ([first] if first else []) + urls


def make_pictures(target):
    """The committed pictures of the pages (needs Pillow): site_assets/books/<key>.jpg and site_assets/share/book-<key>.jpg, books.jpg."""
    from PIL import Image
    import ebook_covers
    import ebook_shelf
    (target / "books").mkdir(parents=True, exist_ok=True)
    small = []
    for key in ebook_words.BOOKS:
        book = ebook_kit.load(key)
        face = ebook_covers.front(book, 960)
        face.resize((480, 768), Image.LANCZOS).save(target / "books" / f"{key}.jpg", quality=84, optimize=True)
        ebook_shelf.wide_cover(book, (1200, 630)).save(target / "share" / f"book-{key}.jpg", quality=84, optimize=True)
        small.append(face.resize((200, 320), Image.LANCZOS))
    sheet = Image.new("RGB", (1200, 630), "#e6efe9")
    for n, face in enumerate(small[:10]):
        sheet.paste(face.resize((180, 288), Image.LANCZOS), (70 + n % 5 * 220, 18 + n // 5 * 306))
    sheet.save(target / "share" / "books.jpg", quality=74, optimize=True)


if __name__ == "__main__":
    make_pictures(sx.ASSETS)
