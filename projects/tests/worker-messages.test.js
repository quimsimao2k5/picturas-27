const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

function load() {
  const rabbitPath = require.resolve('../utils/rabbit_mq');
  const messagesPath = require.resolve('../utils/project_msg');
  const broadcasts = [];
  const readers = {};
  require.cache[rabbitPath] = { id: rabbitPath, filename: rabbitPath, loaded: true, exports: {
    send_rabbit_msg() {}, broadcast_rabbit_msg: (msg) => broadcasts.push(msg),
    read_rabbit_msg: (queue, callback) => { readers[queue] = callback; },
  } };
  delete require.cache[messagesPath];
  const messages = require('../utils/project_msg');
  delete require.cache[rabbitPath];
  delete require.cache[messagesPath];
  return { ...messages, broadcasts, readers };
}

test('cancelling reaches every worker, and only when there is something to stop', () => {
  const { send_msg_cancel, broadcasts } = load();
  send_msg_cancel([]);
  send_msg_cancel(['a', 'b']);
  assert.deepEqual(broadcasts, [{ cancel: ['a', 'b'] }]);
});

test('a video that no worker could finish comes back as an error of that job', () => {
  const { read_msg, readers } = load();
  const received = [];
  read_msg((msg) => received.push(JSON.parse(msg.content.toString())));
  readers.video_failed_queue({ content: Buffer.from(JSON.stringify({ messageId: 'request-1', procedure: 'video' })) });
  assert.equal(received[0].correlationId, 'request-1');
  assert.equal(received[0].status, 'error');
  assert.match(received[0].error.msg, /several attempts/);
});

test('video queues give up after a few attempts, into a queue that exists', (t) => {
  const file = path.join(__dirname, '../../rabbitMQ/definitions.json');
  if (!fs.existsSync(file)) return t.skip('inside the projects image');
  const { queues, bindings, exchanges } = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const name of ['video_fast_queue', 'video_subtitles_queue', 'video_vision_queue']) {
    const options = queues.find((q) => q.name === name).arguments;
    assert.equal(options['x-queue-type'], 'quorum');
    assert.equal(options['x-delivery-limit'], 2);
    assert.ok(bindings.some((b) => b.source === options['x-dead-letter-exchange'] &&
      b.routing_key === options['x-dead-letter-routing-key'] && b.destination === 'video_failed_queue'));
  }
  assert.ok(exchanges.some((e) => e.name === 'picturas_control' && e.type === 'fanout'));
});
