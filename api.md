# Wordwell API contract (v0.1)

This file is the agreement between the three of us. The mock backend (`MOCK_MODE=1`)
and the real backend must return **exactly these shapes**. If you need to change a shape,
change this file first and tell the others.

- Base URL: `http://localhost:8000/api`
- Every request (except `GET /users`) sends the header `X-User-Id: <user id>`.
- Errors: HTTP 4xx/5xx with `{"detail": "human-readable message"}`.
- Dates: ISO 8601 strings in UTC, e.g. `"2026-12-04T07:30:00Z"`.
- Word statuses: `"learning" | "recognized" | "recalled" | "mastered"`.
- Modes: `"homework" | "personal"`. Ratings: `"easy" | "good" | "hard"`.
- Topics: `"Psychology" | "Health" | "Technology" | "Business" | "Science" | "Sports"`.
- `// …` in the examples below are explanations only; real responses are plain JSON.

---

## Shared objects

### User
```json
{ "id": "u_aziza", "name": "Aziza Karimova", "role": "student", "level": "B1", "class_id": "c_b1_4" }
```

### Word
```json
{
  "lemma": "maintain",
  "source": "teacher",              // "teacher" | "personal"
  "status": "learning",
  "exposures": 4,
  "uzbek": "saqlamoq",              // null if no translation cached yet
  "next_check_at": null             // date of next delayed check, or null
}
```

### Plan (a reading sequence)
```json
{
  "id": "p_1",
  "mode": "homework",
  "topic": "Psychology",
  "focus_words": ["significant", "maintain", "approach"],
  "cycle": 0,                       // how many checks completed in this plan
  "article_number": 1,              // 1..3 inside the current cycle
  "status": "reading"               // "reading" | "quiz_ready"
}
```

### Reading
```json
{
  "id": "r_101",
  "title": "Why tiny routines last longer",
  "topic": "Psychology",
  "cefr_level": "B1",
  "word_count": 182,
  "minutes": 2,
  "source": "simplewiki",           // "simplewiki" | "frym" | "globalvoices" | "demo"
  "source_url": "https://simple.wikipedia.org/wiki/Habit",
  "attribution": "From the Simple English Wikipedia article 'Habit' (…), CC BY-SA 4.0. Vocabulary highlights added by Wordwell.",
  "paragraphs": ["A significant change …", "…"],
  "spans": [
    { "paragraph": 0, "start": 2, "end": 13, "lemma": "significant", "is_focus": true }
  ],
  "focus_counts": { "significant": 2, "maintain": 3, "approach": 2 },
  "reason": "maintain ×3 · significant ×2 · approach ×2 · B1"
}
```
`start`/`end` are character offsets inside `paragraphs[paragraph]` (end exclusive).
Only focus-word spans are required; the frontend wraps every other word itself for lookups.

### QuizItem
```json
{
  "id": "qi_1",
  "lemma": "maintain",
  "kind": "recognition",            // "recognition" | "recall" | "delayed"
  "options": ["saqlamoq", "qaror", "rivojlanish", "xavf"]   // null for recall / delayed
}
```

---

## Endpoints

### Users
| Method + path | Body / query | Response |
| --- | --- | --- |
| `GET /users` | – | `[User]` (demo user picker) |
| `GET /me` | – | `User` |

### Vocabulary
| Method + path | Body / query | Response |
| --- | --- | --- |
| `GET /me/words` | `?filter=all\|teacher\|personal\|learning\|recognized\|recalled\|mastered` | `{"words": [Word], "counts": {"total": 21, "learning": 9, "recognized": 5, "recalled": 4, "mastered": 3}}` |
| `POST /me/words` | `{"lemma": "resilient"}` | `Word` (201). 409 if already in the collection |

### Reading
| Method + path | Body / query | Response |
| --- | --- | --- |
| `GET /topics` | `?mode=homework` | `{"focus_words": ["significant","maintain","approach"], "topics": [{"topic": "Psychology", "icon": "🧠", "available_readings": 6}]}` |
| `POST /plans` | `{"mode": "homework", "topic": "Psychology"}` | `{"plan": Plan, "reading": Reading}` |
| `GET /plans/current` | – | `{"plan": Plan \| null, "reading": Reading \| null}` (reading is null when `status = quiz_ready`) |
| `DELETE /plans/current` | – | `{"ok": true}` ("Change topic") |
| `GET /readings/{id}` | `?plan_id=p_1` | `Reading` |
| `POST /readings/{id}/finish` | `{"plan_id": "p_1", "rating": "good"}` (rating may be null) | `{"plan": Plan, "next_reading": Reading \| null, "quiz_ready": false}` |

### Glosses and lookups
| Method + path | Body / query | Response |
| --- | --- | --- |
| `GET /gloss` | `?reading_id=r_101&paragraph=0&start=2` | `{"lemma": "significant", "uzbek": "muhim", "note": "katta ahamiyatga ega", "part_of_speech": "adjective"}` |
| `POST /lookups` | `{"reading_id": "r_101", "paragraph": 1, "word": "routine"}` | `{"lemma": "routine", "uzbek": "kundalik tartib", "in_my_words": false}` |

### Vocabulary check
| Method + path | Body / query | Response |
| --- | --- | --- |
| `POST /plans/{id}/quiz` | – | `{"quiz_id": "q_1", "items": [QuizItem]}` (409 if plan is not `quiz_ready`) |
| `POST /quiz-items/{id}/answer` | `{"answer": "saqlamoq"}` | `{"correct": true, "correct_answer": "saqlamoq", "feedback": "✓ Correct!", "new_status": "recognized"}` |
| `POST /quizzes/{id}/complete` | – | `{"right": 3, "total": 4, "replaced": {"from": "significant", "to": "influence"} \| null, "plan": Plan, "next_reading": Reading}` |

### Teacher
| Method + path | Body / query | Response |
| --- | --- | --- |
| `POST /classes/{id}/words` | `{"words": "mitigate, allocate"}` | `{"added": ["mitigate"], "already": ["allocate"]}` |
| `GET /classes/{id}/students` | – | `{"class": {"id": "c_b1_4", "name": "Intermediate B1 · Group 4"}, "students": [{"id": "u_aziza", "name": "Aziza Karimova", "counts": {"learning": 6, "recognized": 3, "recalled": 2, "mastered": 1}}]}` (teacher words only) |
| `GET /classes/{id}/students/{sid}` | – | `{"student": User, "words": [{"lemma": "maintain", "status": "learning", "exposures": 4, "last_check": {"at": "…", "correct": false} \| null, "failed_checks": 1}], "recent_reads": [{"title": "…", "topic": "Psychology", "finished_at": "…"}]}` (never personal words) |
| `GET /classes/{id}/leaderboard` | `?period=weekly\|all` | `{"rows": [{"rank": 1, "student_id": "u_malika", "name": "Malika Rustamova", "points": 940, "mastered": 42}]}` |

### Demo only
| Method + path | Body / query | Response |
| --- | --- | --- |
| `POST /demo/time-travel` | `{"days": 30}` | `{"shifted_days": 30}` (moves every `next_check_at` earlier) |
| `POST /demo/reset` | – | `{"ok": true}` |
