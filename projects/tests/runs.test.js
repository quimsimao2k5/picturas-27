const test = require('node:test');
const assert = require('node:assert/strict');
const { createRuns } = require('../utils/runs');

// Same guarantees as controllers/run.js: each document is taken or spent atomically.
function setup({ failures = 0 } = {}) {
  const docs = new Map();
  const refunds = [];
  const unmarked = [];
  const runs = createRuns({
    Run: {
      create: async (run) => { docs.set(`${run.project_id}/${run.token}`, run); },
      take: async (project, token) => {
        const run = docs.get(`${project}/${token}`) ?? null;
        docs.delete(`${project}/${token}`);
        return run;
      },
      spend: async (project, token, ops) => {
        const run = docs.get(`${project}/${token}`);
        if (!run || run.ops < ops) return null;
        run.ops -= ops;
        return run;
      },
    },
    refund: async (payer, ops) => {
      if (failures-- > 0) throw new Error('users is down');
      refunds.push([payer, ops]);
    },
    unmarkPaidTools: async (project, tools) => unmarked.push([project, tools]),
  });
  return { runs, refunds, unmarked };
}

test('cancelling gives everything back once, to whoever paid', async () => {
  const { runs, refunds, unmarked } = setup();
  await runs.open('p', 1, 'editor', 5, 2);
  await Promise.all([runs.abandon('p', 1), runs.abandon('p', 1)]);
  assert.deepEqual(refunds, [['editor', 5]]);
  assert.deepEqual(unmarked, [['p', 2]], 'AI tools must be paid again in the next run');
});

test('a failed item is given back and is not counted again on cancel', async () => {
  const { runs, refunds } = setup();
  await runs.open('p', 1, 'u', 5, 0);
  await runs.giveBackPart('p', 1, 2);
  await runs.giveBackPart('p', 1, 0);
  await runs.abandon('p', 1);
  assert.deepEqual(refunds, [['u', 2], ['u', 3]]);
});

test('delivered, unknown and other runs are never given back', async () => {
  const { runs, refunds } = setup();
  await runs.open('p', 1, 'u', 3, 0);
  await runs.open('p', 2, 'u', 4, 0);
  await runs.deliver('p', 1);
  await runs.abandon('p', 1);
  await runs.giveBackPart('p', 1, 3);
  await runs.abandon('p', 9);
  assert.deepEqual(refunds, []);
});

test('a refund is retried while users is unavailable, without breaking the caller', async () => {
  const silent = console.error;
  console.error = () => {};
  try {
    const twice = setup({ failures: 2 });
    await twice.runs.giveBack('u', 1);
    assert.deepEqual(twice.refunds, [['u', 1]]);
    const always = setup({ failures: 99 });
    await always.runs.giveBack('u', 1);
    assert.deepEqual(always.refunds, []);
  } finally {
    console.error = silent;
  }
});
