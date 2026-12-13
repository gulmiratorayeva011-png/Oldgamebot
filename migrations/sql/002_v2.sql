ALTER TABLE users ADD COLUMN lang VARCHAR(2);
ALTER TABLE users ADD COLUMN theme VARCHAR(12) NOT NULL DEFAULT 'emerald';
ALTER TABLE users ADD COLUMN state VARCHAR(40) NOT NULL DEFAULT '';
ALTER TABLE game_sessions ADD COLUMN chat_inputs TEXT;
CREATE TABLE topups (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  amount BIGINT NOT NULL CHECK (amount > 0),
  price BIGINT NOT NULL CHECK (price > 0),
  status VARCHAR(12) NOT NULL DEFAULT 'waiting',
  receipt_id TEXT NOT NULL DEFAULT '',
  receipt_uid VARCHAR(128) NOT NULL DEFAULT '',
  admin_id BIGINT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_topups_status ON topups (status, id DESC);
CREATE TABLE support_messages (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  from_admin BOOLEAN NOT NULL DEFAULT FALSE,
  admin_id BIGINT,
  body TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_support_user ON support_messages (user_id, id);
INSERT INTO settings (key, value) VALUES ('order_chat', ''), ('card_number', ''), ('card_holder', ''),
  ('topup_packs', '25000:1000,50000:2000,100000:4000,125000:5000,250000:10000,500000:20000,1000000:40000')
  ON CONFLICT (key) DO NOTHING;
