import mongoose from "mongoose";

// One document per letter the recogniser typed (the Recognition Log).
const recognitionSchema = new mongoose.Schema(
  {
    label: { type: String, required: true, trim: true, maxlength: 10 },
    confidence: { type: Number, required: true, min: 0, max: 1 },
  },
  { timestamps: { createdAt: true, updatedAt: false } }
);

recognitionSchema.index({ createdAt: -1 });

recognitionSchema.methods.toClient = function () {
  return {
    id: this._id.toString(),
    label: this.label,
    confidence: this.confidence,
    created_at: this.createdAt.toISOString(),
  };
};

export default mongoose.model("Recognition", recognitionSchema);
