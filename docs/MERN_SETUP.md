# ASL Recogniser: MERN version, setup and changes

The app now runs as **MongoDB + Express + React + Node**, with the existing Python
code kept as a recognition microservice. The desktop app (PyQt6) still works
exactly as before and still uses SQLite.

```
 Browser (React, :5000)
        │  fetch /api/...  and  <img src="/video">
        ▼
 Express + Node (mern/server, :5000) ───────► MongoDB (sentences, recognitions)
        │  forwards camera / state / speech calls          ▲
        ▼                                                  │ POST /api/internal/recognitions
 Python ML service (src/ml_service.py, :8000) ─────────────┘ (each typed letter)
   webcam · MediaPipe · SVM · LSTM · hold logic · text-to-speech
```

**Why this split:** the ML (MediaPipe, scikit-learn, PyTorch) only exists in Python,
and only Python can open the laptop webcam. Everything else (the UI, the API the
browser uses, and data storage) is MERN. This "ML microservice behind a Node backend"
pattern is common in industry.

---

## 1. One-time setup (Windows)

1. **Install Node.js LTS** (version 20 or 22) from nodejs.org. Check: `node -v`
2. **Install MongoDB Community Server** from mongodb.com (choose "Install as a Service").
   It then runs automatically on `mongodb://127.0.0.1:27017`.
   Also install **MongoDB Compass** (offered by the installer) to show the data in the demo.
   *Alternative:* a free MongoDB Atlas cluster. Put its connection string in `.env` (step 3).
3. Install and build the MERN part:
   ```
   cd mern
   npm run setup
   copy server\.env.example server\.env
   ```
   `npm run setup` installs the server and client packages and builds the React app
   into `mern/client/dist`. Run `npm run build` again after any change to the React code.

No new Python packages are needed: `ml_service.py` uses FastAPI and uvicorn, which
are already in `requirements.txt`.

## 2. Running it

**Easiest:** double-click `start_mern.bat` in the project root. It opens two
terminals (Python service and Express server) and then the browser.

**By hand** (two terminals, both from the project root):
```
# Terminal 1: recognition service
.venv\Scripts\activate
python src/ml_service.py

# Terminal 2: Express server (also serves the React app)
cd mern\server
npm start
```
Open **http://localhost:5000**.

**Developing the React code** (live reload): keep both terminals running, then in a
third one run `cd mern\client` and `npm run dev`, and open http://localhost:5173.
Vite forwards `/api` and `/video` to Express.

The desktop app (`python src/app.py`) still works. Run only **one** of the two at a time,
because they both use the same webcam.

## 3. API (Express, port 5000)

| Method | Route | What it does | Handled by |
|---|---|---|---|
| POST | /api/camera/start, /api/camera/stop | Start / stop the webcam | forwarded to Python |
| GET | /api/state | Current letter, confidence, hold progress, text | forwarded to Python |
| POST | /api/text/:action | space / delete / clear (400 unknown, 409 camera off) | forwarded to Python |
| POST | /api/speak, /api/speak/stop | Speak current text / stop | forwarded to Python |
| GET | /api/signs | Sign library (26 letters) | forwarded to Python |
| GET | /video | Live MJPEG stream | piped from Python |
| GET / POST | /api/sentences | List / save current text | **MongoDB** |
| DELETE | /api/sentences/:id | Delete (400 bad id, 404 missing) | **MongoDB** |
| POST | /api/sentences/:id/speak | Speak a saved sentence | MongoDB + Python |
| GET / DELETE | /api/history | Last 200 typed letters / clear | **MongoDB** |
| POST | /api/internal/recognitions | Python logs each typed letter | **MongoDB** |

Errors are always JSON `{ "detail": "..." }`. If the Python service is not running,
the app shows "Recognition service is not running" instead of crashing.

MongoDB collections (database `asl_recogniser`):
- `sentences`: `{ text, createdAt }`
- `recognitions`: `{ label, confidence (0–1), createdAt }`

## 4. What changed, file by file

**New**
| File | Purpose |
|---|---|
| `src/ml_service.py` | Python recognition API for Express (no database; sends typed letters to Express) |
| `mern/server/` | Express + Mongoose: `server.js`, `config.js`, `mlClient.js`, `models/`, `routes/` |
| `mern/client/` | React (Vite) app: `App.jsx` + pages `Home`, `Recognise`, `Library`, `History` |
| `mern/package.json` | `npm run setup` / `npm start` shortcuts |
| `start_mern.bat` | One-click start for the demo |

**Changed Python (desktop app still works the same)**
| File | Change | Why |
|---|---|---|
| `recognizer.py` | Optional `logger` argument (default: SQLite) | MERN logs letters to MongoDB, desktop keeps SQLite |
| `recognizer.py` | Undo X before Z, not only D | Bug: the start pose X stayed typed before Z ("…XZ") |
| `camera_worker.py` | Passes `logger`; keeps text across Stop/Start; reports crashes | Bugs: unsaved text was lost on Stop; a crash froze the page silently |
| `gui/video_thread.py`, `gui/recognition_page.py` | Same two fixes for the desktop app | Same bugs |
| `sign_library.py` | One list for everything; `gui/sign_library.py` removed | Bug: two copies in different formats broke the web Sign Library |
| `gui/library_page.py` | Imports `sign_library` from `src/` | Follows the change above |
| `database.py` | `init_db()` creates the `data/` folder | Bug: crashed on a fresh clone with no `data/` |
| `collect_data.py`, `collect_sequences.py` | Message if the webcam can't open | Used to exit silently |

**Behaviour improvements in the MERN UI:** text stays on screen after Stop Camera,
and Save / Speak work while the camera is off (only Space / Delete / Clear need it).

## 5. Viva talking points

- **Why not all JavaScript?** MediaPipe, the SVM and the LSTM are trained and run in
  Python. Rewriting them in JS would risk accuracy for no gain. The Python service is a
  microservice: Express calls it over HTTP, like calling any external API.
- **Why MongoDB?** Sentences and recognitions are independent JSON-like documents with
  no joins. Mongoose gives a schema with validation (`required`, `maxlength`, `min/max`).
- **How does a typed letter reach MongoDB?** Recognizer → `logger` callback → a queue →
  a background thread POSTs it to Express → `Recognition.create()`. The queue means a slow
  or stopped Node server can never freeze the video.
- **Why does the browser talk only to Express?** One origin: no CORS, one place for
  validation and errors, and Python is never exposed to the browser.
- **React ideas used:** components (one per page), `useState` for UI state, `useEffect` for
  loading data and the polling loop, effect *cleanup* to stop polling and release the webcam
  when leaving the page, conditional rendering for pages and tabs. React escapes text
  automatically, so there is no XSS.
- **Express ideas used:** `Router` per resource, `express.json()` middleware, an
  `asyncHandler` wrapper because Express 4 doesn't catch async errors, one error-handling
  middleware returning `{ detail }`, and `express.static` serving the React build.
- **Security:** both servers listen on 127.0.0.1 only. Mongoose validates input and
  queries are objects, not strings, so there is no injection. Ids are checked with
  `isValidObjectId`, the JSON body is limited to 10 kB, and Express validates the text
  action before forwarding it.
- **Limitation (same as before):** localhost only, because the Python service reads the
  laptop's own webcam. A public version would run MediaPipe in the browser (it has a JS
  version) and export the models to ONNX.

## 6. Troubleshooting

| Problem | Fix |
|---|---|
| `Could not connect to MongoDB` | Start the MongoDB service (Windows: Services → MongoDB Server → Start), or check `MONGO_URI` in `mern/server/.env` |
| Toast: "Recognition service is not running" | Start `python src/ml_service.py` with the venv active |
| Page is blank at :5000 | Run `npm run build` in `mern` (or `mern/client`) |
| History stays empty | Express must be running while you sign: Python sends each letter to it |
| "Could not open the webcam" | Close the desktop app or any other app using the camera |
| Port already in use | Change `PORT` in `.env` / set `ML_PORT` and `ML_URL` to match |
