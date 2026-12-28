"""niche_topics.py — a growing topic pool per niche agent, with a "done topics" list (no repeats).

Each niche recipe (recipes/niche_*.yaml) has 3 fixed starter topics. Before, the same 3 ran every time
the niche came round (budget sheets runs on Monday AND Saturday). Now, when a niche recipe runs:
  1. its starter topics seed the pool (once),
  2. if fewer than 3 unused topics are left, the AI suggests new, specific ones for that niche,
  3. a topic is never used twice: anything already used (pool "used" rows and every past research or
     draft task of that agent) blocks the same or a very similar topic,
  4. the 3 picked topics are marked used and queued, keeping the recipe's own wording
     ("[Agent] <idea>, sold on Gumroad ...").
If no fresh topic is left and the AI is down, nothing is queued that night (no repeats).
"""
import datetime
import json
import re

import guardrails

PICK = 3             # a night's ideas; supply.PICK_SHORT while the shelf is short (S1-A-2)
ASK_FOR = 8
_STOP = {"the", "and", "for", "with", "a", "an", "of", "to", "in", "on", "who", "your", "you", "that", "their",
         "google", "sheets", "sheet", "template", "printable", "notion", "pdf", "simple", "tracker", "planner"}
# Topic identity excludes historical price instructions. Keep years, quantities and product details.
_PRICE_PHRASE = re.compile(
    r"(?:,\s*)?\bpriced\s+(?:(?:at|between|from)\s+)?"
    r"(?:(?:USD|US\$|EUR|GBP|INR|[$£€₹])\s*)?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
    r"(?:\s*(?:[-–—]|to|and)\s*(?:(?:USD|US\$|EUR|GBP|INR|[$£€₹])\s*)?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)?"
    r"(?:\s*(?:USD|US\$|EUR|GBP|INR|dollars?))?", re.I)
_TOPIC = re.compile(r"^\[(?P<agent>[^\]]+)\]\s*(?P<idea>.+?)(?P<suffix>,\s*sold\s+on\b.*)$", re.S | re.I)


# COA-2: ideas a niche must get soon, seeded once and picked FIRST (old timestamp sorts before every
# starter / AI idea). The Thursday 2027 Planners niche gets the hyperlinked tablet planner this way;
# product_builder.SPECIFIC_FORMATS turns such a draft into the digital_planner builder.
PRIORITY_SEEDS = {
    "niche_planners_2027": [
        "hyperlinked 2027 digital planner for PDF apps that support links, with tap-to-jump month, week "
        "and day tabs, plus an undated edition and a dark edition, for busy adults who plan on a tablet",
        "hyperlinked undated digital planner for students who plan on a tablet, with tap-to-jump month, "
        "week and day tabs and notes pages",
    ],
}
PRIORITY_TS = "2000-01-01T00:00:00+00:00"


def normalize_topic(topic):
    """Price wording is metadata, never the identity of an idea in old tasks or pool rows."""
    return re.sub(r"\s+", " ", _PRICE_PHRASE.sub("", topic)).strip() if isinstance(topic, str) else ""


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS niche_topics (
        niche TEXT, idea TEXT, status TEXT DEFAULT 'new', source TEXT, ts TEXT, used_ts TEXT,
        PRIMARY KEY (niche, idea))""")
    return conn


def split_topic(topic):
    """Read both legacy price-bearing and current price-free topic briefs."""
    m = _TOPIC.match(normalize_topic(topic))
    return (m.group("agent").strip(), m.group("idea").strip(), m.group("suffix")) if m else None


def _words(text):
    parts = split_topic(text)
    identity = parts[1] if parts else normalize_topic(text)
    return {w for w in re.findall(r"[a-z0-9]+", identity.lower()) if len(w) > 2 and w not in _STOP}


# Y4: the same thing said in other words. The left word counts as the right one.
_ALIKE = {word: first for first, words in {
    "pet": "dog cat puppy", "car": "vehicle auto", "child": "kid children toddler", "staff": "employee worker team crew", "rent": "rental lease tenancy",
    "contract": "agreement", "trip": "travel vacation holiday journey", "exam": "test", "workout": "exercise gym fitness", "resume": "cv curriculum",
    "home": "house household", "meal": "dinner food menu", "client": "customer", "cost": "expense spending", "clean": "chore housework",
    "bak": "bakery baker cake", "money": "cash", "maintain": "maintenance service", "garden": "gardening", "habit": "routine", "pay": "payment payoff paid",
    "stock": "inventory", "study": "studying revision", "month": "monthly", "week": "weekly", "day": "daily", "year": "yearly annual",
}.items() for word in words.split()}
# How the file is called says little about the job it does.
_FORM = {"track", "tracker", "log", "record", "sheet", "spreadsheet", "workbook", "excel", "google", "notion", "word", "pdf", "template", "form", "sample", "example",
         "page", "print", "printable", "list", "checklist", "planner", "plan", "book", "gradebook", "organizer", "kit", "pack", "file", "simple", "easy", "digital",
         "editable", "new", "per", "off", "with", "and", "for", "the", "your", "who", "note", "chart", "register", "small", "schedule", "week"}


def _stem(word):
    if word in ("care", "packing", "news"):     # not car, pack, new
        return word
    word = "track" if word == "tracker" else _ALIKE.get(word, word)
    for tail in ("ings", "ing", "ies", "es", "s"):
        if word.endswith(tail) and len(word) - len(tail) >= 3 and not word.endswith("ss"):
            word = word[:-len(tail)] + ("y" if tail == "ies" else "")
            break
    word = word[:-1] if len(word) > 3 and (word.endswith("e") or word[-1] == word[-2]) else word
    return _ALIKE.get(word, word)


def _core(text):
    """(what the idea is about, how its file is called): word stems without order."""
    parts = split_topic(text)
    text = (parts[1] if parts else normalize_topic(text)).lower().replace("gradebook", "grade book")
    text = re.sub(r"\bfreelanc\w+", "freelance", text)
    stems = {_stem(w) for w in re.findall(r"[a-z0-9]+", text) if len(w) > 1 and w not in ("in", "to", "of", "by", "at", "on", "an", "or")}
    forms = {_stem(w) for w in _FORM} | _FORM
    return stems - forms, stems & forms


def similar(a, b):
    wa, wb = _words(a), _words(b)
    years = [{w for w in ws if re.fullmatch(r"20\d\d", w)} for ws in (wa, wb)]
    if years[0] and years[1] and not years[0] & years[1]:
        return False                  # the planner of the next year is a new product
    if not wa or not wb:
        return normalize_topic(a).lower() == normalize_topic(b).lower()
    return len(wa & wb) / len(wa | wb) >= 0.6 or min(len(wa), len(wb)) > 1 and (wa <= wb or wb <= wa) \
        or _same_job(a, b)


def _same_job(a, b):
    """The same words about the job, whatever the file is called; one single word is enough only when the kind of file agrees too."""
    (ca, fa), (cb, fb) = _core(a), _core(b)
    return bool(ca) and ca == cb and (len(ca) > 1 or bool((fa & fb) - {"print", "printabl", "sheet", "templat", "pag", "excel", "spreadsheet"}))


def _history(conn, agent):
    """Ideas this agent already worked on (from the task queue), so old runs count as done too."""
    ideas = []
    try:
        rows = conn.execute("SELECT payload, COALESCE(result, '') FROM tasks WHERE kind IN ('research', 'draft') "
                            "ORDER BY id").fetchall()
    except Exception:
        return ideas
    for payload, result in rows:
        try:
            parts = split_topic(json.loads(payload or "{}").get("topic", ""))
        except ValueError:
            continue
        if parts and parts[0] == agent:
            if '"released": true' in result:   # S1-A-2: given back unwritten, so its earlier steps are not "done" either
                ideas = [idea for idea in ideas if idea != parts[1]]
            else:
                ideas.append(parts[1])
    return ideas


def release(topic, db_path=None, later=False):
    """Give one picked idea back to its pool ('used' -> 'new'). True only when a pool row really changed.

    later=True puts it behind the other new ideas of its niche."""
    import topic_identity
    parts = split_topic(topic)
    if not parts:
        return False
    with connect(db_path) as conn:
        for niche, idea in conn.execute("SELECT niche, idea FROM niche_topics WHERE status = 'used'").fetchall():
            if parts[1] in (idea, normalize_topic(topic_identity.idea(idea))):
                if later:
                    conn.execute("UPDATE niche_topics SET ts = ? WHERE niche = ? AND idea = ?",
                                 (datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), niche, idea))
                return bool(conn.execute("UPDATE niche_topics SET status = 'new', used_ts = NULL WHERE niche = ? AND idea = ? "
                                         "AND status = 'used'", (niche, idea)).rowcount)
    return False


def done_topics(niche, db_path=None, agent=None):
    conn = connect(db_path)
    used = [r[0] for r in conn.execute("SELECT idea FROM niche_topics WHERE niche = ? AND status = 'used'", (niche,))]
    hist = _history(conn, agent) if agent else []
    conn.close()
    return list(dict.fromkeys(normalize_topic(idea) for idea in used + hist))


def _clean_line(line):
    import topic_identity
    line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line or "").strip().strip('"').strip()
    line = topic_identity.tidy(normalize_topic(line))
    return line if 15 <= len(line) <= 200 and not line.endswith(":") else ""


def suggest_prompt(agent, description, done):
    avoid = "\n".join(f"- {d}" for d in done[-40:]) or "- (none yet)"
    return (f"You help the '{agent}', which makes low-cost digital products: {description}.\n"
            f"Suggest {ASK_FOR} NEW, specific product ideas for this niche. Each idea: one line, under 25 words, "
            "naming the buyer who actually does that job (musician gear: musicians; SaaS MRR: SaaS founders). "
            "Never pad names with Daily, Small Online, repeated buyer words or repeated format words.\n"
            "Do not repeat or closely resemble any of these ideas already used:\n"
            f"{avoid}\n"
            "Rules: no food, recipes, fishing or farming; no income, health, medical or job promises; "
            "no brand names. Answer with the list only, one idea per line.")


def _ask(llm, prompt):
    try:
        try:
            return llm(prompt, size="small")
        except TypeError:
            return llm(prompt)
    except Exception:
        return None


def fresh_tasks(recipe, db_path=None, llm=None, now=None, pick=PICK):
    """Return up to `pick` (3) research tasks with topics never used before, or None when the recipe is not a
    niche recipe in the usual format (then its fixed tasks are used as before)."""
    tasks = [t for t in recipe.get("tasks", []) if t.get("kind") == "research"]
    parsed = [split_topic(t.get("payload", {}).get("topic", "")) for t in tasks]
    if not tasks or not all(parsed):
        return None
    niche = recipe.get("name") or parsed[0][0]
    agent = parsed[0][0]
    own_suffix = {idea: suf for _, idea, suf in parsed}           # starter topics keep their own wording
    strictest = max((suf for _, _, suf in parsed), key=len)      # AI topics get the most careful notes
    stamp = (now or datetime.datetime.now(datetime.timezone.utc)).isoformat(timespec="seconds")
    import workforce  # lazy: keeps imports light for tests
    conn = connect(db_path)
    for _, idea, _ in parsed:   # starter topics seed the pool once
        conn.execute("INSERT OR IGNORE INTO niche_topics (niche, idea, status, source, ts) VALUES (?, ?, 'new', "
                     "'recipe', ?)", (niche, idea, stamp))
    import season    # COC-1: in-season ideas (fixed calendar) go first while the season's window is open
    buying = season.buying_ideas(niche, now)
    for idea in season.ideas_for(niche, now) + [season.with_year(seed, now) for seed in PRIORITY_SEEDS.get(niche, ())]:
        conn.execute("INSERT OR IGNORE INTO niche_topics (niche, idea, status, source, ts) VALUES (?, ?, 'new', "
                     "?, ?)", (niche, idea, 'season2027' if idea in buying else 'priority', PRIORITY_TS))
    conn.commit()
    done = done_topics(niche, db_path, agent)

    def available():
        rows = conn.execute("SELECT idea,source FROM niche_topics WHERE niche = ? AND status = 'new' ORDER BY ts, rowid",
                            (niche,)).fetchall()
        ideas = [idea for idea, source in rows if (source != 'season2027' or idea in buying)
                 and not any(similar(idea, d) for d in done)]
        return sorted(ideas, key=lambda idea: buying.index(idea) if idea in buying else len(buying))

    pool = available()
    if len(pool) < pick and llm is not None:
        known = [r[0] for r in conn.execute("SELECT idea FROM niche_topics WHERE niche = ?", (niche,))] + done
        reply = _ask(llm, suggest_prompt(agent, recipe.get("description", niche), done)) or ""
        for line in reply.splitlines():
            idea = _clean_line(line)
            if not idea or workforce.off_limits(idea) or any(similar(idea, k) for k in known):
                continue
            conn.execute("INSERT OR IGNORE INTO niche_topics (niche, idea, status, source, ts) VALUES "
                         "(?, ?, 'new', 'ai', ?)", (niche, idea, stamp))
            known.append(idea)
        conn.commit()
        pool = available()
    picked = []
    for idea in pool:
        if len(picked) == pick:
            break
        if any(similar(idea, p) for p in picked):
            continue
        picked.append(idea)
        conn.execute("UPDATE niche_topics SET status = 'used', used_ts = ? WHERE niche = ? AND idea = ?",
                     (stamp, niche, idea))
    conn.commit()
    conn.close()
    agent_field = tasks[0].get("payload", {}).get("agent", agent)
    import topic_identity
    return [{"kind": "research", "priority": tasks[0].get("priority", 5),
             "payload": {"agent": agent_field, "topic": normalize_topic(f"[{agent}] {topic_identity.idea(idea)}{own_suffix.get(idea, strictest)}")}}
            for idea in picked]


def pool_status(niche, db_path=None):
    conn = connect(db_path)
    rows = dict(conn.execute("SELECT status, COUNT(*) FROM niche_topics WHERE niche = ? GROUP BY status",
                             (niche,)).fetchall())
    conn.close()
    return {"new": rows.get("new", 0), "used": rows.get("used", 0)}
