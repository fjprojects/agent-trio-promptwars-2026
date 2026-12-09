"""Event-type knowledge base used for demo mode and for coverage checks."""
from __future__ import annotations

PRESETS: dict[str, dict] = {
    "wedding": {
        "label": "Wedding",
        "start_hour": 15,
        "heavy_setup": True,
        "per_guest": (120, 650),
        "budget": [
            ("Venue & ceremony space", 22, "Ceremony site, reception hall, tables, chairs and insurance"),
            ("Catering & beverages", 29, "Plated dinner, cocktail hour, bar service and service staff"),
            ("Photography & video", 10, "Two shooters, highlight film and an edited gallery"),
            ("Florals & decor", 10, "Ceremony arch, centerpieces, candles and draping"),
            ("Music & entertainment", 9, "Ceremony quartet and reception DJ"),
            ("Attire & beauty", 7, "Bridal party attire, hair and makeup"),
            ("Stationery & favors", 3, "Invitations, seating chart, signage and guest gifts"),
            ("Transport & lodging", 5, "Guest shuttle, couple's car and hotel block deposit"),
            ("Contingency", 5, "Weather reserve and last-minute vendor substitutions"),
        ],
        "schedule": [
            (0, 60, "Guest arrival and welcome drinks", "Host"),
            (60, 30, "Ceremony", "Officiant"),
            (90, 60, "Cocktail hour and photographs", "Photographer"),
            (150, 60, "Reception dinner service", "Catering lead"),
            (210, 25, "Speeches and toasts", "MC"),
            (235, 40, "Cake cutting and first dance", "DJ"),
            (275, 120, "Open dancing", "DJ"),
            (395, 30, "Send-off and guest departure", "Transport lead"),
        ],
        "checklist": {
            "8 weeks out": [
                "Confirm venue contract, capacity and insurance certificate",
                "Book caterer, tastings and final menu direction",
                "Send save-the-dates and open the guest list",
            ],
            "4 weeks out": [
                "Send invitations and track RSVPs weekly",
                "Lock photographer, florist and music contracts",
                "Order attire and schedule final fittings",
            ],
            "1 week out": [
                "Confirm final guest count and seating chart",
                "Share the minute-by-minute run sheet with every vendor",
                "Prepare vendor payment envelopes and gratuities",
            ],
            "Day of": [
                "Vendor load-in and setup walkthrough",
                "Assign a guest-point-of-contact for questions",
                "Collect gifts, cards and personal items at the end",
            ],
        },
        "required": ["Catering & beverages", "Venue & ceremony space", "Contingency"],
        "requirements": [
            {
                "label": "Dietary and allergy plan",
                "any": ["dietary", "allerg"],
                "detail": "Guests with allergies need a named plan before the caterer locks the menu.",
                "fix": "Collect dietary and allergy needs from every guest and send them to the caterer.",
            },
            {
                "label": "Vendor payment schedule",
                "any": ["payment", "deposit", "invoice"],
                "detail": "Deposits and final balances have no dates, so cash flow is unplanned.",
                "fix": "Publish a payment schedule with deposit and balance dates for every vendor.",
            },
            {
                "label": "Seating chart and guest list",
                "any": ["seating", "rsvp", "guest list"],
                "detail": "No seating plan is tracked, so the room layout is unknown.",
                "fix": "Build the seating chart and confirm the final guest list with the venue.",
            },
        ],
    },
    "conference": {
        "label": "Conference",
        "start_hour": 9,
        "heavy_setup": True,
        "per_guest": (90, 900),
        "budget": [
            ("Venue & breakout rooms", 24, "Main hall, breakout rooms, Wi-Fi and power"),
            ("AV, staging & streaming", 18, "PA, microphones, screens, recording and live stream"),
            ("Catering & refreshments", 20, "Coffee breaks, lunch and closing reception"),
            ("Speakers & program", 12, "Speaker fees, travel and honoraria"),
            ("Marketing & registration", 7, "Registration platform, badge printing and promotion"),
            ("Swag & materials", 5, "Badges, lanyards, printed programs and gifts"),
            ("Staffing & volunteers", 6, "Event crew, ushers and volunteer meals"),
            ("Contingency", 8, "No-show speakers, extra AV and overrun buffer"),
        ],
        "schedule": [
            (0, 45, "Registration and coffee", "Registration lead"),
            (45, 20, "Welcome and opening keynote", "Program lead"),
            (65, 45, "Session block 1", "Program lead"),
            (110, 20, "Coffee break and networking", "Catering lead"),
            (130, 50, "Panel discussion", "Program lead"),
            (180, 60, "Lunch service", "Catering lead"),
            (240, 45, "Session block 2", "Program lead"),
            (285, 20, "Break", "Catering lead"),
            (305, 40, "Closing keynote", "Program lead"),
            (345, 75, "Networking reception", "Host"),
        ],
        "checklist": {
            "8 weeks out": [
                "Lock venue, room layout and breakout capacity",
                "Publish the speaker lineup and call for sessions",
                "Open registration and set ticket tiers",
            ],
            "4 weeks out": [
                "Confirm AV supplier and run a stage plot review",
                "Collect slide decks and speaker bios",
                "Book catering with dietary options",
            ],
            "1 week out": [
                "Print badges and finalize the run of show",
                "Send speaker and volunteer briefings",
                "Test the live stream and recording setup",
            ],
            "Day of": [
                "Doors open and registration desk check",
                "AV sound check 60 minutes before doors",
                "Collect feedback forms and session recordings",
            ],
        },
        "required": ["AV, staging & streaming", "Catering & refreshments", "Contingency"],
        "requirements": [
            {
                "label": "Dietary and allergy plan",
                "any": ["dietary", "allerg"],
                "detail": "Catering cannot quote without dietary counts.",
                "fix": "Collect dietary and allergy needs at registration and send them to catering.",
            },
            {
                "label": "Registration and check-in",
                "any": ["regist", "badge", "check-in"],
                "detail": "No check-in flow is planned for a large room.",
                "fix": "Add a registration and badge check-in block with a named owner.",
            },
            {
                "label": "AV and stream test",
                "any": ["av ", "sound check", "stream"],
                "detail": "The stage technology has no test slot, so failures appear live.",
                "fix": "Schedule an AV and live stream test before doors open.",
            },
        ],
    },
    "birthday": {
        "label": "Birthday party",
        "start_hour": 17,
        "heavy_setup": False,
        "per_guest": (35, 300),
        "budget": [
            ("Venue & rentals", 20, "Private room, tables, chairs and linens"),
            ("Food & drinks", 32, "Grazing table, main course, cake and soft drinks"),
            ("Entertainment", 15, "DJ, games, photo booth or performer"),
            ("Decor & balloons", 12, "Balloon arch, table styling and candles"),
            ("Cake & desserts", 8, "Custom cake plus a dessert assortment"),
            ("Photography", 6, "Two-hour photo coverage and edited album"),
            ("Favors & extras", 4, "Guest favors, candles and signage"),
            ("Contingency", 3, "Extra drinks, ice runs and small surprises"),
        ],
        "schedule": [
            (0, 45, "Guest arrival and music", "Host"),
            (45, 45, "Games and activities", "Activities lead"),
            (90, 30, "Food and drinks service", "Catering lead"),
            (120, 20, "Cake and happy birthday", "Host"),
            (140, 60, "Open dance floor", "DJ"),
            (200, 30, "Farewell and gift pick-up", "Host"),
        ],
        "checklist": {
            "6 weeks out": [
                "Book the venue and confirm guest capacity",
                "Choose a theme and order invitations",
                "Book DJ, entertainer or photo booth",
            ],
            "3 weeks out": [
                "Confirm the menu and cake design",
                "Order balloons and decor pieces",
                "Plan games and a music playlist",
            ],
            "1 week out": [
                "Confirm final headcount with the caterer",
                "Buy candles, ice and non-perishable supplies",
                "Charge cameras and prepare a photo backdrop",
            ],
            "Day of": [
                "Set up decor two hours before guests arrive",
                "Chill drinks and plate desserts",
                "Assign a helper for gifts and cleanup",
            ],
        },
        "required": ["Food & drinks", "Cake & desserts", "Contingency"],
        "requirements": [
            {
                "label": "Dietary and allergy plan",
                "any": ["dietary", "allerg"],
                "detail": "Party food is shared, so one missed allergy is a safety risk.",
                "fix": "Collect dietary and allergy needs from every guest and label the food.",
            },
            {
                "label": "Cleanup plan",
                "any": ["cleanup", "clean up", "teardown"],
                "detail": "Nobody is assigned to clear the room at the end.",
                "fix": "Assign a cleanup crew and a time for teardown.",
            },
            {
                "label": "Music and playlist",
                "any": ["music", "playlist", "dj"],
                "detail": "There is no plan for sound or background music.",
                "fix": "Lock a playlist or DJ and confirm the sound equipment.",
            },
        ],
    },
    "gala": {
        "label": "Corporate gala",
        "start_hour": 18,
        "heavy_setup": True,
        "per_guest": (150, 1200),
        "budget": [
            ("Venue & production", 25, "Ballroom, stage build, lighting and power"),
            ("Catering & bar", 28, "Seated dinner, bar package and service staff"),
            ("Entertainment & host", 13, "Band, host or awards presenter"),
            ("Awards & staging", 8, "Trophies, backdrop, AV and rehearsal"),
            ("Branding & print", 7, "Signage, programs, invitations and table styling"),
            ("Staffing & security", 8, "Event crew, security and cloakroom"),
            ("Photography & video", 5, "Red-carpet coverage and highlight film"),
            ("Contingency", 6, "Production overruns and guest additions"),
        ],
        "schedule": [
            (0, 45, "Red carpet and welcome reception", "Host"),
            (45, 30, "Guests seated and opening remarks", "MC"),
            (75, 60, "Dinner service", "Catering lead"),
            (135, 40, "Awards presentation", "MC"),
            (175, 25, "Entertainment set", "Band"),
            (200, 60, "Dessert, networking and photos", "Host"),
            (260, 30, "Closing remarks and departures", "Host"),
        ],
        "checklist": {
            "10 weeks out": [
                "Confirm ballroom, stage and production companies",
                "Lock the awards list and judging criteria",
                "Build the guest list and VIP seating plan",
            ],
            "4 weeks out": [
                "Approve run of show with AV and lighting",
                "Order trophies, signage and printed programs",
                "Confirm dietary requirements and bar package",
            ],
            "1 week out": [
                "Run a full technical rehearsal",
                "Print seating cards and name badges",
                "Brief security and cloakroom staff",
            ],
            "Day of": [
                "Production load-in and light check",
                "Host briefing 45 minutes before doors",
                "Collect awards and media files after the show",
            ],
        },
        "required": ["Catering & bar", "Entertainment & host", "Contingency"],
        "requirements": [
            {
                "label": "Dietary and allergy plan",
                "any": ["dietary", "allerg"],
                "detail": "A seated dinner needs dietary counts with the final headcount.",
                "fix": "Collect dietary and allergy needs and send them to the caterer.",
            },
            {
                "label": "Security and cloakroom",
                "any": ["security", "cloakroom"],
                "detail": "No security or cloakroom cover is planned for a formal event.",
                "fix": "Book security and cloakroom staff and brief them on access rules.",
            },
            {
                "label": "Technical rehearsal",
                "any": ["rehearsal", "sound check", "run-through"],
                "detail": "The awards show has no rehearsal slot.",
                "fix": "Schedule a full technical rehearsal the day before or the morning of.",
            },
        ],
    },
    "launch": {
        "label": "Product launch",
        "start_hour": 17,
        "heavy_setup": True,
        "per_guest": (100, 900),
        "budget": [
            ("Venue & build", 26, "Space rental, build crew and set dressing"),
            ("AV & demo stations", 20, "Screens, sound, demo hardware and streaming"),
            ("Catering & bar", 18, "Canapes, drinks and bar staff"),
            ("Branding & content", 12, "Signage, stage graphics and photo content"),
            ("PR & media", 10, "Press outreach, media kit and photographer"),
            ("Staffing & hospitality", 8, "Greeters, demo hosts and cloakroom"),
            ("Guest gifts", 2, "Branded take-home items"),
            ("Contingency", 4, "Backup hardware and extra crew time"),
        ],
        "schedule": [
            (0, 40, "Press and guest arrival", "Host"),
            (40, 25, "Keynote and product reveal", "Founder"),
            (65, 40, "Live demo", "Product lead"),
            (105, 25, "Press Q&A", "Comms lead"),
            (130, 90, "Hands-on demo stations and drinks", "Demo lead"),
            (220, 30, "Media interviews and wrap", "Comms lead"),
        ],
        "checklist": {
            "8 weeks out": [
                "Set the launch date and venue with build access",
                "Confirm the demo hardware and software freeze",
                "Draft the press list and media kit",
            ],
            "3 weeks out": [
                "Lock the keynote script and demo flow",
                "Approve signage and stage graphics",
                "Send press invites and confirm RSVPs",
            ],
            "1 week out": [
                "Run two full rehearsals with the demo hardware",
                "Prepare offline backup demos for every station",
                "Brief staff on talking points and Q&A",
            ],
            "Day of": [
                "Load-in, network test and hardware burn-in",
                "Final demo check 60 minutes before doors",
                "Send the press kit and photos within 24 hours",
            ],
        },
        "required": ["AV & demo stations", "Venue & build", "Contingency"],
        "requirements": [
            {
                "label": "Offline backup demo",
                "any": ["backup", "offline"],
                "detail": "A live demo with no fallback fails in front of press.",
                "fix": "Prepare an offline backup demo for every station.",
            },
            {
                "label": "Press and RSVP list",
                "any": ["press", "media", "rsvp"],
                "detail": "No press list or RSVP tracking is in place.",
                "fix": "Build the press list and track RSVPs with a hard deadline.",
            },
            {
                "label": "Rehearsal",
                "any": ["rehearsal", "run-through"],
                "detail": "The keynote and demo flow are unrehearsed.",
                "fix": "Run two full rehearsals with the demo hardware.",
            },
        ],
    },
    "generic": {
        "label": "Private event",
        "start_hour": 18,
        "heavy_setup": False,
        "per_guest": (40, 400),
        "budget": [
            ("Venue & rentals", 22, "Space rental, furniture and linens"),
            ("Food & beverages", 30, "Menu, drinks and service staff"),
            ("Entertainment & activities", 14, "Music, host or activity provider"),
            ("Decor & styling", 10, "Florals, lighting and table styling"),
            ("Photography", 7, "Event coverage and edited photos"),
            ("Staffing", 7, "Greeters, servers and cleanup crew"),
            ("Print & favors", 4, "Invitations, signage and guest gifts"),
            ("Contingency", 6, "Buffer for guest additions and overruns"),
        ],
        "schedule": [
            (0, 45, "Guest arrival and welcome drinks", "Host"),
            (45, 60, "Main program", "Host"),
            (105, 60, "Food service", "Catering lead"),
            (165, 30, "Speeches or activity", "MC"),
            (195, 90, "Music and social time", "DJ"),
            (285, 30, "Farewell", "Host"),
        ],
        "checklist": {
            "6 weeks out": [
                "Confirm the venue and guest capacity",
                "Send invitations and start the guest list",
                "Book catering and entertainment",
            ],
            "3 weeks out": [
                "Lock the menu, drinks and dietary options",
                "Order decor and printed materials",
                "Plan the run of show",
            ],
            "1 week out": [
                "Confirm final guest count with vendors",
                "Prepare a vendor contact sheet and payment schedule",
                "Buy supplies and backup essentials",
            ],
            "Day of": [
                "Setup two hours before guests arrive",
                "Brief staff on the run of show",
                "Collect leftovers and settle vendor balances",
            ],
        },
        "required": ["Food & beverages", "Venue & rentals", "Contingency"],
        "requirements": [
            {
                "label": "Dietary and allergy plan",
                "any": ["dietary", "allerg"],
                "detail": "No dietary needs are collected from guests.",
                "fix": "Collect dietary and allergy needs and share them with the caterer.",
            },
            {
                "label": "Cleanup plan",
                "any": ["cleanup", "clean up", "leftover", "teardown"],
                "detail": "Nobody owns teardown and waste removal.",
                "fix": "Assign a cleanup crew and a teardown time.",
            },
            {
                "label": "Vendor payment schedule",
                "any": ["payment", "invoice", "balance"],
                "detail": "Deposits and balances have no dates.",
                "fix": "Publish a payment schedule with deposit and balance dates.",
            },
        ],
    },
}

KEYWORDS = [
    ("wedding", ["wedding", "marriage", "bridal", "engagement"]),
    ("conference", ["conference", "summit", "workshop", "meetup", "seminar", "hackathon", "symposium"]),
    ("birthday", ["birthday", "anniversary", "baby shower", "graduation", "retirement"]),
    ("gala", ["gala", "corporate", "company", "awards", "retreat", "fundraiser", "dinner"]),
    ("launch", ["launch", "product", "opening", "showcase", "premiere"]),
]


def preset_for(event_type: str) -> dict:
    text = event_type.lower()
    for key, words in KEYWORDS:
        if any(word in text for word in words):
            return {"key": key, **PRESETS[key]}
    return {"key": "generic", **PRESETS["generic"]}
