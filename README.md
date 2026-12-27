# AI-Based Sign Language Recognition and Text Conversion System

**ASL Recogniser** reads American Sign Language fingerspelling from a laptop webcam and turns it into text. MediaPipe finds 21 hand landmarks in each video frame, an SVM recognises the 24 static letters, and an LSTM recognises J and Z, which need movement. Recognised letters build up into sentences that can be spoken aloud and saved. The main app is a MERN web app with a Python recognition service; the original PyQt6 desktop app is also included.

**Author:** Priyangsu Roy

## Features

- Recognises 24 static letters with an SVM, and J and Z with an LSTM
- Hold-to-type: hold a sign still briefly to type the letter
- Space, delete and clear buttons
- Text-to-speech for the current text and for saved sentences
- Saved sentences and a history of typed letters
- Sign library describing all 26 letters

## Architecture

```
Browser (React)
      |
      v
Express + Node (:5000) -----> MongoDB (sentences, history)
      |          ^
      v          |  each typed letter
Python ML service (:8000)
webcam, MediaPipe, SVM, LSTM, text-to-speech
```

**Why is Python a microservice?** The models are trained and run with Python libraries (MediaPipe, scikit-learn, PyTorch), so Express calls them over HTTP instead of reimplementing them in JavaScript.

## Tech stack

| Part | Technology |
|---|---|
| Frontend | React 18, Vite |
| Backend | Node.js, Express, Mongoose |
| Database | MongoDB (web app), SQLite (desktop app) |
| ML service | FastAPI, Uvicorn |
| Hand tracking | MediaPipe, OpenCV |
| Models | scikit-learn (SVM), PyTorch (LSTM) |
| Text-to-speech | pyttsx3 |
| Desktop app | PyQt6 |

## Folder structure

```
├── data/               landmark CSVs for the static letters
├── data_seq/           motion clips for J, Z and NONE
├── docs/               detailed MERN setup and design notes
├── mern/
│   ├── client/         React app
│   └── server/         Express API and MongoDB models
├── models/             trained models and the MediaPipe hand model
├── src/                Python code
│   ├── ml_service.py   recognition service for the web app
│   ├── app.py          desktop app
│   └── gui/            desktop app pages
├── requirements.txt
└── start_mern.bat      starts the web app
```

## Setup

The project was built and tested on Windows. `requirements.txt` includes Windows-only packages.

You need:

- Python 3 (developed with 3.14)
- Node.js 20 or newer
- MongoDB Community Server, running as a service on the default port
- A webcam

From the project root:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

cd mern
npm run setup
copy server\.env.example server\.env
cd ..
```

`npm run setup` installs the server and client packages and builds the React app. The trained models are included, so you can run the app without training anything.

## Running the app

### Web app

Double-click `start_mern.bat`, or use two terminals from the project root:

```bat
:: Terminal 1: recognition service
.venv\Scripts\activate
python src/ml_service.py
```

```bat
:: Terminal 2: Express server
cd mern\server
npm start
```

Then open http://localhost:5000.

### Desktop app

```bat
.venv\Scripts\activate
python src/app.py
```

Only one app can use the webcam at a time, so stop the web app first.

## Training your own models

Run these from the project root with the virtual environment active.

| Step | Command | Result |
|---|---|---|
| Record static letters | `python src/collect_data.py` | 100 samples per run in `data/` |
| Record J, Z and NONE clips | `python src/collect_sequences.py` | Clips in `data_seq/` |
| Import letter photos | `python src/import_images.py path/to/dataset --signer name1` | Landmark CSVs in `data/` |
| Train the static model | `python src/train.py` | Overwrites `models/model.pkl` |
| Train the J/Z model | `python src/train_dynamic.py` | Overwrites `models/dynamic.pt` |
| Evaluate the static model | `python src/evaluate.py` | Most confused letters and `models/confusion_matrix.png` |

For `import_images.py`, each photo must be in a folder named after its letter. To test on a person the model has never seen, set `TEST_SIGNER` in `src/train.py`.

## API endpoints

All routes are served by Express on port 5000.

| Method | Route | What it does | Handled by |
|---|---|---|---|
| POST | `/api/camera/start`, `/api/camera/stop` | Start or stop the webcam | Python |
| GET | `/api/state` | Current letter, confidence, hold progress and text | Python |
| POST | `/api/text/:action` | `space`, `delete` or `clear` (400 unknown, 409 camera off) | Python |
| POST | `/api/speak`, `/api/speak/stop` | Speak the current text, or stop | Python |
| GET | `/api/signs` | Sign library (26 letters) | Python |
| GET | `/video` | Live MJPEG stream | Python |
| GET, POST | `/api/sentences` | List sentences, or save the current text | MongoDB |
| DELETE | `/api/sentences/:id` | Delete a sentence (400 bad id, 404 missing) | MongoDB |
| POST | `/api/sentences/:id/speak` | Speak a saved sentence | MongoDB and Python |
| GET, DELETE | `/api/history` | Last 200 typed letters, or clear them | MongoDB |
| POST | `/api/internal/recognitions` | Python logs each typed letter | MongoDB |

See [docs/MERN_SETUP.md](docs/MERN_SETUP.md) for more detail.

## Results

The static dataset has 14,500 samples: 7,300 recorded by five people and 7,200 from a Kaggle ASL image dataset.

| Model | Test | Accuracy |
|---|---|---|
| SVM | Random split of one recording session | 99.2% |
| SVM | Leave one signer out: three people, each tested separately | 78–90% |
| SVM | Kaggle images held out, trained only on the webcam recordings | 45.6% |
| LSTM (J, Z, NONE) | 30 held-out clips | 90% |

The 99.2% figure is inflated, because very similar frames of the same person appear in both the training and test sets. The leave-one-signer-out figures are a better guide to how the app performs for a new user.

## Limitations

- All data was recorded in one session, so lighting and background vary little.
- J and Z need more data: there are 50 clips of each, all from one person.
- The J/Z training clips are 30 frames long, but the live app uses 45-frame windows, so live J/Z accuracy may differ from the 90% test result.
- Some similar handshapes, such as S and T or R and U, are often confused for new signers.
- The web app runs on one computer only, because the Python service reads that computer's webcam.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Camera blocked or turned off" | Check the laptop's physical camera switch. On a Lenovo LOQ it is on the right side. |
| Webcam is busy or won't open | Close other apps that use the camera. If it still fails, run `set OPENCV_VIDEOIO_PRIORITY_MSMF=0` in the terminal before starting the Python app. |
| "Recognition service is not running" | Start `python src/ml_service.py` first, with the virtual environment active. |
| "Could not connect to MongoDB" | Start the MongoDB service (Windows Services → MongoDB Server → Start), or check `MONGO_URI` in `mern/server/.env`. |
| Blank page or "Cannot GET /" at :5000 | Run `npm run build` in the `mern` folder, then restart the Express server. |

## Credits

- [MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) by Google, for hand landmark detection
- An ASL image dataset from Kaggle, for half of the static training samples

## License

The code is released under the [MIT License](LICENSE). It does not cover third-party material: the MediaPipe hand model (`models/hand_landmarker.task`) and the landmarks taken from the Kaggle dataset (`data/*_kaggle1_*.csv`) remain under their own terms.
