import test from 'node:test';
import assert from 'node:assert/strict';
import { createApp } from '../server.js';

test('valid vote is queued and acknowledged', async () => {
  const queued = [];
  const redis = { ping: async () => 'PONG', lpush: async (...args) => queued.push(args) };
  const server = createApp(redis).listen(0);
  await new Promise((resolve) => server.once('listening', resolve));
  try {
    const response = await fetch(`http://127.0.0.1:${server.address().port}/votes`, {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ option: 'dogs' }),
    });
    assert.equal(response.status, 202);
    assert.equal(queued.length, 1);
    assert.equal(JSON.parse(queued[0][1]).option, 'dogs');
  } finally { await new Promise((resolve, reject) => server.close((err) => err ? reject(err) : resolve())); }
});

test('invalid option is rejected without queueing', async () => {
  const redis = { ping: async () => 'PONG', lpush: async () => assert.fail('must not enqueue') };
  const server = createApp(redis).listen(0);
  await new Promise((resolve) => server.once('listening', resolve));
  try {
    const response = await fetch(`http://127.0.0.1:${server.address().port}/votes`, {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ option: 'parrots' }),
    });
    assert.equal(response.status, 400);
  } finally { await new Promise((resolve, reject) => server.close((err) => err ? reject(err) : resolve())); }
});
