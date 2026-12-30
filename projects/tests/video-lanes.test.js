const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { videoLane, videoPipeline } = require('../utils/video');

const pipeline = (...procedures) => procedures.map((procedure) => ({ procedure, params: {} }));

test('quick edits have a queue of their own', () => {
  assert.equal(videoLane(pipeline('brightness', 'trim', 'speed', 'extract_frames')), 'video_fast');
  assert.equal(videoLane([]), 'video_fast');
  assert.equal(videoLane(undefined), 'video_fast');
});

test('the slowest work in the pipeline decides, wherever it is', () => {
  assert.equal(videoLane(pipeline('subtitles', 'trim')), 'video_subtitles');
  assert.equal(videoLane(pipeline('trim', 'brightness', 'anonymize')), 'video_vision');
  assert.equal(videoLane(pipeline('reframe')), 'video_vision');
  assert.equal(videoLane(pipeline('anonymize', 'subtitles')), 'video_subtitles');
});

test('each video is routed by the tools that apply to it, not by the whole project', () => {
  const project = { tools: [{ position: 0, procedure: 'trim', params: { imgId: 'a' } }] };
  assert.deepEqual(videoPipeline(project, 'b'), []);
  assert.equal(videoLane(videoPipeline(project, 'a')), 'video_fast');
});

// RabbitMQ silently drops a message whose routing key has no queue.
test('videos are published to a declared queue, with the same message as before', () => {
  const rabbitPath = require.resolve('../utils/rabbit_mq');
  const messagesPath = require.resolve('../utils/project_msg');
  const original = require.cache[rabbitPath];
  const sent = [];
  require.cache[rabbitPath] = { id: rabbitPath, filename: rabbitPath, loaded: true, exports: {
    send_rabbit_msg: (msg, queue, options) => sent.push({ msg, queue, options }), read_rabbit_msg() {},
  } };
  delete require.cache[messagesPath];
  try {
    const { send_msg_tool } = require('../utils/project_msg');
    for (const tools of [pipeline('trim'), pipeline('subtitles'), pipeline('anonymize')]) {
      send_msg_tool('id', 'now', 'in', 'out', 'video', { tools }, { lane: videoLane(tools), premium: true });
    }
    send_msg_tool('id', 'now', 'in', 'out', 'border', {}, undefined);
  } finally {
    if (original) require.cache[rabbitPath] = original; else delete require.cache[rabbitPath];
    delete require.cache[messagesPath];
  }
  assert.deepEqual(sent.map((s) => s.queue),
    ['video_fast_queue', 'video_subtitles_queue', 'video_vision_queue', 'border_queue']);
  // quorum queues: up to 4 is normal priority, from 5 on is high
  assert.deepEqual(sent.map((s) => (s.options.priority ?? 0) >= 5), [true, true, true, false]);
  assert.deepEqual(sent.map((s) => s.msg.procedure), ['video', 'video', 'video', 'border']);

  const definitions = path.join(__dirname, '../../rabbitMQ/definitions.json');
  if (!fs.existsSync(definitions)) return; // inside the projects image
  const { queues, bindings } = JSON.parse(fs.readFileSync(definitions, 'utf8'));
  for (const { queue } of sent) {
    assert.ok(queues.some((q) => q.name === queue && q.durable), queue);
    assert.ok(bindings.some((b) => b.routing_key === queue && b.destination === queue), queue);
  }
});
