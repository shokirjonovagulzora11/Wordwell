"""In-memory mock of the Wordwell API (MOCK_MODE=1).

Returns exactly the shapes in docs/api.md so the frontend can be built before
the real database and engine exist. Person 2 replaces these functions with real
ones step by step; the routes in main.py do not change.

Pure Python (no FastAPI import) so it can be tested on its own.
"""
from __future__ import annotations

import copy
import itertools
import re
import unicodedata
from datetime import datetime, timedelta, timezone


class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(d: datetime | None) -> str | None:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


# ---------------------------------------------------------------- fixed data

TRANSLATIONS = {
    "significant": "muhim", "maintain": "saqlamoq", "influence": "ta’sir",
    "establish": "tashkil etmoq", "approach": "yondashuv", "consequence": "oqibat",
    "contribute": "hissa qo‘shmoq", "adapt": "moslashmoq", "recognize": "tanimoq",
    "achieve": "erishmoq", "allocate": "ajratmoq", "essential": "juda muhim",
    "curiosity": "qiziquvchanlik", "resilient": "bardoshli", "explore": "o‘rganmoq",
    "negotiate": "muzokara qilmoq", "focus": "diqqat", "improve": "yaxshilamoq",
    "deliberate": "ongli", "transform": "o‘zgartirmoq", "reliable": "ishonchli",
}
DISTRACTORS = ["rivojlanish", "qaror", "xavf", "imkoniyat", "natija", "tajriba", "maqsad", "sabab"]
TOPIC_ICONS = {"Psychology": "🧠", "Health": "🌿", "Technology": "💻",
               "Business": "💼", "Science": "🔬", "Sports": "⚽"}

TEACHER_WORDS = ["significant", "maintain", "influence", "establish", "approach", "consequence",
                 "contribute", "adapt", "recognize", "achieve", "allocate", "essential"]
PERSONAL_WORDS = ["curiosity", "resilient", "explore", "negotiate", "focus", "improve",
                  "deliberate", "transform", "reliable"]
PRIORITY = {"homework": ["significant", "maintain", "approach", "influence", "contribute", "establish"],
            "personal": ["curiosity", "improve", "explore", "focus", "reliable", "resilient"]}

USERS = [
    {"id": "u_aziza", "name": "Aziza Karimova", "role": "student", "level": "B1", "class_id": "c_b1_4"},
    {"id": "u_javohir", "name": "Javohir Rahimov", "role": "student", "level": "B1", "class_id": "c_b1_4"},
    {"id": "u_teacher", "name": "Dilnoza Teacher", "role": "teacher", "level": None, "class_id": "c_b1_4"},
]
CLASS = {"id": "c_b1_4", "name": "Intermediate B1 · Group 4"}
OTHER_STUDENTS = [  # leaderboard filler
    {"student_id": "u_malika", "name": "Malika Rustamova", "weekly": 940, "all": 5030, "mastered": 42},
    {"student_id": "u_sardor", "name": "Sardor Ismailov", "weekly": 810, "all": 4790, "mastered": 35},
    {"student_id": "u_nilufar", "name": "Nilufar Akbarova", "weekly": 720, "all": 3880, "mastered": 28},
]

DEMO_ATTRIBUTION = "Demo text written by the Wordwell team. Placeholder until real articles are loaded."

READINGS = [
    {"id": "r_101", "title": "Why tiny routines last longer", "topic": "Psychology", "cefr_level": "B1", "paragraphs": [
        "A significant change in behavior often begins with a small decision. Psychologists suggest an approach that people can maintain on difficult days: choose one tiny action and repeat it. A person might read two pages before bed or take a short walk after lunch.",
        "Curiosity can influence which habits we keep. When we explore why something matters to us, it becomes easier to focus and improve. A useful approach is to connect the new action to an existing routine. That connection helps maintain progress.",
        "Progress is not always dramatic. Yet even a significant improvement may grow out of actions that seem almost too small to notice."]},
    {"id": "r_102", "title": "The science of keeping promises to yourself", "topic": "Psychology", "cefr_level": "B1", "paragraphs": [
        "When people promise to change a habit, motivation often feels strong at first. But motivation can disappear quickly. A practical approach is to make the plan so simple that it is easy to maintain even when energy is low.",
        "Scientists studying behavior say the environment can have a significant influence on our choices. If a book sits on the pillow, we may be more likely to read it. Curiosity about our own behavior can help us explore better routines.",
        "Instead of trying to improve everything at once, focus on one action. Maintaining that focus can make gradual progress possible."]},
    {"id": "r_103", "title": "How attention shapes everyday decisions", "topic": "Psychology", "cefr_level": "B1", "paragraphs": [
        "Our attention has a significant influence on the choices we make. When a phone interrupts us, we may lose focus and find it harder to finish a task. One approach is to remove distractions for a short period.",
        "The aim is not to maintain perfect attention for hours. It is to create conditions in which concentration feels possible. Curiosity can help: if we explore the times when we work best, we may discover ways to improve our routines.",
        "A simple approach is often easier to maintain than a complicated plan. Small adjustments can make a significant difference over several weeks."]},
    {"id": "r_104", "title": "Why sleep supports learning", "topic": "Psychology", "cefr_level": "B1", "paragraphs": [
        "Sleep has a significant influence on how people remember information. When students sleep well, they may find it easier to focus the next day. A sensible approach to learning includes both practice and enough rest.",
        "Keeping a regular bedtime is not always easy to maintain. Curiosity about sleep can encourage people to explore their routines, such as when they drink coffee or use a phone. Small changes can improve the quality of rest.",
        "Experts often recommend an approach that people can maintain, rather than a perfect schedule. Even modest adjustments can have a significant effect."]},
    {"id": "r_107", "title": "Walking as an everyday habit", "topic": "Health", "cefr_level": "B1", "paragraphs": [
        "A short walk may have a significant influence on how people feel during the day. Doctors often recommend an approach that is simple enough to maintain: start with ten minutes rather than a difficult fitness plan.",
        "Curiosity can encourage people to explore different routes through their neighborhood. Some walkers focus on breathing or the sounds around them. This can improve their mood and help maintain motivation.",
        "A significant benefit of a gentle approach is that it fits ordinary life. A walk after lunch is easier to repeat than a demanding routine."]},
    {"id": "r_108", "title": "Why drinking water becomes a routine", "topic": "Health", "cefr_level": "B1", "paragraphs": [
        "Water supports many processes in the body, yet people sometimes forget to drink it. A practical approach is to keep a glass nearby, making the habit easier to maintain throughout the day.",
        "Our surroundings have a significant influence on behavior. Curiosity about daily patterns can help us explore when we forget to drink. Instead of trying to improve every habit, focus on one reminder that works.",
        "A simple approach may not seem significant at first, but repeating it can help maintain a useful routine."]},
    {"id": "r_109", "title": "How rest helps people recover", "topic": "Health", "cefr_level": "B1", "paragraphs": [
        "After a busy week, rest can have a significant influence on energy and concentration. A healthy approach is to notice early signs of tiredness rather than waiting until exhaustion becomes serious.",
        "People sometimes struggle to maintain boundaries around work or study. Curiosity can lead them to explore which activities help them recover. Some focus on quiet reading; others take a walk to improve their mood.",
        "There is no single perfect approach. The important thing is finding rest habits that people can maintain for the long term."]},
    {"id": "r_113", "title": "How useful apps become part of life", "topic": "Technology", "cefr_level": "B1", "paragraphs": [
        "A useful app can have a significant influence on daily routines. Designers often take an approach that reduces the number of steps needed to finish a task. Simplicity helps users maintain a habit.",
        "Curiosity drives teams to explore how people use technology. They observe where users lose focus and try to improve those moments. A significant improvement might be one clear button rather than many new features.",
        "The best approach is often one people can maintain without thinking about the tool itself."]},
    {"id": "r_114", "title": "Building tools people can trust", "topic": "Technology", "cefr_level": "B1", "paragraphs": [
        "Trust has a significant influence on whether people return to an online service. One approach to building trust is to explain clearly what information is collected and how it is used.",
        "Teams must maintain reliable systems while continuing to improve them. Curiosity about user needs encourages engineers to explore better solutions. They focus on problems that affect people most.",
        "A significant improvement may be invisible, such as a safer process. But a careful approach helps maintain confidence over time."]},
]
for _r in READINGS:
    _r.update(source="demo", source_url=None, attribution=DEMO_ATTRIBUTION)


# ---------------------------------------------------------------- helpers

def word_regex(lemma: str) -> re.Pattern:
    """Mock-only form matching (maintain, maintains, maintained, maintaining).
    The real backend uses spaCy lemmas from Stage 2 instead."""
    stem = lemma[:-1] if lemma.endswith("e") else lemma
    return re.compile(rf"\b({re.escape(lemma)}|{re.escape(stem)}(?:s|es|ed|d|ing))\b", re.IGNORECASE)


def normalize_answer(s: str) -> str:
    """Lowercase, unify every Uzbek apostrophe form, collapse spaces."""
    s = unicodedata.normalize("NFC", s or "").lower().strip()
    s = re.sub(r"[‘’ʻʼ`´']", "'", s)
    return re.sub(r"\s+", " ", s)


def answers_match(answer: str, correct: str) -> bool:
    a, c = normalize_answer(answer), normalize_answer(correct)
    if not a or not c:
        return False            # never accept anything against an empty answer key
    if a == c:
        return True
    return len(a) >= 4 and (a in c.split(" ") or a == c.split(" ")[-1])


def reading_view(r: dict, focus: list[str]) -> dict:
    spans, counts = [], {}
    for lemma in focus:
        pat = word_regex(lemma)
        n = 0
        for p_i, text in enumerate(r["paragraphs"]):
            for m in pat.finditer(text):
                spans.append({"paragraph": p_i, "start": m.start(), "end": m.end(), "lemma": lemma, "is_focus": True})
                n += 1
        counts[lemma] = n
    spans.sort(key=lambda s: (s["paragraph"], s["start"]))
    wc = sum(len(p.split()) for p in r["paragraphs"])
    reason = " · ".join(f"{w} ×{c}" for w, c in sorted(counts.items(), key=lambda x: -x[1]) if c) + f" · {r['cefr_level']}"
    return {"id": r["id"], "title": r["title"], "topic": r["topic"], "cefr_level": r["cefr_level"],
            "word_count": wc, "minutes": max(1, round(wc / 120)), "source": r["source"],
            "source_url": r["source_url"], "attribution": r["attribution"],
            "paragraphs": r["paragraphs"], "spans": spans, "focus_counts": counts, "reason": reason}


def count_in(r: dict, lemma: str) -> int:
    pat = word_regex(lemma)
    return sum(len(pat.findall(p)) for p in r["paragraphs"])


# ---------------------------------------------------------------- the store

class MockStore:
    def __init__(self):
        self.reset()

    def reset(self):
        self.ids = itertools.count(1)
        self.teacher_words = list(TEACHER_WORDS)
        start = {"significant": "recognized", "maintain": "learning", "influence": "recalled", "establish": "learning",
                 "approach": "recalled", "consequence": "learning", "contribute": "recognized", "adapt": "learning",
                 "recognize": "learning", "achieve": "mastered", "allocate": "learning", "essential": "learning",
                 "curiosity": "recognized", "resilient": "learning", "explore": "recalled", "negotiate": "learning",
                 "focus": "mastered", "improve": "recognized", "deliberate": "learning", "transform": "learning",
                 "reliable": "learning"}
        javohir = dict(start, significant="mastered", maintain="recalled", establish="recalled",
                       allocate="learning", consequence="learning", approach="learning")
        self.words = {
            "u_aziza": self._make_words(start),
            "u_javohir": self._make_words(javohir),
        }
        # one word due for a delayed check so it shows up without time travel
        self.words["u_aziza"]["influence"]["next_check_at"] = now() - timedelta(hours=1)
        self.plans: dict[str, dict | None] = {"u_aziza": None, "u_javohir": None}
        self.reads: dict[str, list[dict]] = {"u_aziza": [], "u_javohir": []}
        self.quizzes: dict[str, dict] = {}
        self.items: dict[str, dict] = {}
        self.points = {"u_aziza": {"weekly": 765, "all": 4720}, "u_javohir": {"weekly": 875, "all": 4810}}
        self.check_log: dict[str, list[dict]] = {"u_aziza": [], "u_javohir": []}

    def _make_words(self, statuses: dict) -> dict:
        out = {}
        for lemma, st in statuses.items():
            out[lemma] = {"lemma": lemma, "source": "teacher" if lemma in self.teacher_words else "personal",
                          "status": st, "exposures": 3, "uzbek": TRANSLATIONS.get(lemma), "next_check_at": None}
        return out

    def _id(self, prefix: str) -> str:
        return f"{prefix}_{next(self.ids)}"

    # ---- users
    def user(self, uid: str | None) -> dict:
        for u in USERS:
            if u["id"] == uid:
                return u
        raise ApiError(401, "Unknown or missing X-User-Id header")

    def student(self, uid: str | None) -> dict:
        u = self.user(uid)
        if u["role"] != "student":
            raise ApiError(403, "Students only")
        return u

    def teacher(self, uid: str | None) -> dict:
        u = self.user(uid)
        if u["role"] != "teacher":
            raise ApiError(403, "Teachers only")
        return u

    # ---- vocabulary
    def _word_out(self, w: dict) -> dict:
        return {**w, "next_check_at": iso(w["next_check_at"])}

    def my_words(self, uid: str, flt: str = "all") -> dict:
        self.student(uid)
        ws = list(self.words[uid].values())
        counts = {"total": len(ws)}
        for st in ("learning", "recognized", "recalled", "mastered"):
            counts[st] = sum(w["status"] == st for w in ws)
        if flt in ("teacher", "personal"):
            ws = [w for w in ws if w["source"] == flt]
        elif flt != "all":
            ws = [w for w in ws if w["status"] == flt]
        return {"words": [self._word_out(w) for w in ws], "counts": counts}

    def add_word(self, uid: str, lemma: str) -> dict:
        self.student(uid)
        lemma = re.sub(r"[^a-z\- ]", "", (lemma or "").strip().lower())
        if not lemma:
            raise ApiError(400, "Type a word first")
        if lemma in self.words[uid]:
            raise ApiError(409, "That word is already in your collection")
        w = {"lemma": lemma, "source": "personal", "status": "learning", "exposures": 0,
             "uzbek": TRANSLATIONS.get(lemma), "next_check_at": None}
        self.words[uid][lemma] = w
        return self._word_out(w)

    # ---- focus + topics
    def _focus(self, uid: str, mode: str) -> list[str]:
        ws = self.words[uid]
        return [w for w in PRIORITY[mode] if w in ws and ws[w]["status"] != "mastered"][:3]

    def _unread(self, uid: str, topic: str | None = None) -> list[dict]:
        done = {r["reading_id"] for r in self.reads[uid]}
        return [r for r in READINGS if r["id"] not in done and (topic is None or r["topic"] == topic)]

    def topics(self, uid: str, mode: str) -> dict:
        self.student(uid)
        if mode not in PRIORITY:
            raise ApiError(400, "mode must be homework or personal")
        focus = self._focus(uid, mode)
        out = []
        for t, icon in TOPIC_ICONS.items():
            n = sum(1 for r in self._unread(uid, t) if sum(count_in(r, w) > 0 for w in focus) >= 2)
            if n >= 2:          # real backend: >= 3 (see plan 4.2); mock library is small
                out.append({"topic": t, "icon": icon, "available_readings": n})
        return {"focus_words": focus, "topics": out}

    # ---- plans
    def _plan_out(self, p: dict) -> dict:
        return {k: p[k] for k in ("id", "mode", "topic", "focus_words", "cycle", "article_number", "status")}

    def _pick(self, uid: str, plan: dict) -> dict:
        weight = {"learning": 2.0, "recognized": 1.6, "recalled": 1.15, "mastered": 0}
        pool = self._unread(uid, plan["topic"]) or self._unread(uid) or READINGS

        def score(r):
            present = sum(count_in(r, w) > 0 for w in plan["focus_words"])
            return 10 * present + sum(min(count_in(r, w), 3) * weight[self.words[uid][w]["status"]]
                                      for w in plan["focus_words"])
        best = max(pool, key=score)
        plan["current_reading"] = best["id"]
        return reading_view(best, plan["focus_words"])

    def start_plan(self, uid: str, mode: str, topic: str) -> dict:
        self.student(uid)
        if mode not in PRIORITY or topic not in TOPIC_ICONS:
            raise ApiError(400, "Unknown mode or topic")
        focus = self._focus(uid, mode)
        if not focus:
            raise ApiError(409, "Add some vocabulary before reading")
        plan = {"id": self._id("p"), "mode": mode, "topic": topic, "focus_words": focus,
                "cycle": 0, "article_number": 1, "status": "reading", "current_reading": None}
        self.plans[uid] = plan
        reading = self._pick(uid, plan)
        return {"plan": self._plan_out(plan), "reading": reading}

    def current_plan(self, uid: str) -> dict:
        self.student(uid)
        p = self.plans[uid]
        if not p:
            return {"plan": None, "reading": None}
        reading = None
        if p["status"] == "reading":
            r = next(x for x in READINGS if x["id"] == p["current_reading"])
            reading = reading_view(r, p["focus_words"])
        return {"plan": self._plan_out(p), "reading": reading}

    def end_plan(self, uid: str) -> dict:
        self.student(uid)
        self.plans[uid] = None
        return {"ok": True}

    def get_reading(self, uid: str, rid: str, plan_id: str | None) -> dict:
        self.student(uid)
        r = next((x for x in READINGS if x["id"] == rid), None)
        if not r:
            raise ApiError(404, "Reading not found")
        p = self.plans[uid]
        focus = p["focus_words"] if p and (plan_id is None or p["id"] == plan_id) else self._focus(uid, "homework")
        return reading_view(r, focus)

    def finish(self, uid: str, rid: str, plan_id: str, rating: str | None) -> dict:
        self.student(uid)
        p = self.plans[uid]
        if not p or p["id"] != plan_id:
            raise ApiError(404, "No active plan with that id")
        if p["status"] != "reading" or p["current_reading"] != rid:
            raise ApiError(409, "This is not the current reading of the plan")
        if rating not in (None, "easy", "good", "hard"):
            raise ApiError(400, "rating must be easy, good, hard or null")
        r = next(x for x in READINGS if x["id"] == rid)
        for w in p["focus_words"]:
            self.words[uid][w]["exposures"] += count_in(r, w)
        self.reads[uid].append({"reading_id": rid, "plan_id": plan_id, "mode": p["mode"], "rating": rating,
                                "finished_at": now()})
        self._points(uid, 1)
        if p["article_number"] >= 3:
            p["status"] = "quiz_ready"
            return {"plan": self._plan_out(p), "next_reading": None, "quiz_ready": True}
        p["article_number"] += 1
        return {"plan": self._plan_out(p), "next_reading": self._pick(uid, p), "quiz_ready": False}

    # ---- glosses
    def gloss(self, uid: str, rid: str, paragraph: int, start: int) -> dict:
        self.student(uid)
        r = next((x for x in READINGS if x["id"] == rid), None)
        if not r or not (0 <= paragraph < len(r["paragraphs"])):
            raise ApiError(404, "Reading or paragraph not found")
        m = re.match(r"[A-Za-z'-]+", r["paragraphs"][paragraph][start:])
        if not m:
            raise ApiError(400, "No word at that position")
        word = m.group(0).lower()
        lemma = next((l for l in TRANSLATIONS if word_regex(l).fullmatch(word)), word)
        return {"lemma": lemma, "uzbek": TRANSLATIONS.get(lemma, f"[AI tarjima: {lemma}]"),
                "note": "Mock gloss. The real one is generated by AI for this sentence.",
                "part_of_speech": None}

    def lookup(self, uid: str, rid: str, paragraph: int, word: str) -> dict:
        self.student(uid)
        lemma = re.sub(r"[^a-z\-]", "", (word or "").lower())
        if not lemma:
            raise ApiError(400, "No word given")
        return {"lemma": lemma, "uzbek": TRANSLATIONS.get(lemma, f"[AI tarjima: {lemma}]"),
                "in_my_words": lemma in self.words[uid]}

    # ---- quiz
    def build_quiz(self, uid: str, plan_id: str) -> dict:
        self.student(uid)
        p = self.plans[uid]
        if not p or p["id"] != plan_id:
            raise ApiError(404, "No active plan with that id")
        if p["status"] != "quiz_ready":
            raise ApiError(409, "Finish 3 readings first")
        ws = self.words[uid]
        due = [w for w, v in ws.items() if v["next_check_at"] and v["next_check_at"] <= now()
               and w not in p["focus_words"]][:2]
        qid = self._id("q")
        items = []
        for i, lemma in enumerate(p["focus_words"] + due):
            kind = "delayed" if lemma in due else ("recognition" if ws[lemma]["status"] == "learning" else "recall")
            options = None
            if kind == "recognition":
                correct = TRANSLATIONS.get(lemma, lemma)
                wrong = [d for d in DISTRACTORS if d != correct]
                wrong = wrong[i % len(wrong):] + wrong[:i % len(wrong)]
                options = [correct] + wrong[:3]
                k = (i + len(lemma)) % 4
                options = options[k:] + options[:k]
            iid = self._id("qi")
            self.items[iid] = {"id": iid, "quiz_id": qid, "lemma": lemma, "kind": kind, "options": options,
                               "answered": False, "correct": None}
            items.append({"id": iid, "lemma": lemma, "kind": kind, "options": options})
        self.quizzes[qid] = {"id": qid, "uid": uid, "plan_id": plan_id, "item_ids": [x["id"] for x in items],
                             "completed": False}
        return {"quiz_id": qid, "items": items}

    def answer(self, uid: str, iid: str, answer: str) -> dict:
        self.student(uid)
        it = self.items.get(iid)
        if not it or self.quizzes[it["quiz_id"]]["uid"] != uid:
            raise ApiError(404, "Quiz item not found")
        if it["answered"]:
            raise ApiError(409, "Already answered")
        w = self.words[uid][it["lemma"]]
        correct_answer = TRANSLATIONS.get(it["lemma"]) or ""
        ok = answers_match(answer, correct_answer)
        it.update(answered=True, correct=ok)
        st = w["status"]
        if ok:
            self._points(uid, {"recognition": 2, "recall": 5, "delayed": 10}[it["kind"]])
            if it["kind"] == "recognition" and st == "learning":
                w["status"] = "recognized"
            elif it["kind"] == "recall" and st == "recognized":
                w["status"] = "recalled"
                w["next_check_at"] = now() + timedelta(days=7)
            elif it["kind"] == "delayed":
                n = sum(1 for c in self.check_log[uid] if c["lemma"] == it["lemma"] and c["kind"] == "delayed" and c["correct"])
                if n >= 2:
                    w["status"], w["next_check_at"] = "mastered", None
                else:
                    w["next_check_at"] = now() + timedelta(days=(14, 30)[n])
        else:
            back = {"recognized": "learning", "recalled": "recognized", "mastered": "recalled"}
            w["status"] = back.get(st, st)
            w["next_check_at"] = now() + timedelta(days=7) if w["status"] == "recalled" else None
        self.check_log[uid].append({"lemma": it["lemma"], "kind": it["kind"], "correct": ok, "at": now()})
        return {"correct": ok, "correct_answer": correct_answer,
                "feedback": "✓ Correct!" if ok else "↻ Not quite.", "new_status": w["status"]}

    def complete(self, uid: str, qid: str) -> dict:
        self.student(uid)
        q = self.quizzes.get(qid)
        if not q or q["uid"] != uid:
            raise ApiError(404, "Quiz not found")
        if q["completed"]:
            raise ApiError(409, "Quiz already completed")
        its = [self.items[i] for i in q["item_ids"]]
        if any(not i["answered"] for i in its):
            raise ApiError(409, "Answer every item first")
        p = self.plans[uid]
        if not p or p["id"] != q["plan_id"]:
            raise ApiError(409, "The plan for this quiz is no longer active")
        q["completed"] = True
        replaced = None
        ready = next((i["lemma"] for i in its if i["kind"] == "recall" and i["correct"]
                      and i["lemma"] in p["focus_words"]), None)
        ws = self.words[uid]
        candidate = next((w for w in PRIORITY[p["mode"]] if w in ws and w not in p["focus_words"]
                          and ws[w]["status"] != "mastered"
                          and any(count_in(r, w) for r in READINGS if r["topic"] == p["topic"])), None)
        if ready and candidate:
            p["focus_words"] = [candidate if w == ready else w for w in p["focus_words"]]
            replaced = {"from": ready, "to": candidate}
        p.update(cycle=p["cycle"] + 1, article_number=1, status="reading")
        nxt = self._pick(uid, p)
        return {"right": sum(1 for i in its if i["correct"]), "total": len(its), "replaced": replaced,
                "plan": self._plan_out(p), "next_reading": nxt}

    # ---- points
    def _points(self, uid: str, n: int):
        self.points[uid]["weekly"] += n
        self.points[uid]["all"] += n

    # ---- teacher
    def assign_words(self, uid: str, class_id: str, words: str) -> dict:
        self.teacher(uid)
        if class_id != CLASS["id"]:
            raise ApiError(404, "Class not found")
        lemmas = [re.sub(r"[^a-z\- ]", "", w.strip().lower()) for w in (words or "").split(",")]
        lemmas = [w for w in lemmas if w]
        if not lemmas:
            raise ApiError(400, "Enter at least one word")
        added, already = [], []
        for w in lemmas:
            if w in self.teacher_words:
                already.append(w)
                continue
            self.teacher_words.append(w)
            added.append(w)
            for sid in self.words:
                if w in self.words[sid]:
                    self.words[sid][w]["source"] = "teacher"
                else:
                    self.words[sid][w] = {"lemma": w, "source": "teacher", "status": "learning", "exposures": 0,
                                          "uzbek": TRANSLATIONS.get(w), "next_check_at": None}
        return {"added": added, "already": already}

    def _teacher_counts(self, sid: str) -> dict:
        ws = [w for w in self.words[sid].values() if w["source"] == "teacher"]
        return {st: sum(w["status"] == st for w in ws) for st in ("learning", "recognized", "recalled", "mastered")}

    def class_students(self, uid: str, class_id: str) -> dict:
        self.teacher(uid)
        if class_id != CLASS["id"]:
            raise ApiError(404, "Class not found")
        studs = [u for u in USERS if u["role"] == "student"]
        return {"class": CLASS, "students": [{"id": s["id"], "name": s["name"], "counts": self._teacher_counts(s["id"])}
                                             for s in studs]}

    def student_detail(self, uid: str, class_id: str, sid: str) -> dict:
        self.teacher(uid)
        s = next((u for u in USERS if u["id"] == sid and u["role"] == "student"), None)
        if class_id != CLASS["id"] or not s:
            raise ApiError(404, "Student not found")
        words = []
        for w in self.words[sid].values():
            if w["source"] != "teacher":
                continue            # privacy: personal words never leave the server
            checks = [c for c in self.check_log[sid] if c["lemma"] == w["lemma"]]
            last = checks[-1] if checks else None
            words.append({"lemma": w["lemma"], "status": w["status"], "exposures": w["exposures"],
                          "last_check": {"at": iso(last["at"]), "correct": last["correct"]} if last else None,
                          "failed_checks": sum(1 for c in checks if not c["correct"])})
        recent = []
        for rd in reversed(self.reads[sid][-10:]):
            if rd["mode"] != "homework":
                continue            # privacy: personal-mode reading stays private
            r = next(x for x in READINGS if x["id"] == rd["reading_id"])
            recent.append({"title": r["title"], "topic": r["topic"], "finished_at": iso(rd["finished_at"])})
        return {"student": s, "words": words, "recent_reads": recent}

    def leaderboard(self, uid: str, class_id: str, period: str) -> dict:
        self.user(uid)
        if period not in ("weekly", "all"):
            raise ApiError(400, "period must be weekly or all")
        rows = [dict(o, points=o[period]) for o in OTHER_STUDENTS]
        for s in (u for u in USERS if u["role"] == "student"):
            rows.append({"student_id": s["id"], "name": s["name"], "points": self.points[s["id"]][period],
                         "mastered": sum(w["status"] == "mastered" for w in self.words[s["id"]].values())})
        rows.sort(key=lambda r: -r["points"])
        return {"rows": [{"rank": i + 1, "student_id": r["student_id"], "name": r["name"], "points": r["points"],
                          "mastered": r["mastered"]} for i, r in enumerate(rows)]}

    # ---- demo
    def time_travel(self, days: int) -> dict:
        if not isinstance(days, int) or not 1 <= days <= 60:
            raise ApiError(400, "days must be between 1 and 60")
        for ws in self.words.values():
            for w in ws.values():
                if w["next_check_at"]:
                    w["next_check_at"] -= timedelta(days=days)
        return {"shifted_days": days}


store = MockStore()
