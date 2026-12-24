"""What stands first on the home page and in the Pinterest feeds, month by month until December 2027 (job U3-J).

Each row: first day, last day, heading, free pages (the first 3 that are online are shown), shop topics (one pack each), pages whose pins go out first.
Only pages that are online are ever shown, so a row may name a page that comes later (the 2028 calendar, from 1 July 2027).
The New-Year block (26 December to 15 January) is the first row. After the last row the block is gone by itself.
"""
import datetime as dt

ROWS = (
    ("2026-12-26", "2027-01-15", "Start 2027", ("january-kit", "calendar-2027", "printables/habit-grid"),
     ("planners-2027", "budget", "debt-payoff", "job-search"), ("january-kit", "calendar-2027", "tools/no-spend-month-tracker", "tools/bill-calendar-maker")),
    ("2027-01-16", "2027-01-31", "Exams and new terms", ("tools/exam-countdown-plan", "tools/no-spend-month-tracker", "tools/study-timetable-maker"),
     ("students", "budget", "planners-2027"), ("tools/exam", "tools/study", "blog/study-plan", "blog/how-to-study", "blog/semester", "students")),
    ("2027-02-01", "2027-02-28", "Money in order in February", ("tools/bill-calendar-maker", "tools/savings-challenge-maker", "calendar-2027/february"),
     ("budget", "debt-payoff", "small-business"), ("tools/bill", "tools/savings", "calendar-2027/february", "tools/debt", "budget")),
    ("2027-03-01", "2027-03-31", "Spring: clean home, clear week", ("printables/cleaning-list", "tools/chore-chart-maker", "calendar-2027/march"),
     ("planners-2027", "budget", "job-search"), ("printables/cleaning", "tools/chore", "blog/weekly-cleaning", "calendar-2027/march", "calendar-2027/april")),
    ("2027-04-01", "2027-05-15", "Exam weeks", ("tools/exam-countdown-plan", "tools/study-hours-planner", "printables/study-timetable"),
     ("students", "planners-2027", "job-search"), ("tools/exam", "tools/study", "printables/study", "blog/study-plan", "blog/how-many-hours", "students")),
    ("2027-05-16", "2027-06-30", "Weddings, trips and first jobs", ("printables/packing-list", "tools/savings-goal-date", "printables/job-application-list"),
     ("small-business", "job-search", "budget"), ("printables/packing", "blog/how-to-build-a-vendor", "blog/event-budget", "job-search", "blog/how-to-write-a-resume")),
    ("2027-07-01", "2027-07-31", "Summer plans", ("calendar-2028", "printables/packing-list", "tools/chore-chart-maker", "calendar-2027/august"),
     ("planners-2027", "budget", "job-search"), ("calendar-2028", "printables/packing", "tools/chore", "calendar-2027/july", "calendar-2027/august")),
    ("2027-08-01", "2027-09-15", "Back to school", ("tools/study-timetable-maker", "tools/weekly-schedule-maker", "tools/meal-plan-maker"),
     ("students", "planners-2027", "budget"), ("tools/study", "tools/weekly", "blog/semester", "blog/how-to-break-a-school", "students", "calendar-2028")),
    ("2027-09-16", "2027-10-31", "A calm autumn", ("calendar-2028", "tools/sinking-fund-calculator", "printables/week-planner", "printables/monthly-budget"),
     ("budget", "small-business", "planners-2027"), ("calendar-2028", "tools/sinking", "blog/how-much-to-save", "small-business", "calendar-2027/october")),
    ("2027-11-01", "2027-11-30", "Before the holidays", ("tools/meal-plan-maker", "tools/savings-goal-date", "calendar-2028", "printables/monthly-budget"),
     ("budget", "planners-2027", "small-business"), ("calendar-2028", "tools/meal", "tools/savings-goal", "calendar-2027/november", "budget")),
    ("2027-12-01", "2027-12-31", "Ready for 2028", ("calendar-2028", "printables/goal-page", "printables/bill-list", "printables/habit-grid"),
     ("planners-2027", "budget", "debt-payoff"), ("calendar-2028", "printables/goal", "printables/habit", "printables/bill", "calendar-2027/december")),
)


def _row(day):
    text = day.isoformat() if isinstance(day, dt.date) else str(day)
    return next((r for r in ROWS if r[0] <= text <= r[1]), None)


def front(day):
    """(heading, [pages], [topics]) for the home page on this day, else None."""
    row = _row(day)
    return (row[2], row[3], row[4]) if row else None


def pin_pages(day):
    """Beginnings of the pages whose pins go out first on this day."""
    row = _row(day)
    return row[5] if row else ()
