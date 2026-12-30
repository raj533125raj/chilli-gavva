"""Phone, Packs: the texts about ready Packs, one Pack, today's Posts, the week and the marketing files.
Cut out of telegram_inbox.py (Y3-L-11); nothing here talks to Telegram."""
import json
import os
import re

import guardrails
from owner_titles import owner_title
from phone_base import _scrub_outgoing, owner_card


def _format_size(size_bytes: int) -> str:
    """Format file size into human readable string."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def _find_ready_packs(products_dir=None):
    """Return all ready upload packs as sorted list of (num, title, path)."""
    import pathlib
    import product_builder
    base = pathlib.Path(products_dir or product_builder.PRODUCTS_DIR)
    packs = []
    if base.is_dir():
        search_dirs = []
        if (base / "upload").is_dir():
            search_dirs.append(base / "upload")
        search_dirs.append(base)
        seen = set()
        for sdir in search_dirs:
            try:
                entries = sorted(sdir.iterdir())
            except OSError:
                continue
            for p in entries:
                try:
                    if not p.is_dir() or p.name == "upload" or p.resolve() in seen:
                        continue
                    if (p / "product.zip").is_file() and (p / "listing.txt").is_file() and (p / "checklist.txt").is_file():
                        seen.add(p.resolve())
                        m = re.match(r"^(\d+)", p.name)
                        num = int(m.group(1)) if m else None
                        title = "Ready Pack"
                        try:
                            txt = (p / "listing.txt").read_text(encoding="utf-8", errors="replace")
                            m_title = re.search(r"^Title:\s*(.+)$", txt, re.MULTILINE)
                            if m_title:
                                title = m_title.group(1).strip()
                            else:
                                title = p.name
                        except Exception:
                            pass
                        packs.append((num, owner_title(p), p))
                except OSError:
                    continue
    packs.sort(key=lambda x: (x[0] if x[0] is not None else 999999, str(x[2])))
    return packs


def ready_packs_text(page=1, products_dir=None):
    """Format ready upload packs, 10 per page, with pagination hints."""
    import math
    packs = _find_ready_packs(products_dir=products_dir)
    if not packs:
        return "No ready upload packs found."

    total_packs = len(packs)
    page_size = 10
    total_pages = max(1, math.ceil(total_packs / page_size))

    try:
        page_num = int(page) if page is not None else 1
    except (ValueError, TypeError):
        page_num = 1
    if page_num < 1:
        page_num = 1
    if page_num > total_pages:
        page_num = total_pages

    start_idx = (page_num - 1) * page_size
    page_items = packs[start_idx:start_idx + page_size]

    lines = [f"Ready Upload Packs ({page_num}/{total_pages}):"]
    for num, title, _ in page_items:
        prefix = f"#{num}" if num is not None else "-"
        lines.append(f"{prefix} {title}")

    if page_num < total_pages:
        lines.append(f"\nSend /packs {page_num + 1} for next page.")
    return "\n".join(lines)


@owner_card("/post today pampandi; ready Posts techukondi.")
def today_posts_text(plan_path=None, products_dir=None, date=None):
    """Load or build the post plan and return today's post text <= 1200 chars."""
    import post_planner
    plan_file = plan_path or post_planner.PLAN_PATH
    prod_dir = products_dir or "exported_content/products"
    # CCH-4: the plan holds ready posts only (checked Pins / carousels); it is refreshed, never rebuilt from
    # plain pack images
    post_planner.refresh_ready_plan(prod_dir, plan_path=plan_file)
    plan = post_planner.load_plan(plan_file)
    return post_planner.today_text(plan, date=date)


@owner_card("/drafts pampandi; waiting Drafts chudandi.")
def today_product_text(db_path=None, now=None):
    """CCG-4: the product path under /today (last 24 h): drafts waiting, proposals, approved, built, needs fix."""
    try:
        import daily_report
        return "Product path (last 24h):\n" + "\n".join(daily_report.product_path_lines(db_path, now))
    except Exception as exc:   # the post plan must still show
        return f"Product path: chupinchalekapoyanu ({type(exc).__name__})"


@owner_card("/today pampandi; migilina Posts chudandi.")
def mark_post_done_text(n, plan_path=None, products_dir=None, date=None):
    """Mark post N as done, atomically save plan, and return confirmation + week summary."""
    import post_planner
    plan_file = plan_path or post_planner.PLAN_PATH
    plan = post_planner.load_plan(plan_file)      # CCH-4: never rebuilt here, so marks go to the real plan

    if n is None or n < 1:
        return "Please specify a valid post number: /posted <number> (e.g. /posted 1)"

    ok = post_planner.mark_posted(plan, date=date, n=n)
    if not ok:
        return f"Could not mark post {n} as done. Check /today for available posts."

    post_planner.save_plan(plan, plan_file)
    summary = post_planner.week_summary(plan, date=date)
    return f"Sare, post {n} done ✓\n{summary}"


def _find_pack_target(aid, products_dir=None):
    """Find the directory path of ready pack aid, or None."""
    import pathlib
    import product_builder
    base = pathlib.Path(products_dir or product_builder.PRODUCTS_DIR)
    if not base.is_dir():
        return None
    search_dirs = []
    if (base / "upload").is_dir():
        search_dirs.append(base / "upload")
    search_dirs.append(base)
    for sdir in search_dirs:
        try:
            entries = sorted(sdir.iterdir())
        except OSError:
            continue
        for p in entries:
            try:
                if not p.is_dir() or p.name == "upload":
                    continue
                if re.match(rf"^{aid}(?:-.*)?$", p.name):
                    if (p / "product.zip").is_file() and (p / "listing.txt").is_file() and (p / "checklist.txt").is_file():
                        return p
            except OSError:
                continue
    return None


def upload_pack_listing_text(aid, db_path=None, products_dir=None):
    target = _find_pack_target(aid, products_dir=products_dir)
    if target:
        try:
            raw = (target / "listing.txt").read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            return f"Could not read pack #{aid}: {exc}"
        try:
            import upload_pack
            upload_pack._check_money(raw, f"pack #{aid} listing")
        except ValueError:
            return f"Pack #{aid} contains a money amount; owner must set price."
        clean = []
        for line in raw.splitlines():
            if ".zip" in line.lower() or "/" in line or os.sep in line:
                continue
            clean.append(line)
        return _scrub_outgoing("\n".join(clean).strip())
    try:
        import product_pipeline
        return product_pipeline.pack_text(aid, db_path)
    except Exception:
        return f"No ready upload pack found for #{aid}."


def pack_detail_text(aid, db_path=None, products_dir=None, marketing_dir=None):
    """Return detailed pack information: files with sizes, deep QA verdict, marketing assets, and listing lint."""
    import pathlib
    target = _find_pack_target(aid, products_dir=products_dir)
    if not target:
        try:
            import product_pipeline
            pipe_text = product_pipeline.pack_text(aid, db_path)
            if "No approved upload pack" not in pipe_text and "not ready yet" not in pipe_text:
                return _scrub_outgoing(pipe_text)
        except Exception:
            pass
        return f"No ready upload pack found for #{aid}."

    # Validate no money amounts in listing.txt
    listing_path = target / "listing.txt"
    listing_raw = ""
    if listing_path.is_file():
        try:
            listing_raw = listing_path.read_text(encoding="utf-8", errors="replace")
            import upload_pack
            upload_pack._check_money(listing_raw, f"pack #{aid} listing")
        except ValueError:
            return f"Pack #{aid} contains a money amount; owner must set price."
        except Exception as exc:
            return f"Could not read pack #{aid}: {exc}"

    # Extract title
    title = f"Pack #{aid}"
    m_title = re.search(r"^Title:\s*(.+)$", listing_raw, re.MULTILINE)
    if m_title:
        title = m_title.group(1).strip()
    else:
        title = target.name

    lines = [f"Pack #{aid}: {owner_title(target)}\n"]

    # 1. Files (names + sizes)
    lines.append("Files:")
    file_items = []
    try:
        for f in sorted(target.iterdir()):
            if f.is_file():
                try:
                    size_str = _format_size(f.stat().st_size)
                    file_items.append(f"- {f.stem} ({f.suffix.lstrip('.') or 'file'}, {size_str})")
                except OSError:
                    file_items.append(f"- {f.stem} ({f.suffix.lstrip('.') or 'file'})")
    except OSError:
        pass
    if file_items:
        lines.extend(file_items)
    else:
        lines.append("- (no files found)")
    lines.append("")

    # 2. Deep QA verdict
    qa_verdict = "unknown"
    qa_score = None
    try:
        import product_qa_deep
        qa_res = product_qa_deep.check_folder(str(target))
        if isinstance(qa_res, dict):
            qa_verdict = qa_res.get("verdict", "unknown")
            qa_score = qa_res.get("score")
    except Exception:
        qa_verdict = "check skipped"

    if qa_score is not None:
        lines.append(f"Deep QA: {qa_verdict} (score: {qa_score})")
    else:
        lines.append(f"Deep QA: {qa_verdict}")

    # 3. Marketing files ready (carousel/pins/reel/blog yes-no)
    mkt_base = pathlib.Path(marketing_dir or "exported_content/marketing")
    pack_slug = target.name

    carousel_ready = False
    pins_ready = False
    reel_ready = False
    blog_ready = False

    candidate_mkt_dirs = []
    if mkt_base.is_dir():
        p_exact = mkt_base / pack_slug
        if p_exact.is_dir():
            candidate_mkt_dirs.append(p_exact)
        m_id = str(aid)
        for child in mkt_base.iterdir():
            if child.is_dir() and (child.name == m_id or child.name.startswith(f"{m_id}-")):
                if child not in candidate_mkt_dirs:
                    candidate_mkt_dirs.append(child)

    for cdir in candidate_mkt_dirs:
        car_dir = cdir / "carousel"
        if car_dir.is_dir() and any(car_dir.glob("*.png")):
            carousel_ready = True
        pins_dir = cdir / "pins"
        if pins_dir.is_dir() and (any(pins_dir.glob("*.png")) or (pins_dir / "pins.json").is_file()):
            pins_ready = True
        reel_dir = cdir / "reel"
        if reel_dir.is_dir() and (any(reel_dir.glob("*.png")) or (reel_dir / "reel.txt").is_file()):
            reel_ready = True
        if (cdir / "blog.md").is_file():
            blog_ready = True

    lines.append(
        f"Marketing: carousel={'yes' if carousel_ready else 'no'}, "
        f"pins={'yes' if pins_ready else 'no'}, "
        f"reel={'yes' if reel_ready else 'no'}, "
        f"blog={'yes' if blog_ready else 'no'}"
    )

    # 4. listing_lint result if listing_lint.py exists (import guarded)
    try:
        import listing_lint  # type: ignore
        lint_fn = getattr(listing_lint, "lint_listing", None)
        folder_fn = getattr(listing_lint, "lint_folder", None)
        if callable(lint_fn):
            lines.append(f"Listing lint: {lint_fn(str(target))}")
        elif callable(folder_fn):
            results, ok = folder_fn(str(target))
            fails = sum(1 for r in results if r[1] == "FAIL")
            warns = sum(1 for r in results if r[1] == "WARN")
            lines.append(f"Listing lint: {'pass' if ok else 'fail'} ({fails} fail, {warns} warn)")
        else:
            lines.append("Listing lint: available")
    except ImportError:
        pass
    except Exception as exc:
        lines.append(f"Listing lint: error ({type(exc).__name__})")

    details = "\n".join(lines).strip()
    # The owner copies the listing from here, so the full listing text always comes first.
    listing = upload_pack_listing_text(aid, db_path=db_path, products_dir=products_dir)
    room = 3500 - len(listing) - 2
    full_text = listing + ("\n\n" + details[:room] if room > 40 else "")
    return _scrub_outgoing(full_text[:3500])


def week_summary_text(db_path=None, plan_path=None, products_dir=None, date=None):
    """Format this week's counts in Tenglish style: drafts, packs ready, posts done, A/B leaders."""
    import datetime
    import post_planner
    import ab_results

    if date is None:
        ref_dt = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    elif isinstance(date, str):
        ref_dt = datetime.datetime.fromisoformat(date)
    elif isinstance(date, datetime.date) and not isinstance(date, datetime.datetime):
        ref_dt = datetime.datetime.combine(date, datetime.time.min)
    else:
        ref_dt = date

    start_of_week = (ref_dt - datetime.timedelta(days=ref_dt.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    since_iso = start_of_week.isoformat()

    conn = guardrails.connect(db_path)
    try:
        made = conn.execute("SELECT COUNT(*) FROM approvals WHERE ts >= ?", (since_iso,)).fetchone()[0]
        approved = conn.execute("SELECT COUNT(*) FROM approvals WHERE status = 'approved' AND decided_ts >= ?", (since_iso,)).fetchone()[0]
        rejected = conn.execute("SELECT COUNT(*) FROM approvals WHERE status = 'rejected' AND decided_ts >= ?", (since_iso,)).fetchone()[0]
    finally:
        conn.close()

    packs = _find_ready_packs(products_dir=products_dir)
    packs_count = len(packs)

    plan_file = plan_path or post_planner.PLAN_PATH
    prod_dir = products_dir or "exported_content/products"
    plan = post_planner.load_plan(plan_file, products_dir=prod_dir)
    posts_str = post_planner.week_summary(plan, date=(ref_dt.date() if isinstance(ref_dt, datetime.datetime) else ref_dt))

    leaders = ab_results.get_all_ab_leaders(db_path=db_path)
    if leaders:
        leader_lines = []
        for lead in leaders:
            leader_lines.append(f"  • Pack #{lead['pack']}: #{lead['title_num']} ({lead['title']}) — {lead['clicks']} clicks 👑")
        ab_section = "A/B Title Leaders:\n" + "\n".join(leader_lines)
    else:
        ab_section = "A/B Title Leaders: Inka clicks record avaledu."

    lines = [
        "🗓️ *Ee Vaaram Summary (This Week)*:\n",
        f"• *Drafts*: {made} made, {approved} approved, {rejected} rejected",
        f"• *Upload packs ready*: {packs_count} packs",
        f"• *Posts*: {posts_str}",
        f"\n{ab_section}\n",
        "Next steps kosam /packs or /today choodandi!",
    ]
    return _scrub_outgoing("\n".join(lines).strip())


# "/marketing 5", "pack 5 marketing" or Tenglish "marketing 5 chupinchu".
_MARKETING_PHRASE = re.compile(
    r"^\s*(?:/marketing\s+(\d{1,6})|pack\s+(\d{1,6})\s+marketing|marketing\s+(\d{1,6})\s+chupinchu)\s*[.!]?\s*$",
    re.IGNORECASE,
)


def parse_marketing_phrase(text):
    """Return the pack number for a /marketing request, or None if this is not one."""
    m = _MARKETING_PHRASE.match((text or "").strip())
    if not m:
        return None
    for group in m.groups():
        if group is not None:
            return int(group)
    return None


def _find_marketing_pack_dir(n, marketing_dir=None):
    """Marketing folder for pack n (exact or '<n>-' prefix names), or None."""
    import pathlib
    # Default: the shared marketing folder, then the private one marketing_auto fills for READY packs
    # (exported_content/products/marketing/<pack>/). Before, files made there were never found.
    bases = [marketing_dir] if marketing_dir else ["exported_content/marketing",
                                                   "exported_content/products/marketing"]
    for base in (pathlib.Path(item) for item in bases):
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            try:
                if child.is_dir() and (child.name == str(n) or child.name.startswith(f"{n}-")):
                    return child
            except OSError:
                continue
    return None


def _marketing_pin_titles(pack_dir):
    """The 5 A/B pin titles: pins.json first, then ab_titles.txt ('#'-lines skipped)."""
    titles = []
    pins_json = pack_dir / "pins" / "pins.json"
    if pins_json.is_file():
        try:
            data = json.loads(pins_json.read_text(encoding="utf-8", errors="replace"))
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("title"):
                        t = str(item["title"]).strip()
                    elif isinstance(item, str) and item.strip():
                        t = item.strip()
                    else:
                        t = ""
                    if t and t not in titles:
                        titles.append(t)
        except (OSError, ValueError):
            pass
    if not titles:
        ab_file = pack_dir / "pins" / "ab_titles.txt"
        if ab_file.is_file():
            try:
                for line in ab_file.read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.lstrip().startswith("#"):
                        continue
                    cleaned = re.sub(r"^\d+[\.\)]\s*", "", line).strip()
                    if cleaned and cleaned not in titles:
                        titles.append(cleaned)
            except OSError:
                pass
    return titles[:5]


def marketing_text(n=None, marketing_dir=None):
    """One message on what exists for pack n in exported_content/marketing/<pack>/ (owner only)."""
    if n is None:
        return "Send /marketing <pack number> (e.g. /marketing 5)."
    try:
        n = int(n)
    except (TypeError, ValueError):
        return "Send /marketing <pack number> (e.g. /marketing 5)."

    pack_dir = _find_marketing_pack_dir(n, marketing_dir)
    if pack_dir is None:
        return f"Pack #{n} ki marketing files inka ledu. /pack {n} tho pack status chudandi."

    lines = [f"Marketing pack #{n}: {owner_title(pack_dir)}"]

    car_dir = pack_dir / "carousel"
    slides = list(car_dir.glob("slide-*.png")) if car_dir.is_dir() else []
    lines.append(f"Carousel: {len(slides)} slides")

    pins_dir = pack_dir / "pins"
    titles = _marketing_pin_titles(pack_dir)
    if pins_dir.is_dir() and (titles or list(pins_dir.glob("pin_*.png")) or (pins_dir / "pins.json").is_file()):
        if titles:
            count_line = f"Pins: {len(list(pins_dir.glob('pin_*.png'))) or len(titles)} (5 A/B titles):"
        else:
            count_line = f"Pins: {len(list(pins_dir.glob('pin_*.png')))}"
        lines.append(count_line)
        for i, t in enumerate(titles, 1):
            lines.append(f"  {i}. {owner_title(t)}")
    else:
        lines.append("Pins: 0")

    reel_dir = pack_dir / "reel"
    frames = list(reel_dir.glob("frame-*.png")) if reel_dir.is_dir() else []
    lines.append(f"Reel frames: {len(frames)}")

    blog_file = pack_dir / "blog.md"
    if blog_file.is_file():
        try:
            words = len(blog_file.read_text(encoding="utf-8", errors="replace").split())
        except OSError:
            words = 0
        lines.append(f"Blog: {words} words")
    else:
        lines.append("Blog: 0 words")

    lines.append(f"LAUNCH.md: {'yes' if (pack_dir / 'LAUNCH.md').is_file() else 'no'}")
    lines.append(f"seo_meta: {'yes' if (pack_dir / 'seo_meta.json').is_file() else 'no'}")
    lines.append(f"Mac lo folder: Marketing/{pack_dir.name}")

    return _scrub_outgoing("\n".join(lines))
