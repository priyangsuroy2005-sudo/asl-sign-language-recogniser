// Routes the React app uses to control recognition. Express forwards each one
// to the Python service, so the browser only ever talks to this one server.
import { Router } from "express";
import { ml, asyncHandler, HttpError } from "../mlClient.js";

const router = Router();
const TEXT_ACTIONS = ["space", "delete", "clear"];

router.post("/camera/start", asyncHandler(async (req, res) => {
  res.json(await ml("POST", "/camera/start"));
}));

router.post("/camera/stop", asyncHandler(async (req, res) => {
  res.json(await ml("POST", "/camera/stop"));
}));

router.get("/state", asyncHandler(async (req, res) => {
  res.json(await ml("GET", "/state"));
}));

router.post("/text/:action", asyncHandler(async (req, res) => {
  const { action } = req.params;
  if (!TEXT_ACTIONS.includes(action)) throw new HttpError(400, "Unknown action");
  res.json(await ml("POST", `/text/${action}`));
}));

router.post("/speak", asyncHandler(async (req, res) => {
  res.json(await ml("POST", "/speak", {}));  // empty body = speak the current text
}));

router.post("/speak/stop", asyncHandler(async (req, res) => {
  res.json(await ml("POST", "/speak/stop"));
}));

router.get("/signs", asyncHandler(async (req, res) => {
  res.json(await ml("GET", "/signs"));
}));

export default router;
