import { Router } from "express";
import mongoose from "mongoose";
import Sentence from "../models/Sentence.js";
import { ml, asyncHandler, HttpError } from "../mlClient.js";

const router = Router();

function findId(req) {
  const { id } = req.params;
  if (!mongoose.isValidObjectId(id)) throw new HttpError(400, "Invalid sentence id");
  return id;
}

// GET /api/sentences: newest first
router.get("/", asyncHandler(async (req, res) => {
  const sentences = await Sentence.find().sort({ createdAt: -1 });
  res.json(sentences.map((s) => s.toClient()));
}));

// POST /api/sentences: save the text currently in the recogniser
router.post("/", asyncHandler(async (req, res) => {
  const state = await ml("GET", "/state");
  const text = (state.text || "").trim();
  if (!text) throw new HttpError(400, "Nothing to save");
  const sentence = await Sentence.create({ text });
  res.status(201).json({ id: sentence._id.toString() });
}));

// DELETE /api/sentences/:id
router.delete("/:id", asyncHandler(async (req, res) => {
  const result = await Sentence.deleteOne({ _id: findId(req) });
  if (result.deletedCount === 0) throw new HttpError(404, "Sentence not found");
  res.json({ ok: true });
}));

// POST /api/sentences/:id/speak: read a saved sentence aloud
router.post("/:id/speak", asyncHandler(async (req, res) => {
  const sentence = await Sentence.findById(findId(req));
  if (!sentence) throw new HttpError(404, "Sentence not found");
  res.json(await ml("POST", "/speak", { text: sentence.text }));
}));

export default router;
