const Run = require("../models/run");

module.exports.create = (run) => Run.create(run);

// Both are atomic: whoever gets the document is the only one who refunds it.
module.exports.take = (project_id, token) => Run.findOneAndDelete({ project_id, token }).exec();

module.exports.spend = (project_id, token, ops) =>
  Run.findOneAndUpdate({ project_id, token, ops: { $gte: ops } }, { $inc: { ops: -ops } }).exec();
