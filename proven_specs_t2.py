"""proven_specs_t2.py — four January packs for the no-AI Draft writer (T2-J-1), built by the deep planner:

- 2027 Goals And Habits Weekly Planner, Semester Assignment Planner (students), Cleaning And Home Routine Planner,
  Meeting And Project Notes Planner. Only the first one has dates: twelve real month pages for 2027.

install(draft_writer) adds them; docs/T2-HANDOFF-january-drafts.patch lets chat S1 wire that into proven_specs_p1.
Drafts still pass the checker and the council and wait for the owner. Record-keeping only, no promises.
"""

TOPICS = {   # agent, topic: words the writer matches with the keys below
    "goals_2027": ("ADHD Planners Agent", "printable 2027 goals, habits and weekly planner kit with goal steps for adults who want one place for the new year"),
    "semester": ("ADHD Planners Agent", "printable student semester planner with timetable, assignment list and exam countdown for college students"),
    "home": ("ADHD Planners Agent", "printable cleaning and home routine planner with room lists and a weekly chore plan for busy households"),
    "meeting": ("ADHD Planners Agent", "printable meeting and project notes planner with agendas, decisions and open points for team leads"),
}


def specs(_planner):
    return [
        _planner("planner", "2027 Goals And Habits Weekly", ("kit", "steps", "goals", "habits", "weekly", "place"),
                 "Goals, habits and weekly plans drift apart when each one lives in a different notebook.",
                 ["Year Overview (Sections: Three Goals For The Year, Dates That Are Fixed, What I Leave Out)",
                  "Goal Steps (Sections: Goal, First Step, Next Step, Done By)",
                  "Habit Choice (Sections: Habit, When I Do It, Smallest Version)",
                  "Weekly Plan (Sections: Three Main Tasks, Habits This Week, Notes)",
                  "Quarter Check (Sections: What Moved Forward, What To Drop, Next Quarter)"],
                 [("Adults", "adults who want goals, habits and weeks in one place"),
                  ("Parents", "parents who plan their own goals beside family weeks")],
                 ["2027 planner", "goal planner", "habit tracker", "weekly planner", "printable planner"]),
        _planner("planner", "Semester Assignment", ("semester", "timetable", "assignment", "countdown", "college", "student"),
                 "Classes, hand-in dates and exams are easy to mix up when they are noted in different places.",
                 ["Semester Overview (Sections: My Courses, Important Dates, Goals For This Semester)",
                  "Course Page (Sections: Teacher And Room, What Counts For The Grade, Materials)",
                  "End Of Semester Review (Sections: What Worked, What To Change, Next Semester)"],
                 [("College Students", "college students with several courses at once"),
                  ("Evening Learners", "adults who study beside a job")],
                 ["semester planner", "student planner", "assignment tracker", "exam planner", "printable planner"]),
        _planner("planner", "Cleaning And Home Routine", ("cleaning", "home", "routine", "room", "chore", "households"),
                 "Housework feels endless when nobody can see what is done and what can wait.",
                 ["Rooms And Tasks (Sections: Kitchen, Bathroom, Living Room, Bedrooms)",
                  "Weekly Chore Plan (Sections: Who Does What, Laundry Days, Can Wait)",
                  "Seasonal Jobs (Sections: Spring, Summer, Autumn, Winter)"],
                 [("Busy Households", "busy households that share the housework"),
                  ("Flat Sharers", "people who share a flat and its chores")],
                 ["cleaning planner", "home routine", "chore chart", "household planner", "printable planner"]),
        _planner("planner", "Meeting And Project Notes", ("meeting", "project", "notes", "agendas", "decisions", "leads"),
                 "Decisions from a meeting get lost when notes, tasks and dates are written on loose paper.",
                 ["Project On One Page (Sections: Purpose, People, Important Dates, Risks)",
                  "Meeting Notes (Sections: Agenda, Decisions, Next Steps)",
                  "Project Review (Sections: What Went Well, What To Change, Thank You Notes)"],
                 [("Team Leads", "team leads who run several meetings a week"),
                  ("Volunteers", "volunteers who organise a club or an event")],
                 ["meeting notes", "project planner", "agenda template", "work planner", "printable planner"]),
    ]


def install(module):
    """Add the specs to draft_writer.PROVEN once. Returns the count added."""
    have = {(spec["kind"], spec["job"]) for spec in module.PROVEN}
    fresh = [spec for spec in specs(module._planner) if (spec["kind"], spec["job"]) not in have]
    for spec in fresh:
        spec["keys"] = {key.lower() for key in spec["keys"]}
    module.PROVEN.extend(fresh)
    return len(fresh)


def uninstall(module):
    jobs = {spec["job"] for spec in specs(module._planner)}
    module.PROVEN[:] = [spec for spec in module.PROVEN if spec["job"] not in jobs]
