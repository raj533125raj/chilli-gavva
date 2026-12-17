"""Q1-B-1: February season proven specs for the no-AI Draft writer (draft_writer.write_rules_draft).

Three separate buyer jobs (niche_scores_feb scores each >= 25/35):
- Shared Savings Goals Tracker for couples (sheets; the couples_budget builder): two people saving together for shared goals.
- Wedding Budget Planner (sheets): planned vs paid per category, vendors and due dates.
- 2027 Self-Care Habit Tracker (dated planner PDF): small self-care habits ticked month by month.

proven_specs_p1.specs() adds these, so the lead's existing draft-writer wiring installs them too (no new handoff).
Record-keeping tools only: no financial advice, no health or medical claims, no promises.
Same shapes product_builder's fallback_spec turns into real files ("Tab N Name (Columns: ...)",
"Page N Name (Sections: ...)"). No "for 2027" wording: the rules Checker reads "for <words>" as a buyer phrase.
"""


def specs(_sheet, _planner, _notion=None):
    return [
        _sheet("Shared Savings Goals Tracker", ("couples", "partners", "savings", "goals", "together", "shared",
                                                 "valentine", "joint"),
               "Saving together is hard to keep up when each partner tracks shared goals in a different place.",
               ["Shared Goals (Columns: Goal, Target Amount, Target Date, Notes)",
                "Monthly Contributions (Columns: Month, Partner, Goal, Amount Added)",
                "Goal Progress (Columns: Goal, Saved Amount, Left To Save, Status)"],
               [("Couples", "couples saving together for a trip, a home or other shared goals"),
                ("Partners", "partners who plan their shared savings once a month")],
               ["couples budget", "savings goals", "shared savings", "budget spreadsheet", "google sheets budget"],
               how=["Make a copy of the workbook in Google Sheets or open it in Excel.",
                    "Write your shared goals on the Shared Goals tab.",
                    "Log what each partner adds every month on the Monthly Contributions tab.",
                    "Check the Goal Progress tab together once a month; this is a record-keeping tool, not financial advice."]),
        _sheet("Wedding Budget Planner", ("wedding", "engaged", "vendors", "venue", "ceremony", "reception",
                                          "couples", "planner"),
               "Wedding costs are easy to lose track of when quotes, deposits and due dates sit in different messages.",
               ["Budget Categories (Columns: Category, Planned Amount, Paid Amount, Left To Pay)",
                "Vendors (Columns: Vendor, Service, Contact Notes, Deposit Due, Status)",
                "Payment Schedule (Columns: Due Date, Vendor, Amount Due, Paid, Notes)"],
               [("Engaged Couples", "engaged couples planning their wedding budget together"),
                ("Wedding Planners", "people helping a family member organise wedding costs")],
               ["wedding budget", "wedding planner", "budget spreadsheet", "vendor tracker", "google sheets template"],
               how=["Make a copy of the workbook in Google Sheets or open it in Excel.",
                    "Write your planned amount for each category on the Budget Categories tab.",
                    "Add every vendor and deposit date on the Vendors tab.",
                    "Tick payments on the Payment Schedule tab as you make them; this is a record-keeping tool."]),
        _planner("dated_planner", "2027 Self-Care Habit Tracker", ("self-care", "selfcare", "self", "care", "habit",
                                                                  "habits", "rest", "routine"),
                 "Small self-care habits slip first in a busy month when nothing reminds you to tick them off.",
                 ["Self-Care Habit List (Sections: Habit, When I Do It, Notes)",
                  "Monthly Self-Care Grid (Sections: Habit, Days 1-31, Notes)",
                  "Weekly Reflection (Sections: What Helped, What To Try, Next Week)"],
                 [("Adults", "busy adults making regular time for small self-care habits"),
                  ("Parents", "parents fitting small self-care habits into family weeks")],
                 ["self care planner", "habit tracker", "2027 planner", "printable planner", "monthly planner"],
                 extra_inside=("2027 year overview page", "12 monthly calendar pages, January to December 2027")),
    ]
