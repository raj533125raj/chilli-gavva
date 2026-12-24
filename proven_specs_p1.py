"""P1-A-2 / P1-C / P1-I: more proven specs for the no-AI Draft writer (draft_writer.write_rules_draft).

Live 16 Dec: "Packs 0 build" and an empty ready buffer. One cause: with the AI down the rules writer can write
only ~17 different Drafts in total (every other angle is "already used" or too similar), and none for the
January products. Each spec here is a separate buyer job with its own tabs/pages, written in the shapes
product_builder's fallback_spec turns into real files (sheets "Tab N Name (Columns: ...)", planner
"Page N Name (Sections: ...)").

Wiring (lead applies docs/P1-HANDOFF-draft-writer.patch): the last lines of draft_writer.py call
install(module). Tests call install() themselves. Record-keeping tools only: no tax, money or medical advice.
"""

TOPIC_SEEDS = {
    # niche_topics.PRIORITY_SEEDS reads these (January products, picked before other ideas)
    "niche_freelancer_trackers": [
        "Google Sheets freelancer tax set-aside tracker that logs each payment and the share moved to a "
        "separate savings pot, for self-employed freelancers, with a how-to-use tab",
        "Google Sheets subscription and renewal tracker for freelancers and small business owners who pay for "
        "several online tools, with renewal dates and a cancel-or-keep list",
    ],
    "niche_resume_bundle": [
        "Google Sheets job application tracker with application status, follow-up dates and interview notes "
        "for job seekers applying to many roles in the new year",
    ],
    "niche_budget_sheets": [
        "Google Sheets sinking funds savings tracker for families saving for yearly costs such as holidays, "
        "car repairs and school fees, with a how-to-use tab",
        "Google Sheets family monthly budget for 2027 with a yearly overview, monthly bills and a spending log "
        "for families starting a fresh budget in January",
    ],
    "niche_planners_2027": [
        "printable 2027 habit tracker planner with a monthly habit grid, a weekly check-in page and a "
        "year-end review page for adults building new habits in the new year",
    ],
}


def specs(_sheet, _planner, _notion=None):
    """The extra proven specs, built with draft_writer's own helpers (no circular import)."""
    return [
        _sheet("Payment Set-Aside Tracker", ("set-aside", "tax", "self-employed", "freelancer", "freelancers", "pot",
                                         "savings", "payment"),
               "Self-employed income arrives in uneven payments, so the money kept aside for tax is easy to lose track of.",
               ["Payments Received (Columns: Date, Client, Amount Received, Notes)",
                "Set-Aside Log (Columns: Date, Payment, Set Aside Amount, Moved To Pot)",
                "Quarter Summary (Columns: Quarter, Received Total, Set Aside Total, Notes)"],
               [("Freelancers", "self-employed freelancers who keep tax money aside from each payment"),
                ("Independent Contractors", "independent contractors paid by several clients")],
               ["tax set aside", "freelancer tracker", "self employed", "google sheets template", "payment log"],
               how=["Make a copy of the workbook in Google Sheets or open it in Excel.",
                    "Log every payment on the Payments Received tab.",
                    "Record the amount you choose to move aside on the Set-Aside Log tab.",
                    "Check the Quarter Summary; this is a record-keeping tool, not tax advice."]),
        _sheet("Subscription And Renewal Tracker", ("subscription", "subscriptions", "renewal", "renewals", "online",
                                                    "tools", "cancel"),
               "Monthly and yearly tool subscriptions renew quietly, and a forgotten renewal is noticed only after it is paid.",
               ["Subscriptions (Columns: Tool, Plan, Cost Amount, Billing Cycle, Renewal Date)",
                "Renewal Calendar (Columns: Month, Tool, Renewal Date, Status)",
                "Keep Or Cancel (Columns: Tool, Used This Month, Decision, Notes)"],
               [("Small Business Owners", "small business owners who manage team tool subscriptions"),
                ("Freelancers", "freelancers who pay for several online tools")],
               ["subscription tracker", "renewal tracker", "online subscriptions", "google sheets template",
                "small business sheet"]),
        _sheet("Job Application Tracker", ("job", "application", "applications", "interview", "follow-up", "seekers",
                                           "status", "roles"),
               "Applying to many roles at once makes it easy to forget where each application stands and when to follow up.",
               ["Applications (Columns: Company, Role, Date Applied, Status, Link)",
                "Follow-Ups (Columns: Company, Follow-up Date, Method, Done)",
                "Interview Notes (Columns: Company, Interview Date, Questions Asked, Notes)"],
               [("Job Seekers", "job seekers applying to many roles in the new year"),
                ("Graduates", "graduates applying for a first full-time job")],
               ["job application tracker", "job search tracker", "interview notes", "google sheets template",
                "job seekers"],
               how=["Make a copy of the workbook in Google Sheets or open it in Excel.",
                    "Add each application on the Applications tab the day you apply.",
                    "Set a follow-up date on the Follow-Ups tab and tick it when done.",
                    "Write interview questions and notes on the Interview Notes tab."]),
        _sheet("Sinking Funds Savings Tracker", ("sinking", "funds", "savings", "yearly", "costs", "holidays", "repairs"),
               "Yearly costs such as holidays, car repairs and school fees arrive all at once unless money is set aside month by month.",
               ["Funds (Columns: Fund, Target Amount, Target Month, Saved Amount)",
                "Deposits (Columns: Date, Fund, Deposit Amount, Notes)",
                "Withdrawals (Columns: Date, Fund, Amount Used, Reason)"],
               [("Families", "families saving for yearly costs month by month"),
                ("Couples", "couples saving together for planned yearly costs")],
               ["sinking funds", "savings tracker", "budget spreadsheet", "google sheets budget", "family budget"]),
        _sheet("2027 Family Monthly Budget", ("2027", "family", "families", "fresh", "january", "yearly", "overview"),
               "A new year starts with new bills and goals, and a budget kept in several places is hard to restart in January.",
               ["Yearly Summary (Columns: Month, Income Amount, Bills Total, Spending Total, Balance)",
                "Monthly Bills (Columns: Bill, Due Day, Amount, Paid)",
                "Spending Log (Columns: Date, Item, Category, Amount)",
                "Goals (Columns: Goal, Target Amount, Saved Amount, Notes)"],
               [("Families", "families starting a fresh budget in January 2027"),
                ("Parents", "parents planning household bills for the new year")],
               ["2027 budget", "family budget", "monthly budget", "google sheets budget", "budget spreadsheet"]),
        _planner("dated_planner", "2027 Habit Tracker", ("habit", "habits", "grid", "check-in", "year-end", "building"),
                 "New-year habits fade when there is no simple place to tick them off and look back.",
                 ["Habit List (Sections: Habit, Why It Matters, Start Date)",
                  "Monthly Habit Grid (Sections: Habit, Days 1-31, Notes)",
                  "Weekly Check-In (Sections: What Went Well, What Got In The Way, Next Week)",
                  "Year-End Review (Sections: Habits Kept, Habits Dropped, Next Year)"],
                 [("Adults", "adults building new habits in the new year"),
                  ("Students", "students building study and sleep routines")],
                 ["habit tracker", "2027 planner", "printable planner", "habit grid", "new year goals"],
                 # Q1-0B: no "for 2027" here: the rules Checker reads "for <words>" as the buyer, and a 4th 2027 planner in
                 # one week then lost 25 points as a "repeated audience phrase ('2027')".
                 extra_inside=("2027 year overview page", "12 monthly calendar pages, January to December 2027")),
    ]


def _all_specs(module):
    """P1 specs plus the Q1 February specs (proven_specs_q1), so one install covers both."""
    out = specs(module._sheet, module._planner, getattr(module, "_notion", None))
    try:
        import proven_specs_q1
        out += proven_specs_q1.specs(module._sheet, module._planner, getattr(module, "_notion", None))
    except ImportError:
        pass
    try:                                             # T1-K-1: five January workbooks
        import proven_specs_t1
        out += proven_specs_t1.specs(module._sheet)
    except ImportError:
        pass
    try:                                             # T2-J-1: four January planners
        import proven_specs_t2
        out += proven_specs_t2.specs(module._planner)
    except ImportError:
        pass
    try:                                             # U1-I-1: six printable packs from the paperback ideas
        import kdp_packs
        out += kdp_packs.specs(module._planner)
    except ImportError:
        pass
    for name in ("app_packs", "india_packs", "template_packs", "book_packs"):      # V1-V4: used as soon as the file exists
        try:
            out += __import__(name).specs(module)       # may use module._sheet, module._planner and module._notion
        except ImportError:
            continue
    return out


def install(module):
    """Add the specs to draft_writer.PROVEN once (keys lower-cased like the module's own specs). Returns the count added."""
    have = {(spec["kind"], spec["job"]) for spec in module.PROVEN}
    added = 0
    for spec in _all_specs(module):
        if (spec["kind"], spec["job"]) in have:
            continue
        spec["keys"] = {key.lower() for key in spec["keys"]}
        module.PROVEN.append(spec)
        added += 1
    return added


def uninstall(module):
    """Remove the specs again (tests)."""
    jobs = {spec["job"] for spec in _all_specs(module)}
    module.PROVEN[:] = [spec for spec in module.PROVEN if spec["job"] not in jobs]
