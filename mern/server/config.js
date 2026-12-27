import dotenv from "dotenv";

dotenv.config();

export const PORT = Number(process.env.PORT) || 5000;
export const MONGO_URI = process.env.MONGO_URI || "mongodb://127.0.0.1:27017/asl_recogniser";
export const ML_URL = process.env.ML_URL || "http://127.0.0.1:8000";
