import mongoose from "mongoose";

const sentenceSchema = new mongoose.Schema(
  {
    text: { type: String, required: true, trim: true, maxlength: 1000 },
  },
  { timestamps: { createdAt: true, updatedAt: false } }
);

sentenceSchema.index({ createdAt: -1 });

// Shape sent to the React app: { id, text, created_at }
sentenceSchema.methods.toClient = function () {
  return { id: this._id.toString(), text: this.text, created_at: this.createdAt.toISOString() };
};

export default mongoose.model("Sentence", sentenceSchema);
