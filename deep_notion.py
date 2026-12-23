"""deep_notion.py — the workspace pack with real depth (T2-F).

build_notion(folder, spec) is the plug point of product_builder. The approved draft's pages and tables stay (names,
columns, rows); the system of its topic (notion_systems) completes them to at least 8 pages and 4 tables that belong
together, 12 example rows each. Every table has its own page: which property type each column needs, which views to
create, how the tables are connected. Honest: the pack is imported, it is not a one-click copy, and links between tables
are set by hand, because a table file holds only words.
"""
import csv
import io
import os
import re

import notion_systems
from docx_writer import steady_zip

ROWS = 12
IMPORT_STEPS = [
    "Unzip the import file on a computer. You see one folder with pages (.md) and tables (.csv).",
    "In Notion, make an empty page with the name of this workspace.",
    "Open Settings in the sidebar, choose Import, then Text & Markdown, and pick all .md files.",
    "Import the .csv files the same way with CSV, one after the other. Every file becomes a table.",
    "Drag the new pages and tables onto your workspace page.",
    "Open the page of each table (its name begins with the word Table) and set the property types. This takes a few minutes for each table.",
    "Create the views you like. Delete the example rows when you do not need them any more."]
HONEST = ("This pack is imported from files. It is not a finished workspace that you copy: the property types, the views and the "
          "links between the tables are set by you, step by step, with the pages in this pack.")


def _key(text):
    return re.sub(r"[^a-z0-9]+", "", str(text).lower()).rstrip("s")


def system_for(spec):
    listing = spec.get("listing") or {}
    text = " ".join([str(spec.get("name") or ""), str(listing.get("title") or "")] + [str(d.get("name")) for d in spec.get("databases") or []]).lower()
    return next(system for system in notion_systems.SYSTEMS.values() if re.search(system["words"], text))


def _column(text):
    """"Status:Select=a,b" -> (name, type, options, linked table)."""
    if ">" in text:
        name, table = text.split(">")
        return name, "Relation", [], table
    name, kind = text.split(":", 1)
    kind, _, options = kind.partition("=")
    return name, kind, options.split(",") if options else [], None


def _guess(name, values):
    """The property type of a column of the approved draft."""
    low, values = name.lower(), [str(v).strip() for v in values if str(v).strip()]
    if any(re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) for v in values) or re.search(r"\b(?:dates?|due|deadline|follow[- ]?up)\b", low):
        return "Date", []
    if values and all(re.fullmatch(r"-?\d+(?:\.\d+)?", v) for v in values):
        return "Number", []
    if values and all(v.lower() in ("yes", "no", "true", "false") for v in values):
        return "Checkbox", []
    if re.search(r"\b(?:status|stage|type|category|priority|kind|area)\b", low):
        return "Select", list(dict.fromkeys(values))[:8]
    return "Text", []


# ---- tables -------------------------------------------------------------------------------------------------
def _same_column(wanted, columns):
    """The column of the system table that means the same as a draft column."""
    low = _key(wanted)
    groups = [("status", "stage"), ("date", "due", "deadline", "followup", "day"), ("note", "comment", "nextstep", "text")]
    for index, (name, *_rest) in enumerate(columns):
        if _key(name) == low:
            return index
    for group in groups:
        if any(word in low for word in group):
            return next((i for i, (name, *_r) in enumerate(columns) if any(word in _key(name) for word in group)), None)
    return None


def _merge(draft, table):
    """The draft's table with its own columns and rows, filled up to ROWS from the system's table of the same name."""
    columns = [_column(c) for c in table["columns"]]
    names = [str(c) for c in draft["columns"]]
    match = [0] + [_same_column(name, columns) for name in names[1:]]
    rows = [[str(v) for v in row] + [""] * (len(names) - len(row)) for row in draft["rows"]]
    own = {i: list(dict.fromkeys(row[i] for row in rows if row[i])) for i in range(len(names))}
    for number, source in enumerate(table["rows"]):
        if len(rows) >= ROWS:
            break
        rows.append([source[m] if m is not None and not (columns[m][1] == "Select" and own[i]) else
                     (own[i][number % len(own[i])] if own[i] else "") for i, m in enumerate(match)])
    out = []
    for i, name in enumerate(names):
        kind, options = ("Title", []) if not i else _guess(name, own[i] or [row[i] for row in rows])
        out.append((name, kind, options, None))
    for index, (name, kind, options, linked) in enumerate(columns):   # a table without its link would stand alone
        if linked and index not in match:
            out.append((name, kind, options, linked))
            spare = [row[index] for row in table["rows"]]
            for number, row in enumerate(rows):
                row.append(spare[number % len(spare)])
    return {"name": draft["name"], "use": table["use"], "columns": out, "views": table["views"], "rows": rows[:max(ROWS, len(draft["rows"]))]}


def _own(draft, hub):
    """A draft table the system does not know: its own columns, example rows from its own values, one link to the hub table."""
    names = [str(c) for c in draft["columns"]]
    rows = [[str(v) for v in row] + [""] * (len(names) - len(row)) for row in draft["rows"]]
    own = {i: list(dict.fromkeys(row[i] for row in rows if row[i])) for i in range(len(names))}
    while len(rows) < ROWS:
        n = len(rows)
        rows.append([f"Example {n + 1}"] + [own[i][n % len(own[i])] if own[i] else "" for i in range(1, len(names))])
    columns = [(name, *(("Title", []) if not i else _guess(name, own[i])), None) for i, name in enumerate(names)]
    link = hub["name"].rstrip("s")
    if link not in names:
        columns.append((link, "Relation", [], hub["name"]))
        for n, row in enumerate(rows):
            row.append(hub["rows"][n % len(hub["rows"])][0])
    views = [("Newest first", "Table", "", "the date column, latest first")] if any(c[1] == "Date" for c in columns) else [("All", "Table", "", names[0])]
    status = next((c[0] for c in columns if c[1] == "Select"), None)
    views += [("Groups", "Board", "", f"grouped by {status}")] if status else []
    return {"name": draft["name"], "use": f"Your {draft['name'].lower()}, one line each.", "columns": columns, "views": views + [("Short list", "List", "", names[0])], "rows": rows}


def tables_for(spec):
    system = system_for(spec)
    drafts = [d for d in spec.get("databases") or [] if d.get("columns")]
    out = []
    for table in system["tables"]:
        draft = next((d for d in drafts if _key(d["name"]) == _key(table["name"])), None)
        if draft:
            drafts.remove(draft)
            out.append(_merge(draft, table))
        else:
            out.append(dict(table, columns=[_column(c) for c in table["columns"]], rows=[list(row) for row in table["rows"]]))
    out += [_own(draft, out[0]) for draft in drafts]
    known = {t["name"]: [row[0] for row in t["rows"]] for t in out}
    renamed = {t["name"]: next((o["name"] for o in out if _key(o["name"]) == _key(t["name"])), t["name"]) for t in system["tables"]}
    for table in out:                                    # every link points to a row that exists, also after a merge
        for i, (name, kind, options, linked) in enumerate(table["columns"]):
            if linked:
                linked = renamed.get(linked, linked)
                table["columns"][i] = (name, kind, options, linked)
                names = known[linked]
                for n, row in enumerate(table["rows"]):
                    if row[i] not in names:
                        row[i] = names[n % len(names)]
            elif i and name.lower() in ("owner", "client", "customer", "project", "area", "course") and kind == "Text":
                target = next((t for t, names in known.items() if t != table["name"] and table["rows"][0][i] in names), None)
                if target:
                    table["columns"][i] = (name, "Relation", [], target)
                    for n, row in enumerate(table["rows"]):
                        if row[i] not in known[target]:
                            row[i] = known[target][n % len(known[target])]
    return out


# ---- pages --------------------------------------------------------------------------------------------------
def _md_table(columns, rows):
    clean = [[str(v).replace("|", "/") for v in row] for row in rows]
    return ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)] + ["| " + " | ".join(row) + " |" for row in clean]


def _table_page(table, tables):
    links = [(name, linked) for name, _k, _o, linked in table["columns"] if linked]
    back = [(t["name"], name) for t in tables if t is not table for name, _k, _o, linked in t["columns"] if linked == table["name"]]
    out = [f"# Table: {table['name']}", "", table["use"], "", "## Set the property types", "",
           "Click the name of a column, choose Edit property, then Type.", ""]
    out += _md_table(["Column", "Property type", "Options"], [[name, "Text first, then see Links" if kind == "Relation" else kind, ", ".join(options) or "-"]
                                                              for name, kind, options, _l in table["columns"]])
    out += ["", "## Views to create", "", "Click the plus sign beside the name of the table, choose the layout and save it under this name.", ""]
    for name, layout, condition, order in table["views"]:
        rule = f"grouped by {order[11:]}" if order.startswith("grouped by") else f"shown by {order[9:]}" if order.startswith("shown by") else f"sorted by {order}"
        out.append(f"- {name} ({layout}): {rule}" + (f"; filter: {condition}" if condition else "") + ".")
    out += ["", "## Links", ""]
    for name, linked in links:
        out.append(f"- The column {name} holds the exact name of a line in {linked}. To connect the two tables, follow the page Connect the tables in the import guide.")
    for other, name in back:
        out.append(f"- {other} points to this table with its column {name}.")
    if not links and not back:
        out.append("- This table stands on its own.")
    return "\n".join(out) + "\n"


def pages_for(spec, tables):
    system = system_for(spec)
    drafts = [dict(p, title=" ".join(str(p.get("title") or "").split())) for p in spec.get("pages") or [] if p.get("title")]
    names = ", ".join(t["name"] for t in tables)
    start = [f"Welcome to {spec['name']}.", "", system["intro"], "", "## The tables", ""] + [f"- {t['name']}: {t['use']}" for t in tables] + \
            ["", "## First day", "", "1. Import the files as shown in the import guide.", "2. Set the property types with the help page of each table.", "3. Write one real line into each table.",
             "4. Create one view for each table. More views can wait.", "5. Delete the example rows when your own lines work.", "", "## Good to know", "", HONEST]
    routine = ["Four short steps keep the workspace alive.", ""] + [f"{n}. {step}" for n, step in enumerate(system["routine"], 1)] + \
              ["", "## Fifteen minutes at the end of the week", "", "- [ ] Every open line has a date or a next step", "- [ ] Finished lines have the right status", "- [ ] Three things for Monday are chosen",
               "- [ ] One thing that worked is written down", "", "## Questions that help", ""] + [f"- {q}" for q in system["questions"]] + \
              ["", "Skip a week without guilt. Begin again with the first step; old lines do not have to be perfect."]
    month = ["Copy this page at the end of each month and answer in short sentences.", "", "Fifteen quiet minutes are enough. Open the tables beside this page and look only at the lines of the last month.", "", "## Look back", "", "- What was finished?", "- What took longer than planned, and why?", "- Which table did I really use?", "",
             "## Tidy up", "", "- [ ] Old lines have the status that means finished", "- [ ] Empty lines are deleted", "- [ ] Views that nobody opens are removed", f"- [ ] The tables {names} still fit my work", "",
             "## Look ahead", "", "- The three most important things of next month", "- One thing I will stop", "- One date I must not forget", "", "## One sentence for this month", "", "Write one sentence you would like to read again in a year. It can be small: a finished job, a good talk, a free afternoon."]
    help_page = ["Short answers for the first week.", "", "## The date column does not sort", "Set its type to Date. The dates are written as year-month-day, so they are understood.", "",
                 "## A column shows only text", "That is normal after an import. Change its type with the page of the table.", "", "## The options have no colour", "Choose Select as the type; the words become options. Click an option to change its colour.", "",
                 "## Two tables are not connected", "Table files carry words, not links. Use the part Links on the page of the table and the page Connect the tables in the import guide. Begin with the lines you really use.", "",
                 "## I imported something twice", "Delete the second table. An import adds lines, it does not replace them.", "", "## It is too much", f"Begin with {tables[0]['name']} and {tables[2]['name'] if len(tables) > 2 else tables[-1]['name']}. Add the others when you miss them.", "",
                 "## Can I share it", "The files are for your personal use. You can invite people to your own workspace, but please do not pass on or sell the files."]
    ours = [("Start Here", start, r"\bstart\b|\bwelcome\b|\bhow to\b"), ("Weekly Routine", routine, r"\bweek"), ("Monthly Review", month, r"\bmonth"), ("Questions and Answers", help_page, r"\bquestions\b|\bfaq\b|\bhelp\b")]
    out = []
    for title, lines, words in ours:
        draft = next((p for p in drafts if re.search(words, p["title"].lower())), None)
        body = "\n".join(lines) + "\n"
        if draft:                                        # the draft's page keeps its name and text, our part follows
            drafts.remove(draft)
            text = _clean(draft)
            out.append((draft["title"], f"# {draft['title']}\n\n{text}\n\n## {title}\n\n{body}" if text else f"# {draft['title']}\n\n{body}"))
        else:
            out.append((title, f"# {title}\n\n{body}"))
    for page in drafts:
        text = _clean(page)
        more = f"\n\n## How to use this page\n\nWrite here what belongs to {page['title']} and has no place in a table. Keep one thought in a line, with a date in front. " \
               f"When a line turns into something to do, move it to one of the tables: {names}. Read the page once a week with the weekly routine and delete what is done. " \
               "A short page that you read is worth more than a long one that you keep." if len(text) < 700 else ""
        prompts = "\n\n## Room for your lines\n\n- [ ] What I decided\n- [ ] What I still have to ask\n- [ ] Links and files I need\n- [ ] Next time I look at this page\n\n## Three good lines\n\n" \
                  "- A line with a date tells you later why something was decided.\n- A line with a name tells you whom to ask.\n- A line with a next step does not get lost." if len(text) + len(more) < 1100 else ""
        out.insert(1, (page["title"], f"# {page['title']}\n\n{text}{more}{prompts}\n"))
    return out + [(f"Table: {t['name']}", _table_page(t, tables)) for t in tables]


def _clean(page):
    """The draft's own text without its title line and without the prompt's placeholder lines."""
    lines = str(page.get("markdown") or "").splitlines()
    lines = [re.sub(r"\s*(?:\.{3,}|\u2026)\s*$", ".", line) if not line.lstrip().startswith("#") else line for line in lines
             if line.lstrip("# ").strip() != page["title"] and line.strip().lower() not in ("how to use this template...", "how to use this template\u2026")]
    return "\n".join(lines).strip()


# ---- the printable guide --------------------------------------------------------------------------------------
def _flow(book, markdown):
    """Markdown of a workspace page as printed text."""
    table = []
    for raw in markdown.splitlines()[1:] + [""]:
        line = re.sub(r"[*`]{1,2}", "", raw.strip())
        if line.startswith("|"):
            table.append([c.strip() for c in line.strip("|").split("|")])
            continue
        if table:
            head, rows = table[0], [row for row in table[2:]]
            book.block(34 + 24 * len(rows), ("table", "", head, [1.4, 1.6, 3.4][:len(head)], rows, 23, []))
            table = []
        if not line:
            continue
        if line.startswith("#"):
            book.h2(line.lstrip("# "))
        elif line.startswith("- [ ] "):
            book.bullets([line[6:]], box=True)
        elif line.startswith("- "):
            book.bullets([line[2:]])
        elif re.match(r"\d+\. ", line):
            book.para(line, indent=4)
        else:
            book.para(line)


def guide_pdf(path, size, spec, tables, pages, zip_name):
    import pdf_themes
    from pdf_book import Book
    pdf_themes.register_themes_in_pdf_design()
    book = Book(size, spec["name"], pdf_themes.get_theme_for_spec(spec)["slug"])
    book.page("Import in seven steps", "About fifteen minutes on a computer.", "Import", group="Import")
    book.steps(IMPORT_STEPS)
    book.h2("Good to know")
    book.para(HONEST)
    book.para(f"The import file is {zip_name}. Menu names can change a little when Notion is updated; look for the word Import.")
    book.fill("My notes")
    book.layout("What is inside", ("rows", [
        (len(pages) + 2, ("checks", "Pages, tick them off after the import", [title for title, _md in pages], "", ())),
        (len(tables) + 2.5, ("table", "Tables", ["Table", "Rows", "Belongs to"], [2, .8, 4], [[t["name"], str(len(t["rows"])), ", ".join(dict.fromkeys(c[3] for c in t["columns"] if c[3])) or "the others point to it"] for t in tables], 20, []))]),
        "Everything in the import file.", "Import", group="Import")
    links = [(t["name"], c[0], c[3]) for t in tables for c in t["columns"] if c[3]]
    if links:      # the exact name of the property type stands here, on paper: the pack itself holds separate tables
        table, column, target = links[0]
        book.page("Connect the tables", "By hand, once. Start with the lines you really use.", "Import", group="Import")
        book.steps([f"Open {table}. The column {column} holds names that also stand in {target}.", f"Add a new property to {table}, choose the type Relation and pick {target}.",
                    f"In each line, click the new property and choose the same name as in the column {column}.", f"Hide the old column {column} when all lines are done.",
                    "Do the same for the other pairs below."])
        book.h2("Pairs in this pack")
        book.bullets([f"{a}, column {b}: names from {c}" for a, b, c in links], box=True)
        book.para("New lines get their connection when you write them. You can work with the plain names too: search and filters find them.")
        book.fill("My notes")
    for title, markdown in pages:
        book.page(title, "Printed copy of the page in your workspace.", "Pages" if not title.startswith("Table: ") else "Tables", group="Pages" if not title.startswith("Table: ") else "Tables")
        _flow(book, markdown)
        book.fill("My notes")
    for table in tables:
        names = [c[0] for c in table["columns"]][:6]
        longest = [max([len(n)] + [len(str(row[i])) for row in table["rows"]]) for i, n in enumerate(names)]
        book.layout(f"Examples: {table['name']}", ("rows", [
            (5, ("table", "", names, [58 + max(0, 510 - 58 * len(names)) * min(34, n) / sum(min(34, m) for m in longest) for n in longest], [[str(v) for v in row[:6]] for row in table["rows"]], 34, [])), (1.3, ("lines", "My first own lines"))]),
            "EXAMPLE lines, all invented. Replace them with your own.", "Tables", group="Examples")
    return book.save(path, "Import and setup guide", "Pages, tables and a weekly routine for your workspace.", [
        f"{len(pages)} pages and {len(tables)} tables to import", f"{min(len(t['rows']) for t in tables)} example lines in every table", "Property types and views for each table, step by step",
        "Imported from files, set up by you"], subject=f"Setup guide for {spec['name']}")


def build_notion(folder, spec):
    import product_builder
    tables = tables_for(spec)
    pages = pages_for(spec, tables)
    base = spec["short_name"]
    slug = product_builder._slug
    zip_name = f"{base}-workspace-import.zip"
    files = {f"{slug(title)}.md": markdown for title, markdown in pages}
    for table in tables:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([c[0] for c in table["columns"]])
        writer.writerows(table["rows"])
        files[f"{slug(table['name'])}.csv"] = buffer.getvalue()
    product_builder._write_zip(os.path.join(folder, zip_name), files)
    steady_zip(os.path.join(folder, zip_name))
    how = [f"# How to import {spec['name']}", "", HONEST, ""] + [f"{n}. {step}" for n, step in enumerate(IMPORT_STEPS, 1)] + \
          ["", f"The import file is `{zip_name}`. The import guide (PDF) shows every page, every table and the example lines on paper.", ""]
    with open(os.path.join(folder, "HOW_TO_IMPORT.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(how))
    guides = []
    for size in ("A4", "Letter"):
        guides.append(f"{base}-import-guide-{size}.pdf")
        guide_pdf(os.path.join(folder, guides[-1]), size, spec, tables, pages, zip_name)
    return [zip_name, "HOW_TO_IMPORT.md"] + guides, [
        "Follow HOW_TO_IMPORT.md or the printable import guide to bring the pages and tables into Notion.",
        "Open the page of each table and set the property types and views it describes.",
        "Replace the example rows with your own and use the weekly routine."]
