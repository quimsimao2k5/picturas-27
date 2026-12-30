const test = require('node:test');
const assert = require('node:assert/strict');
const { EventEmitter } = require('node:events');

test('keeps consuming after the broker restarts', (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  t.mock.method(console, 'error', () => {});
  t.mock.method(console, 'log', () => {});
  const connections = [];
  let down = false;
  const amqp = {
    connect(_url, done) {
      if (down) return done(new Error('ECONNREFUSED'));
      const connection = new EventEmitter();
      connection.close = () => connection.emit('close');
      connection.createChannel = (ready) => ready(null, {
        assertExchange() {},
        assertQueue: (queue, _options, asserted) => asserted(null, { queue }),
        consume: (_queue, deliver) => { connection.deliver = deliver; },
        ack: (msg) => { msg.acked = true; },
      });
      connections.push(connection);
      done(null, connection);
    },
  };
  const amqpPath = require.resolve('amqplib/callback_api');
  const saved = require.cache[amqpPath];
  require.cache[amqpPath] = { id: amqpPath, filename: amqpPath, loaded: true, exports: amqp };
  t.after(() => { if (saved) require.cache[amqpPath] = saved; else delete require.cache[amqpPath]; });
  delete require.cache[require.resolve('../utils/rabbit_mq')];

  const received = [];
  require('../utils/rabbit_mq').read_rabbit_msg('project_queue', (msg) => received.push(msg.id));
  connections[0].deliver({ id: 1 });

  down = true;
  connections[0].emit('close');
  t.mock.timers.tick(3000); // refused: tries again
  down = false;
  t.mock.timers.tick(3000);
  assert.equal(connections.length, 2);
  const msg = { id: 2 };
  connections[1].deliver(msg);
  assert.deepEqual(received, [1, 2]);
  assert.ok(msg.acked);
});
