"""Phone, Drafts: the card of one Draft, the waiting list and the answer to approve or reject.
Cut out of telegram_inbox.py (Y3-L-11); nothing here talks to Telegram."""
import re

import guardrails
from owner_titles import owner_title
from phone_base import owner_card


@owner_card("/drafts pampandi; waiting Drafts chudandi.")
def draft_card(item, db_path=None):
    """Short alert text for one draft: title, Checker score, 3-line Council summary."""
    import checker
    import product_council

    lines = [f"#{item['id']} {owner_title(item)}"]

    # 3-line Product Council summary if available
    council_lines = product_council.get_council_card_lines(item["id"], db_path=db_path)
    if council_lines:
        lines.extend(council_lines)
    else:
        review = item.get("review") or ""
        score, reasons = checker.parse_review(review)
        if score is not None:
            lines.append(f"Checker: {score}/100")
            lines += [f"- {r[:60]}" for r in reasons[:2]]
        else:
            m = re.search(r"score (\d+)\s*/\s*100", review)
            if m:
                lines.append(f"Checker: {m.group(1)}/100")
                import qa_checklist
                reasons = qa_checklist.top_reasons_from_review(review)
                lines += [f"- {r[:60]}" for r in reasons[:2]]
            else:
                lines.append("Checker: not checked yet")
    return "\n".join(lines)


def _ensure_checked(items, db_path=None):
    import checker
    for it in items:
        rev = it.get("review") or ""
        if not rev:
            full_item = guardrails.get_approval(it["id"], db_path) or it
            if full_item.get("kind") == "scout_idea":
                continue
            payload = full_item.get("payload") or ""
            res = checker.check_draft(payload, it.get("title") or "", db_path=db_path)
            new_rev = checker.format_review(res["score"], res["reasons"], verdict=res.get("verdict", "pass"), fallback=res.get("fallback", False))
            guardrails.set_review(it["id"], new_rev, db_path)
            it["review"] = new_rev


def _score(review):
    m = re.search(r"(\d+)\s*/\s*100", review or "")
    return f" [{m.group(1)}/100]" if m else ""


def list_text(db_path=None):
    import auto_approve
    drafts, proposals = auto_approve.split_waiting(db_path)
    if not drafts and not proposals:
        return "No drafts waiting. ✅"
    lines = [f"{len(drafts)} draft(s) waiting:" if drafts else "No drafts waiting. ✅"]
    lines += [f"#{it['id']} {owner_title(it)}{_score(it.get('review'))}" for it in drafts[:15]]
    if len(drafts)>15: lines.append(f"Inka {len(drafts)-15} drafts: /drafts")
    if proposals:
        lines.append(f"Proposals waiting: {len(proposals)} (product drafts kaadu)")
        lines += [f"Proposal #{it['id']} {owner_title(it)}" for it in proposals[:5]]
    lines.append("Reply /view ID to read, /approve ID or /reject ID.")
    return '\n'.join(lines)


def view_text(approval_id, db_path=None):
    item = guardrails.get_approval(approval_id, db_path)
    if not item:
        return f"Draft #{approval_id} not found."
    review = item.get("review") or "no review yet"
    return (f"#{item['id']} [{item['status']}] {owner_title(item)}\nReview: {review}\n\n"
            f"{item.get('payload') or ''}")


def missing_number_text(cmd, db_path=None):
    """Shown when a command needs a draft number: list the REAL waiting drafts, not a made-up example."""
    items = guardrails.pending(db_path)
    if not items:
        return "No drafts are waiting right now."
    ids = [f"#{it['id']}" for it in items[:15]]
    more = f" and {len(items) - 15} more" if len(items) > 15 else ""
    return f"Waiting: {', '.join(ids)}{more}. Send /{cmd} {items[0]['id']}"


def decide_text(ids, approved, db_path=None):
    if not ids:
        return missing_number_text("approve" if approved else "reject", db_path)
    done, skipped = [], []
    for i in ids:
        (done if guardrails.decide(i, approved, db_path) else skipped).append(i)
    word = "Approved" if approved else "Rejected"
    out = []
    if done:
        out.append(f"{word}: " + ", ".join(f"#{i}" for i in done))
    if skipped:
        out.append("Not changed (not found or already decided): " + ", ".join(f"#{i}" for i in skipped))
    return "\n".join(out)
