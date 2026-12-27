import { Router } from "express";
import Recognition from "../models/Recognition.js";
import { asyncHandler } from "../mlClient.js";

const router = Router();

// GET /api/history: the last 200 typed letters
router.get("/", asyncHandler(async (req, res) => {
  const rows = await Recognition.find().sort({ createdAt: -1 }).limit(200);
  res.json(rows.map((r) => r.toClient()));
}));

// DELETE /api/history: clear the log
router.delete("/", asyncHandler(async (req, res) => {
  await Recognition.deleteMany({});
  res.json({ ok: true });
}));

export default router;
