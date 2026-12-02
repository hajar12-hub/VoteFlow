CREATE TABLE IF NOT EXISTS votes (
  option_id TEXT PRIMARY KEY,
  count BIGINT NOT NULL DEFAULT 0 CHECK (count >= 0),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
INSERT INTO votes(option_id, count) VALUES ('cats', 0), ('dogs', 0)
ON CONFLICT (option_id) DO NOTHING;
