import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import express from "express";
import mongoose from "mongoose";

import { PORT, MONGO_URI, ML_URL } from "./config.js";
import recognitionRoutes from "./routes/recognition.js";
import sentenceRoutes from "./routes/sentences.js";
import historyRoutes from "./routes/history.js";
import internalRoutes from "./routes/internal.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CLIENT_DIST = path.join(__dirname, "..", "client", "dist");

const app = express();
app.use(express.json({ limit: "10kb" }));

// ---------- REST API ----------
app.use("/api", recognitionRoutes);
app.use("/api/sentences", sentenceRoutes);
app.use("/api/history", historyRoutes);
app.use("/api/internal", internalRoutes);
app.use("/api", (req, res) => res.status(404).json({ detail: "Not found" }));

// ---------- live video ----------
// Pipe the MJPEG stream from the Python service straight through to the browser.
app.get("/video", (req, res) => {
  const upstream = http.get(`${ML_URL}/video`, (mlRes) => {
    res.writeHead(mlRes.statusCode, mlRes.headers);
    mlRes.pipe(res);
  });
  upstream.on("error", () => {
    if (!res.headersSent) res.status(503).end();
  });
  // res "close" = the browser went away. (req "close" can fire as soon as the
  // GET request has been read, which would cut the stream off immediately.)
  res.on("close", () => upstream.destroy());
});

// ---------- React build (production) ----------
// After `npm run build` in mern/client, this server also serves the React app,
// so the whole application runs at http://localhost:PORT.
if (fs.existsSync(CLIENT_DIST)) {
  app.use(express.static(CLIENT_DIST));
  app.get("*", (req, res) => res.sendFile(path.join(CLIENT_DIST, "index.html")));
}

// ---------- errors ----------
// Every error becomes JSON { detail }, the same shape FastAPI uses.
app.use((err, req, res, next) => {
  let status = err.status || 500;
  if (err instanceof mongoose.Error.ValidationError) status = 400;
  if (status >= 500 && status !== 503) console.error(err);
  res.status(status).json({ detail: status === 500 ? "Server error" : err.message });
});

async function main() {
  try {
    await mongoose.connect(MONGO_URI, { serverSelectionTimeoutMS: 5000 });
  } catch (err) {
    console.error(`Could not connect to MongoDB at ${MONGO_URI}. Is MongoDB running?\n${err.message}`);
    process.exit(1);
  }
  console.log(`Connected to MongoDB (${mongoose.connection.name})`);

  // 127.0.0.1 only: no other device on the Wi-Fi can open the app or the webcam stream.
  app.listen(PORT, "127.0.0.1", () => {
    console.log(`Server running at http://localhost:${PORT}`);
    console.log(`Recognition service expected at ${ML_URL}`);
  });
}

main();
