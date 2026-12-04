"""What to collect. Edit this file to change topics, search terms or how many readings to keep.

Targets (plan, Stage 1): ~200 Simple Wikipedia + ~60 Frontiers for Young Minds + ~40 Global Voices.
"""

# Demo vocabulary (prototype lists). Simple Wikipedia searches pair these with topic words so the
# library contains articles where the words really appear.
TEACHER_WORDS = ["significant", "maintain", "influence", "establish", "approach", "consequence",
                 "contribute", "adapt", "recognize", "achieve", "allocate", "essential"]
PERSONAL_WORDS = ["curiosity", "resilient", "explore", "negotiate", "focus", "improve",
                  "deliberate", "transform", "reliable"]
DEMO_WORDS = TEACHER_WORDS + PERSONAL_WORDS

TOPICS = ["Psychology", "Health", "Technology", "Business", "Science", "Sports"]

# ---------------------------------------------------------------- Simple English Wikipedia
SIMPLEWIKI_API = "https://simple.wikipedia.org/w/api.php"
SIMPLEWIKI_DELAY = 1.0          # seconds between requests
SIMPLEWIKI_CAP = {              # max readings kept per topic (total 200)
    "Psychology": 40, "Health": 40, "Technology": 40, "Business": 30, "Science": 30, "Sports": 20,
}
# Full-text search queries per topic. Results are taken in order until the cap is reached.
SIMPLEWIKI_QUERIES = {
    "Psychology": ["psychology", "memory", "habit", "emotion", "motivation", "learning", "stress",
                   "attention", "behavior", "personality", "decision making", "curiosity", "sleep brain"],
    "Health": ["health", "exercise", "nutrition", "sleep", "disease prevention", "vaccine", "diet",
               "mental health", "public health", "hygiene", "heart", "immune system"],
    "Technology": ["technology", "computer", "internet", "artificial intelligence", "software",
                   "smartphone", "robot", "engineering", "renewable energy", "electric car", "programming"],
    "Business": ["business", "economy", "company", "marketing", "trade", "money", "bank",
                 "management", "entrepreneur", "negotiation", "advertising"],
    "Science": ["science", "climate change", "experiment", "evolution", "ecosystem", "ocean",
                "planet", "chemistry", "biology", "environment", "pollution"],
    "Sports": ["sport", "football", "olympic games", "athlete", "tennis", "basketball", "training",
               "team sport", "marathon", "coach"],
}
# Extra queries: a demo word + a topic word, e.g. "maintain health". Helps word coverage.
SIMPLEWIKI_WORD_QUERIES_PER_TOPIC = 6
SIMPLEWIKI_TOPIC_WORD = {"Psychology": "behavior", "Health": "health", "Technology": "technology",
                         "Business": "company", "Science": "scientists", "Sports": "sport"}
SIMPLEWIKI_STOP_HEADINGS = {"references", "related pages", "other websites", "notes", "sources",
                            "further reading", "gallery", "external links", "bibliography", "footnotes",
                            "see also", "other pages"}

# ---------------------------------------------------------------- Frontiers for Young Minds
FRYM_BASE = "https://kids.frontiersin.org"
FRYM_DELAY = 2.0
FRYM_MAX_ARTICLES = 40          # each article usually becomes 2–4 readings
# Section slug -> app topic. "View all articles" page: {FRYM_BASE}/articles/<slug>
FRYM_SECTIONS = {
    "neuroscience-and-psychology": "Psychology",
    "human-health": "Health",
    "engineering-and-technology": "Technology",
    "mathematics-and-economics": "Business",
    "earth-sciences": "Science",
    "biodiversity": "Science",
    "astronomy-and-physics": "Science",
    "chemistry-and-materials": "Science",
}
FRYM_PER_SECTION = {"neuroscience-and-psychology": 10, "human-health": 10, "engineering-and-technology": 8,
                    "mathematics-and-economics": 4, "earth-sciences": 2, "biodiversity": 2,
                    "astronomy-and-physics": 2, "chemistry-and-materials": 2}
# Known article URLs (checked on 2026-12-04), used if a section page lists too few.
FRYM_SEED_URLS = {
    "Psychology": ["https://kids.frontiersin.org/articles/10.3389/frym.2026.1689005",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1900102",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1681331",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1649370",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1669558",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1723690"],
    "Health": ["https://kids.frontiersin.org/articles/10.3389/frym.2026.1904674",
               "https://kids.frontiersin.org/articles/10.3389/frym.2026.1881366",
               "https://kids.frontiersin.org/articles/10.3389/frym.2026.1845973",
               "https://kids.frontiersin.org/articles/10.3389/frym.2026.1829826",
               "https://kids.frontiersin.org/articles/10.3389/frym.2026.1684490"],
    "Technology": ["https://kids.frontiersin.org/articles/10.3389/frym.2026.1783561",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1767990",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1808300",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1748164",
                   "https://kids.frontiersin.org/articles/10.3389/frym.2026.1768401"],
    "Science": ["https://kids.frontiersin.org/articles/10.3389/frym.2026.1648257",
                "https://kids.frontiersin.org/articles/10.3389/frym.2026.1695228",
                "https://kids.frontiersin.org/articles/10.3389/frym.2026.1699332",
                "https://kids.frontiersin.org/articles/10.3389/frym.2026.1768077",
                "https://kids.frontiersin.org/articles/10.3389/frym.2026.1629049",
                "https://kids.frontiersin.org/articles/10.3389/frym.2026.1678122"],
}
FRYM_STOP_HEADINGS = {"glossary", "conflict of interest", "acknowledgments", "acknowledgements",
                      "ai tool statement", "references", "original source article", "author contributions",
                      "funding", "article information", "related articles", "citation", "copyright"}

# ---------------------------------------------------------------- Global Voices
GV_DELAY = 2.0
GV_FEED = "https://globalvoices.org/-/topics/{slug}/feed/"
GV_TOPICS = {                    # feed slug -> app topic (None = classify later with AI)
    "health": "Health",
    "technology": "Technology",
    "science": "Science",
    "economics-business": "Business",
    "sport": "Sports",
    "education": None,
}
GV_PER_TOPIC = 8                 # articles per feed (total ~40-48)
GV_FEED_PAGES = 3                # WordPress feed pages to read (?paged=2, 3)
