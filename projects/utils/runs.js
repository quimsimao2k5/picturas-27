// Quota of a run: operations are charged when it starts, and given back once, at most,
// for whatever is not delivered (cancelled, not started or failed).
function createRuns({ Run, refund, unmarkPaidTools }) {
  async function giveBack(payer, ops) {
    if (!(ops > 0)) return;
    for (let attempt = 1; ; attempt++) {
      try {
        return await refund(payer, ops);
      } catch (err) {
        console.error(`[QUOTA] refund of ${ops} failed (attempt ${attempt}):`, err.message);
        if (attempt === 3) return;
      }
    }
  }

  return {
    open: (project_id, token, payer, ops, newTools) => Run.create({ project_id, token, payer, ops, newTools }),

    // Results delivered: nothing to give back any more
    deliver: (project_id, token) => Run.take(project_id, token),

    // One item failed, or some of its tools changed nothing; the rest goes on
    async giveBackPart(project_id, token, ops) {
      if (!(ops > 0)) return;
      const run = await Run.spend(project_id, token, ops);
      if (run) await giveBack(run.payer, ops);
    },

    // Nothing of the run will be delivered
    async abandon(project_id, token) {
      const run = await Run.take(project_id, token);
      if (!run) return;
      if (run.newTools > 0) await unmarkPaidTools(project_id, run.newTools);
      await giveBack(run.payer, run.ops);
    },

    giveBack,
  };
}

module.exports = { createRuns };
