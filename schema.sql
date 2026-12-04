-- Wordwell database schema (PostgreSQL). Stage 3 of the build plan.
-- Load with:  psql "$DATABASE_URL" -f backend/schema.sql

-- ---------------------------------------------------------------- content (filled by ingest/)
CREATE TABLE IF NOT EXISTS readings (
    id              TEXT PRIMARY KEY,                 -- e.g. "simplewiki:Habit:1"
    source          TEXT NOT NULL CHECK (source IN ('simplewiki','frym','globalvoices','demo')),
    source_url      TEXT,
    title           TEXT NOT NULL,
    part            INT  NOT NULL DEFAULT 1,
    parts           INT  NOT NULL DEFAULT 1,
    author          TEXT,
    published       DATE,
    license         TEXT NOT NULL,
    attribution     TEXT NOT NULL,
    source_category TEXT,
    topic           TEXT CHECK (topic IN ('Psychology','Health','Technology','Business','Science','Sports')),
    cefr_level      TEXT CHECK (cefr_level IN ('A2','B1','B2','C1')),
    word_count      INT  NOT NULL,
    paragraphs      JSONB NOT NULL                     -- ["paragraph 1", "paragraph 2", ...]
);
CREATE INDEX IF NOT EXISTS readings_topic_level ON readings (topic, cefr_level);

CREATE TABLE IF NOT EXISTS reading_lemmas (
    reading_id TEXT NOT NULL REFERENCES readings(id) ON DELETE CASCADE,
    lemma      TEXT NOT NULL,
    count      INT  NOT NULL,
    PRIMARY KEY (reading_id, lemma)
);
CREATE INDEX IF NOT EXISTS reading_lemmas_lemma ON reading_lemmas (lemma);

CREATE TABLE IF NOT EXISTS reading_spans (
    reading_id TEXT NOT NULL REFERENCES readings(id) ON DELETE CASCADE,
    lemma      TEXT NOT NULL,
    paragraph  INT  NOT NULL,
    start_pos  INT  NOT NULL,
    end_pos    INT  NOT NULL,
    sentence   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS reading_spans_lookup ON reading_spans (reading_id, lemma);

-- ---------------------------------------------------------------- people
CREATE TABLE IF NOT EXISTS users (
    id    TEXT PRIMARY KEY,
    name  TEXT NOT NULL,
    role  TEXT NOT NULL CHECK (role IN ('student','teacher')),
    level TEXT CHECK (level IN ('A2','B1','B2','C1'))
);

CREATE TABLE IF NOT EXISTS classes (
    id         TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    teacher_id TEXT NOT NULL REFERENCES users(id),
    leaderboard_public BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS class_members (
    class_id   TEXT NOT NULL REFERENCES classes(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES users(id)   ON DELETE CASCADE,
    PRIMARY KEY (class_id, student_id)
);

-- ---------------------------------------------------------------- learning state
CREATE TABLE IF NOT EXISTS student_words (
    student_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lemma          TEXT NOT NULL,
    source         TEXT NOT NULL CHECK (source IN ('teacher','personal')),
    status         TEXT NOT NULL DEFAULT 'learning'
                   CHECK (status IN ('learning','recognized','recalled','mastered')),
    exposures      INT  NOT NULL DEFAULT 0,
    correct_streak INT  NOT NULL DEFAULT 0,     -- delayed checks passed in a row (7 → 14 → 30 days)
    next_check_at  TIMESTAMPTZ,
    last_failed_at TIMESTAMPTZ,
    added_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (student_id, lemma)
);

CREATE TABLE IF NOT EXISTS reading_plans (
    id              TEXT PRIMARY KEY,
    student_id      TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mode            TEXT NOT NULL CHECK (mode IN ('homework','personal')),
    topic           TEXT NOT NULL,
    focus_words     TEXT[] NOT NULL,
    cycle           INT  NOT NULL DEFAULT 0,
    article_number  INT  NOT NULL DEFAULT 1,
    status          TEXT NOT NULL DEFAULT 'reading' CHECK (status IN ('reading','quiz_ready','ended')),
    current_reading TEXT REFERENCES readings(id),
    allowed_levels  TEXT[] NOT NULL DEFAULT ARRAY['B1'],
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- at most one active plan per student
CREATE UNIQUE INDEX IF NOT EXISTS one_active_plan ON reading_plans (student_id) WHERE status <> 'ended';

CREATE TABLE IF NOT EXISTS reads (
    student_id  TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reading_id  TEXT NOT NULL REFERENCES readings(id),
    plan_id     TEXT REFERENCES reading_plans(id),
    mode        TEXT NOT NULL,
    rating      TEXT CHECK (rating IN ('easy','good','hard')),
    finished_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (student_id, reading_id)
);

CREATE TABLE IF NOT EXISTS lookups (
    student_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lemma      TEXT NOT NULL,
    reading_id TEXT REFERENCES readings(id),
    at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS quizzes (
    id           TEXT PRIMARY KEY,
    plan_id      TEXT NOT NULL REFERENCES reading_plans(id) ON DELETE CASCADE,
    student_id   TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS quiz_items (
    id          TEXT PRIMARY KEY,
    quiz_id     TEXT NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    lemma       TEXT NOT NULL,
    kind        TEXT NOT NULL CHECK (kind IN ('recognition','recall','delayed')),
    options     JSONB,
    answer      TEXT,
    correct     BOOLEAN,
    answered_at TIMESTAMPTZ
);

-- ---------------------------------------------------------------- AI cache + points
CREATE TABLE IF NOT EXISTS gloss_cache (
    reading_id     TEXT NOT NULL,
    sentence_hash  TEXT NOT NULL,
    lemma          TEXT NOT NULL,
    uzbek          TEXT NOT NULL,
    note           TEXT,
    part_of_speech TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (reading_id, sentence_hash, lemma)
);

CREATE TABLE IF NOT EXISTS quiz_option_cache (
    lemma   TEXT NOT NULL,
    meaning TEXT NOT NULL,
    options JSONB NOT NULL,             -- 3 wrong options
    PRIMARY KEY (lemma, meaning)
);

CREATE TABLE IF NOT EXISTS point_events (
    student_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL CHECK (kind IN ('reading','recognition','recall','delayed')),
    points     INT  NOT NULL,
    at         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS point_events_student_at ON point_events (student_id, at);
