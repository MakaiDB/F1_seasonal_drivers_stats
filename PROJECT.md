You are helping me build a class project. Follow the constraints below and keep answers focused.

PROJECT
F1 Stat Board: a web app showing current-season Formula 1 driver standings and stats, with user-created favorites and notes.

STACK (do not add other frameworks or libraries without asking)
- Python 3.12, Flask 3.1 backend (REST API, JSON responses)
- MongoDB 7 via PyMongo 4.10 (tz-aware datetimes)
- Vanilla JavaScript (fetch/AJAX), no frontend framework
- Docker Compose with two services: web (Flask) and mongo
- Data source: Jolpica F1 API (https://api.jolpi.ca/ergast/f1/...), Ergast-compatible, no key needed
- No AI features inside the app. AI is only used by me to help write the code.

FILE LAYOUT
docker-compose.yml, Dockerfile, requirements.txt, .env.example
app/app.py (all Flask routes), app/templates/index.html,
app/static/app.js, app/static/style.css

CURRENT STATE
- GET /api/health and GET /api/drivers exist.
- /api/drivers fetches standings from Jolpica, caches them in Mongo
  (collections: drivers, meta) for 6 hours, and falls back to cached data if the API fails.
- Frontend renders a standings table with a loading message and error handling.
- Favorites and notes: full CRUD REST endpoints (POST/GET/PUT/DELETE /api/favorites),
   stored in Mongo, with UI buttons. DONE
- Driver detail view with race results. DONE

NEXT FEATURES
3. Input validation, loading/error states, tests, README.

CONVENTIONS
- RESTful routes under /api, JSON in and out, correct HTTP status codes
  (201 create, 400 bad input, 404 not found, 503 upstream failure).
- Error responses look like {"error": "message"}.
- Validate all input on the server. Never trust the client.
- In JS, build DOM with createElement/textContent, not innerHTML with user data.
- No secrets in code. Config comes from environment variables.
- Keep code simple and commented; this is a student project I must explain.

HOW TO RESPOND
- Work in small steps: one file or one feature per answer.
- Show only the changed function or file, not a full rewrite unless I ask.
- If you need a file I haven't shared, ask me to attach it.
- Briefly say what the change does and how I can test it.