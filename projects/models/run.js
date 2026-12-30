const mongoose = require("mongoose");

// The operations paid for one run of a project, until its results are delivered.
const runSchema = new mongoose.Schema({
  project_id: { type: mongoose.Schema.Types.ObjectId, required: true },
  token: { type: Number, required: true }, // project.activeToken of the run
  payer: { type: String, required: true }, // who pressed Apply: not always the owner
  ops: { type: Number, required: true }, // still refundable
  newTools: { type: Number, default: 0 }, // AI tools the project paid for in this run
  createdAt: { type: Date, default: Date.now, expires: "2d" }, // the quota is daily
});
runSchema.index({ project_id: 1, token: 1 }, { unique: true });

module.exports = mongoose.model("run", runSchema);
