# F1 Stat Board

**GitHub repository:** <https://github.com/MakaiDB/F1_seasonal_drivers_stats.git>

**Demo video (canvas):** https://canvas.uoregon.edu/courses/291089/assignments/2121608?confetti=true
<video controls src="Screen Recording 2026-11-29 at 7.13.26 AM.mp4" title="Title"></video>

A web app that shows the current Formula 1 season's driver standings, lets you click a driver to see their race-by-race results, and lets you save favorite drivers with personal notes.

*Author: <Makai DeBerry>
*Email: <makai.deberry@gmail.com>

---

## Tech stack

| Layer | Technology |
|---|---|
| Containers | Docker + Docker Compose (two services: `web`, `mongo`) |
| Backend | Python 3.12, Flask 3.1.0 (REST API) |
| Database | MongoDB 7 (`mongo:7` image), accessed with PyMongo 4.10.1 |
| HTTP client | requests 2.32.3 (calls the Jolpica F1 API) |
| Frontend | Vanilla JavaScript (`fetch` / AJAX), HTML, CSS. No JS libraries or frameworks |
| Testing | pytest 8.3.4, mongomock 4.3.0 |
| Data source | [Jolpica F1 API](https://api.jolpi.ca/ergast/f1/) (free, no API key) |

There is **no AI feature inside the app**. AI tools were used only to help write the code (see the AI section below).

## How to run locally

**Requirements:** Docker Desktop (or Docker Engine + Compose). An internet connection is needed on first load to fetch standings from Jolpica.

```bash
git clone <https://github.com/MakaiDB/F1_seasonal_drivers_stats.git>
cd <F1_seasonal_drivers_stats>
docker compose up --build
```

Then open **http://localhost:5000** in a browser.

- Web app (Flask): port **5000** by default (set with the `WEB_PORT` environment variable)
- MongoDB: runs inside the Compose network only (not published to the host)

**macOS note:** on recent versions of macOS, port 5000 is used by the AirPlay Receiver, so the app may fail to start or you may see a different page. Run it on port 5001 instead and open **http://localhost:5001**:

```bash
WEB_PORT=5001 docker compose up --build
```

(Alternatively, turn off "AirPlay Receiver" in System Settings, then use port 5000.)
- No credentials or API keys are required. `.env.example` lists the optional environment variables (`MONGO_URL`, `MONGO_DB`); defaults are set in `docker-compose.yml`.

To stop: `Ctrl+C`, then `docker compose down`. To also wipe the saved database data: `docker compose down -v`.

## How to run tests

```bash
docker compose build web
docker compose run --rm --no-deps web python -m pytest -v
```

The tests use an in-memory mock of MongoDB (`mongomock`) and mocked Jolpica responses, so they run fast and do not need MongoDB, Jolpica, or an internet connection. They cover the standings cache (fetch, cache hit, stale-cache fallback, API failure), the driver results route, and the full favorites CRUD including validation errors.

## Features

- Current-season driver standings (position, team, points, wins)
- Click a driver's name to load their race-by-race results (grid, finish, points, status)
- Favorite drivers with a star button and save personal notes (create, read, update, delete)
- Loading messages, error messages, and server-side input validation
- Standings are cached in MongoDB for 6 hours; if Jolpica is unavailable, cached data is shown with a warning

## REST API

| Method | Route | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/drivers` | Current standings (cached in Mongo, refreshed every 6 hours) |
| GET | `/api/drivers/<driver_id>/results` | A driver's current-season race results (404 unknown driver, 503 if Jolpica fails) |
| GET | `/api/favorites` | List favorites |
| POST | `/api/favorites` | Add a favorite: `{"driver_id": "...", "note": "..."}` (201; 400 invalid; 404 unknown driver; 409 duplicate) |
| PUT | `/api/favorites/<driver_id>` | Update the note (max 500 characters) |
| DELETE | `/api/favorites/<driver_id>` | Remove a favorite (204) |

Errors are returned as JSON: `{"error": "message"}`.

## Project structure

```
docker-compose.yml     web (Flask) + mongo services
Dockerfile             Python 3.12 image for the Flask app
requirements.txt       Python dependencies
.env.example           Placeholder environment variables (no secrets)
app/
  app.py               Flask app and all REST routes
  conftest.py          pytest fixtures (mock database, test client)
  tests/test_api.py    API tests
  templates/index.html Page markup
  static/app.js        Frontend logic (fetch/AJAX)
  static/style.css     Styling
```

MongoDB collections: `drivers` (cached standings), `meta` (cache timestamp and season), `favorites` (user favorites and notes).

---

## Questions

### What is cool about your project?
> - Being able to put down my own notes and thoughts about my favorite drivers I frequently can't remember specific race info and a lot of the places that show me the info on race results don't allow me to interact with the information in any meaningful way. I often found myself wanting to add my own thoughts or pieces on drivers and midseason results or races
> - It shows real, current-season F1 data rather than a made-up dataset.
> - It caches data in MongoDB and keeps working with a warning if the live API is down.
> - You can click into a driver's race-by-race season and keep personal notes on favorites.
> - The API has a test suite that runs without Mongo or internet access.

### What AI tool(s) did you use, and for what specific tasks?

AI was used **only as a development aid**, not as a feature of the app.

**1. Local model: Ollama + Qwen2.5-Coder 14B, used through the Continue VS Code extension**
- Runs locally through Ollama.
- Model: `qwen2.5-coder:14b` (chat / edit / apply roles in Continue's `config.yaml`, provider `ollama`, endpoint `http://localhost:11434`). Used `qwen2.5-coder:1.5b` for tab autocomplete [CONFIRM or delete].
- Used for: generating the first version of the driver results endpoint, small code edits, and boilerplate.
- Example prompt (backend):
  > Add one route to app/app.py: GET /api/drivers/<driver_id>/results. If driver_id is not in the db.drivers collection, return {"error": "Unknown driver"} with 404. Otherwise fetch https://api.jolpi.ca/ergast/f1/current/drivers/<driver_id>/results.json with requests (timeout=15). On any request failure return {"error": "Could not load race results"} with 503. [...] Follow PROJECT.md conventions. Show only the new function and any import it needs.
- I also wrote a short project brief (`PROJECT.md`) describing the stack, file layout, conventions and current state, and attached it to chats so the model had context.

**2. Claude (Anthropic) in a chat interface**
- Used for: choosing the stack and data source (Jolpica), planning the architecture and REST API, generating the Docker Compose / Dockerfile / Flask skeleton, 
- helped redesign and edit the favorites CRUD routes, the driver detail frontend code, the pytest test suite after parts of the routes started getting overwritten by Qwen2.5
-debugging (static folder location, overwritten files, Docker build errors), and drafting this README.
- I ran, tested and reviewed this code myself and fixed problems that came up.

**3. Tried but not used in the final workflow**
- MiMo-V2.6 (9B) through Ollama in Continue's agent mode. It repeatedly called tools that Continue does not provide, so I switched to Continue's Chat + Apply workflow with Qwen2.5-Coder.

### What did you learn by applying the code / building the project?

> - Caching an external API in a database, and degrading gracefully when it fails.
> - picking and implementing specific apis and experiencing how it adjust functionality and project scope. I found that it became much easier to determine what is a singular feature, once I looked at the jolpica api docs and saw how my database would be structured around it.
> - How to test an app without external services (mocking Mongo and HTTP calls).
> - How local AI coding tools behave: what a model can generate well, and where it needs supervision. Tool-calling agents are less reliable than chat on a small local models.

### What were the main technical challenges? How did you solve them?

> DRAFT NOTES. These actually happened. Rewrite them as short problem/solution stories in your own words:
> - **Page stuck on "Loading standings…":** the logs showed 404s for `app.js` and `style.css`. The `static` folder was inside `templates/` instead of next to `app.py`. Fixed by moving it, and got reminded to always watch server logs.
> - **Local AI agent kept failing:** the agent looped and called tools that did not exist. I raised Ollama's context length, narrowed the files it read, and ultimately switched to chat mode with manual review.
> - **AI "Apply" overwrote whole files:** a model-generated rewrite removed working code (favorites, routes). I then had to go back with git and rewrite multiple files. I learned to commit before I try and work with ai implementation even if I am checking it for errors
> - **Testing without real services:** replaced MongoDB with `mongomock` and mocked the Jolpica HTTP calls.
> - **Cross-machine setup:** used the same repo on a Windows PC and a MacBook, with `.gitattributes` for line endings and `.env.example` for configuration.

---

## Notes and limitations

- Data comes from the community-run Jolpica API; availability and update timing are outside this project's control.
- Standings refresh at most every 6 hours; the first request after the cache expires may take a few seconds.
