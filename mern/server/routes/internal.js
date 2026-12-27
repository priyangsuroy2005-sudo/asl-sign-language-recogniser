// Called by the Python service (not the browser) each time a letter is typed.
import { Router } from "express";
import Recognition from "../models/Recognition.js";
import { asyncHandler } from "../mlClient.js";

const router = Router();

router.post("/recognitions", asyncHandler(async (req, res) => {
  const { label, confidence } = req.body ?? {};
  const row = await Recognition.create({ label, confidence });  // schema validates both
  res.status(201).json({ id: row._id.toString() });
}));

export default router;
