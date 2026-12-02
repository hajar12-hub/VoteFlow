import express from 'express';
import Redis from 'ioredis';

export function createApp(redis) {
  const app = express();
  app.use(express.json({ limit: '8kb' }));
  app.get('/healthz', async (_req, res) => {
    try { await redis.ping(); res.json({ status: 'ok' }); }
    catch { res.status(503).json({ status: 'unavailable' }); }
  });
  app.post('/votes', async (req, res) => {
    const { option } = req.body ?? {};
    if (!['cats', 'dogs'].includes(option)) return res.status(400).json({ error: 'option must be cats or dogs' });
    try { await redis.lpush('votes', JSON.stringify({ option, submittedAt: new Date().toISOString() })); res.status(202).json({ accepted: true }); }
    catch { res.status(503).json({ error: 'queue unavailable' }); }
  });
  return app;
}

if (process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href) {
  const redis = new Redis(process.env.REDIS_URL || 'redis://localhost:6379/0', { maxRetriesPerRequest: 1 });
  const server = createApp(redis).listen(3000, '0.0.0.0');
  for (const signal of ['SIGTERM', 'SIGINT']) process.on(signal, async () => { server.close(); await redis.quit(); process.exit(0); });
}
