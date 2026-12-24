"""kdp_packs.py - six printable packs for our own shop (U1-I-1), from the same ideas as six paperbacks but with other pages.

A buyer who wants to print at home buys here; a buyer who wants a bound book buys on Amazon. install(draft_writer) adds the
specs to the no-AI Draft writer; docs/U1-HANDOFF-shop-packs.patch lets the lead wire that into proven_specs_p1. Drafts still
pass the checker and the council and wait for the owner. Record-keeping only, no promises.
"""

TOPICS = {   # paperback make: (agent, topic the writer matches with the keys below)
    "market_days": ("ADHD Planners Agent", "printable craft fair booth planner with display sketches, packing lists and a weekend sales tally for makers"),
    "order_book": ("ADHD Planners Agent", "printable custom order forms with a quote page, approval page and care card for handmade sellers"),
    "home_care": ("ADHD Planners Agent", "printable new home binder with a moving-in walk, contractor quotes and appliance cards for first-time homeowners"),
    "car_log": ("ADHD Planners Agent", "printable vehicle binder with a used car inspection list, repair quotes and a road trip page for drivers"),
    "garden_log": ("ADHD Planners Agent", "printable garden planner with crop rotation, seed starting dates and a pest diary for raised bed gardeners"),
    "kids_reading": ("ADHD Planners Agent", "printable reading challenge kit with story maps, bookmarks and a reading interview for children"),
}


def specs(_planner):
    return [
        _planner("planner", "Craft Fair Event", ("craft", "fair", "booth", "display", "tally", "makers"),
                 "Fair weekends feel chaotic when the display, the packing and the sales notes live on loose paper.",
                 ["Display Sketch (Sections: Table From The Front, Heights And Boxes, Sign Text)",
                  "Packing By Box (Sections: Box One, Box Two, Box Three, Last In First Out)",
                  "Weekend Sales Tally (Sections: Product, Saturday, Sunday, Left Over)",
                  "Fair Application (Sections: Organizer, Photos Sent, Deadline, Answer)",
                  "After The Fair (Sections: What Visitors Asked, What To Make More, Next Fair)"],
                 [("Makers", "makers who sell at craft fairs on weekends"),
                  ("New Sellers", "new sellers who prepare their first booth")],
                 ["craft fair planner", "booth planner", "vendor checklist", "market planner", "printable planner"]),
        _planner("planner", "Custom Order Forms", ("custom", "order", "forms", "quote", "approval", "handmade"),
                 "Custom orders go wrong when sizes, colors and changes are only agreed in messages.",
                 ["Order Request (Sections: Customer Wish, Size, Colors, Needed By)",
                  "Quote Page (Sections: Materials, Hours, Extras, Valid Until)",
                  "Approval Page (Sections: Sketch Version, Changes Asked, Agreed On)",
                  "Care Card (Sections: How To Clean, How To Store, How To Reach Me)",
                  "Order Review (Sections: Time Planned, Time Needed, What To Change)"],
                 [("Handmade Sellers", "handmade sellers who take custom orders"),
                  ("Small Studios", "small studios that agree on work with customers")],
                 ["custom order form", "order form", "handmade business", "quote template", "printable forms"]),
        _planner("planner", "New Home Binder", ("new", "home", "binder", "moving-in", "contractor", "homeowners"),
                 "The first months in a new home bring many small facts that nobody can find again later.",
                 ["Moving-In Walk (Sections: Room, What I Saw, Photo Taken, Who Fixes It)",
                  "Contractor Quotes (Sections: Job, Company, What Is Included, Decision)",
                  "Appliance Cards (Sections: Machine, Model Number, Bought On, Manual Is Here)",
                  "First Year Jobs (Sections: First Month, First Winter, First Spring, Can Wait)",
                  "Shut-Off Points (Sections: Water, Power, Heating, Where The Tools Are)"],
                 [("New Homeowners", "new homeowners in their first year"),
                  ("Home Movers", "people who move into an older house")],
                 ["home binder", "new home planner", "homeowner binder", "house checklist", "printable binder"]),
        _planner("planner", "Vehicle Binder", ("vehicle", "used", "car", "inspection", "road", "drivers"),
                 "Car papers, quotes and trip notes are hard to find when they are spread over the glove box and the kitchen.",
                 ["Used Car Inspection (Sections: Outside, Inside, Test Drive, Questions To The Seller)",
                  "Repair Quotes (Sections: Problem, Shop, What Is Included, Decision)",
                  "Road Trip Page (Sections: Route, Stops, Packed, Fuel Stops)",
                  "Family Car Sharing (Sections: Who Needs It, Day, Back By, Fuel Left)",
                  "Papers In One Place (Sections: Paper, Number, Valid Until, Where It Is)"],
                 [("Drivers", "drivers who keep one car for many years"),
                  ("Used Car Buyers", "people who look at several used cars")],
                 ["vehicle binder", "car checklist", "used car inspection", "road trip planner", "printable binder"]),
        _planner("planner", "Raised Bed Garden", ("garden", "raised", "bed", "crop", "seed", "pest"),
                 "Raised beds are small, so one unplanned spring can fill them with the wrong plants.",
                 ["Crop Rotation (Sections: Bed, Last Year, This Year, Next Year)",
                  "Seed Starting (Sections: Plant, Start Indoors, Move Outside, Seedlings Kept)",
                  "Pest Diary (Sections: What I Saw, On Which Plant, What I Tried, Result)",
                  "Watering Plan (Sections: Bed, Dry Weeks, Rain Weeks, Who Waters)",
                  "Season Review (Sections: Grew Well, Took Too Much Room, Try Next Year)"],
                 [("Raised Bed Gardeners", "gardeners with two to six raised beds"),
                  ("New Gardeners", "new gardeners who plan their first season")],
                 ["garden planner", "raised bed planner", "crop rotation", "seed starting", "printable planner"]),
        _planner("planner", "Reading Challenge Kit", ("reading", "challenge", "story", "bookmarks", "interview", "children"),
                 "Children stop writing about books when every page asks for the same summary.",
                 ["Story Map (Sections: Place, People, Problem, How It Ends)",
                  "Bookmarks To Color (Sections: My Bookmark, A Bookmark For A Friend)",
                  "Reading Interview (Sections: Three Questions, Answers, Best Tip)",
                  "Monthly Challenge (Sections: This Month I Try, Books, Done On)",
                  "My Book Awards (Sections: Funniest Book, Bravest Hero, Best Last Page)"],
                 [("Parents", "parents who read with children at home"),
                  ("Teachers", "teachers who run a class reading corner")],
                 ["reading challenge", "kids reading log", "story map", "book report", "printable for kids"]),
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
