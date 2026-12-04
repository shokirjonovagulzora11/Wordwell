"""Wordwell API.

Run from the repo root:
    uvicorn backend.main:app --reload
Then open http://localhost:8000 (the app) or http://localhost:8000/docs (API docs).

Every route follows docs/api.md. While MOCK_MODE=1 (the default), the routes call
the in-memory mock in backend/mock_store.py. Person 2 replaces mock calls with
real database + engine calls route by route; the URLs and JSON stay the same.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Header, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .mock_store import ApiError, USERS, store

load_dotenv()
MOCK_MODE = os.getenv("MOCK_MODE", "1") == "1"
ROOT = Path(__file__).resolve().parent.parent

app = FastAPI(title="Wordwell API", version="0.1",
              description="Contract: docs/api.md. Send X-User-Id on every request except GET /api/users.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(ApiError)
async def api_error_handler(_: Request, exc: ApiError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.detail})


# ------------------------------------------------------------------ bodies

class NewWord(BaseModel):
    lemma: str

class NewPlan(BaseModel):
    mode: str
    topic: str

class FinishBody(BaseModel):
    plan_id: str
    rating: str | None = None

class LookupBody(BaseModel):
    reading_id: str
    paragraph: int
    word: str

class AnswerBody(BaseModel):
    answer: str = ""

class AssignBody(BaseModel):
    words: str

class TimeTravelBody(BaseModel):
    days: int


Uid = Header(default=None, alias="X-User-Id")

# ------------------------------------------------------------------ users

@app.get("/api/users")
def list_users():
    return USERS

@app.get("/api/me")
def me(x_user_id: str | None = Uid):
    return store.user(x_user_id)

# ------------------------------------------------------------------ vocabulary

@app.get("/api/me/words")
def my_words(filter: str = Query("all"), x_user_id: str | None = Uid):
    return store.my_words(x_user_id, filter)

@app.post("/api/me/words", status_code=201)
def add_word(body: NewWord, x_user_id: str | None = Uid):
    return store.add_word(x_user_id, body.lemma)

# ------------------------------------------------------------------ reading

@app.get("/api/topics")
def topics(mode: str = Query("homework"), x_user_id: str | None = Uid):
    return store.topics(x_user_id, mode)

@app.post("/api/plans")
def start_plan(body: NewPlan, x_user_id: str | None = Uid):
    return store.start_plan(x_user_id, body.mode, body.topic)

@app.get("/api/plans/current")
def current_plan(x_user_id: str | None = Uid):
    return store.current_plan(x_user_id)

@app.delete("/api/plans/current")
def end_plan(x_user_id: str | None = Uid):
    return store.end_plan(x_user_id)

@app.get("/api/readings/{reading_id}")
def get_reading(reading_id: str, plan_id: str | None = None, x_user_id: str | None = Uid):
    return store.get_reading(x_user_id, reading_id, plan_id)

@app.post("/api/readings/{reading_id}/finish")
def finish_reading(reading_id: str, body: FinishBody, x_user_id: str | None = Uid):
    return store.finish(x_user_id, reading_id, body.plan_id, body.rating)

# ------------------------------------------------------------------ glosses

@app.get("/api/gloss")
def gloss(reading_id: str, paragraph: int, start: int, x_user_id: str | None = Uid):
    return store.gloss(x_user_id, reading_id, paragraph, start)

@app.post("/api/lookups")
def lookup(body: LookupBody, x_user_id: str | None = Uid):
    return store.lookup(x_user_id, body.reading_id, body.paragraph, body.word)

# ------------------------------------------------------------------ quiz

@app.post("/api/plans/{plan_id}/quiz")
def build_quiz(plan_id: str, x_user_id: str | None = Uid):
    return store.build_quiz(x_user_id, plan_id)

@app.post("/api/quiz-items/{item_id}/answer")
def answer(item_id: str, body: AnswerBody, x_user_id: str | None = Uid):
    return store.answer(x_user_id, item_id, body.answer)

@app.post("/api/quizzes/{quiz_id}/complete")
def complete(quiz_id: str, x_user_id: str | None = Uid):
    return store.complete(x_user_id, quiz_id)

# ------------------------------------------------------------------ teacher

@app.post("/api/classes/{class_id}/words")
def assign_words(class_id: str, body: AssignBody, x_user_id: str | None = Uid):
    return store.assign_words(x_user_id, class_id, body.words)

@app.get("/api/classes/{class_id}/students")
def class_students(class_id: str, x_user_id: str | None = Uid):
    return store.class_students(x_user_id, class_id)

@app.get("/api/classes/{class_id}/students/{student_id}")
def student_detail(class_id: str, student_id: str, x_user_id: str | None = Uid):
    return store.student_detail(x_user_id, class_id, student_id)

@app.get("/api/classes/{class_id}/leaderboard")
def leaderboard(class_id: str, period: str = Query("weekly"), x_user_id: str | None = Uid):
    return store.leaderboard(x_user_id, class_id, period)

# ------------------------------------------------------------------ demo

@app.post("/api/demo/time-travel")
def time_travel(body: TimeTravelBody):
    return store.time_travel(body.days)

@app.post("/api/demo/reset")
def reset():
    store.reset()
    return {"ok": True}

@app.get("/api/health")
def health():
    return {"ok": True, "mock_mode": MOCK_MODE}


# ------------------------------------------------------------------ frontend (mounted last)

FRONTEND = ROOT / "frontend"
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
