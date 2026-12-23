"""resume_profiles.py — which buyer a resume kit is for (T2-D-1): its people, letters, word families and pages.

The live packs are found by their approval number; any other resume draft by the words of its name, else it gets the
general kit with all ten job families.
"""
import re

import deep_docs
import resume_letters
import resume_words
import resume_words_special

_BASE_FILES = [
    "**Resume, 4 layouts:** each one as a filled example and as an empty file.",
    "**Cover letters:** six complete letters, and the same six empty with hints.",
    "**Emails and word bank:** short texts to copy and change."]

PROFILES = {
    "general": {
        "guide_title": "Resume Kit: Help Guide", "special_group": "Your search week",
        "tagline": "From the job notice to a clean resume that people and programs can read.",
        "intro": "For everyday jobs in offices, shops, warehouses, care and service.",
        "bank_intro": "Opening lines, result lines and skills for ten kinds of work",
        "keyword_example": ["calendar management", "3", "yes", "Skills; first point of my last role"],
        "special_fact": "A weekly search plan and the ten-second test"},
    "professional": {
        "guide_title": "Professional Job Set: Help Guide", "special_group": "Results and pay",
        "tagline": "For people with experience who want their results to be seen.",
        "intro": "For specialists and team leads with several years of work behind them.",
        "bank_intro": "Opening lines, result lines and skills for five professional fields",
        "keyword_example": ["month-end closing", "2", "yes", "Summary; first point at Alder Creek"],
        "special_fact": "Worksheets for result stories and the pay talk"},
    "builder": {
        "guide_title": "Resume Builder Set: Help Guide", "special_group": "Build your proof",
        "tagline": "For graduates and career changers who have more to show than they think.",
        "intro": "For a first job after school or study, and for a change into a new field.",
        "bank_intro": "Lines that also fit study projects, side jobs and a first year at work",
        "keyword_example": ["planning", "2", "yes", "Skills: weekly rota; course project"],
        "special_fact": "Worksheets that translate old experience into new skills"},
    "showcase": {
        "guide_title": "Skill Showcase Resume: Help Guide", "special_group": "Skills and portfolio",
        "tagline": "Skill matrix, timeline, portfolio and awards in a layout that programs can still read.",
        "intro": "For makers, designers and developers whose work is the best argument.",
        "bank_intro": "Result lines for people who show finished work",
        "keyword_example": ["print preparation", "2", "yes", "Skill matrix, row 4"],
        "special_fact": "Worksheets for the skill matrix, portfolio, timeline and awards"},
    "remote": {
        "guide_title": "Remote Resume Pack: Help Guide", "special_group": "Remote skills",
        "tagline": "Show that you work well without a shared office.",
        "intro": "For work from home, hybrid roles and teams in several time zones.",
        "bank_intro": "Result lines for work that also happens at a distance",
        "keyword_example": ["asynchronous communication", "2", "yes", "Remote working skills, first point"],
        "special_fact": "A remote-skills list and a home office check"},
}

BY_ID = {30: "general", 56: "professional", 58: "builder", 89: "showcase", 90: "remote", 57: "social"}
_WORDS = [("social", r"\bsocial media\b|\bhashtags?\b|\bsocial\b.*\b(?:toolkit|optimi[sz]er)\b"),
          ("remote", r"\bremote\b|\bwork from home\b|\bvirtual assistant\b"),
          ("showcase", r"\bskill showcase\b|\bportfolio\b|\bvisual resume\b|\bcreatives?\b|\bdesigners?\b"),
          ("builder", r"\bgraduates?\b|\bcareer chang\w+|\bfirst job\b|\bstudents?\b|\bresume builder\b|\bentry[- ]level\b"),
          ("professional", r"\bprofessionals?\b|\bexecutives?\b|\bmanagers?\b")]


def key_for(spec):
    """The buyer named in the spec, else the live pack's own, else the words of the product name."""
    if spec.get("resume_profile") in set(PROFILES) | {"social"}:
        return spec["resume_profile"]
    # Numbers repeat in test databases: a live number counts only when the name does not say something else.
    listing = spec.get("listing") or {}
    text = " ".join([str(spec.get("name") or ""), str(spec.get("short_name") or "").replace("-", " "),
                     str(listing.get("title") or ""), str(listing.get("buyer") or "")]).lower()
    for key, words in _WORDS:
        if re.search(words, text):
            return key
    return BY_ID.get(spec.get("approval_id"), "general")


def for_spec(spec):
    key = key_for(spec)
    if key == "social":
        try:
            import deep_social
        except ModuleNotFoundError:
            key = "general"
        else:
            return {"key": key, "build": deep_social.build}
    return dict(PROFILES[key], key=key, people=deep_docs.PEOPLE[key], letters=resume_letters.LETTERS[key],
                families=resume_words_special.SPECIAL.get(key) or list(resume_words.FAMILIES.values()),
                file_words=[line.replace("**", "") for line in _BASE_FILES] +
                           ["Job tracker: a workbook with follow-up dates. Guide: this file. Layouts ZIP: every Word file in US Letter and A4."])
