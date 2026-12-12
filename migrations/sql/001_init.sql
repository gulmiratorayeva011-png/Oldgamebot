CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  username VARCHAR(64),
  first_name VARCHAR(128) NOT NULL DEFAULT '',
  photo_url TEXT,
  balance BIGINT NOT NULL DEFAULT 0 CHECK (balance >= 0),
  is_blocked BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_day DATE NOT NULL
);
CREATE INDEX ix_users_balance ON users (balance DESC);
CREATE TABLE admins (
  user_id BIGINT PRIMARY KEY,
  role VARCHAR(20) NOT NULL,
  perms TEXT NOT NULL DEFAULT '',
  added_by BIGINT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE games (
  slug VARCHAR(20) PRIMARY KEY,
  title VARCHAR(50) NOT NULL,
  icon VARCHAR(10) NOT NULL,
  position INT NOT NULL,
  unit_size INT NOT NULL CHECK (unit_size > 0),
  unit_reward INT NOT NULL CHECK (unit_reward >= 0),
  daily_limit INT NOT NULL CHECK (daily_limit >= 0),
  enabled BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE game_sessions (
  id VARCHAR(40) PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  game VARCHAR(20) NOT NULL REFERENCES games(slug),
  seed BIGINT NOT NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'started',
  started_at TIMESTAMPTZ NOT NULL,
  finished_at TIMESTAMPTZ
);
CREATE INDEX ix_sessions_user ON game_sessions (user_id, status);
CREATE TABLE scores (
  id BIGSERIAL PRIMARY KEY,
  session_id VARCHAR(40) NOT NULL UNIQUE REFERENCES game_sessions(id),
  user_id BIGINT NOT NULL REFERENCES users(id),
  game VARCHAR(20) NOT NULL REFERENCES games(slug),
  score INT NOT NULL,
  reward INT NOT NULL,
  day DATE NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_scores_user ON scores (user_id, game, day);
CREATE TABLE transactions (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  amount BIGINT NOT NULL,
  balance_after BIGINT NOT NULL,
  kind VARCHAR(20) NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  idem_key VARCHAR(120) NOT NULL UNIQUE,
  actor_id BIGINT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_tx_user ON transactions (user_id, id DESC);
CREATE TABLE orders (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  kind VARCHAR(10) NOT NULL,
  stars INT NOT NULL DEFAULT 0,
  target_username VARCHAR(40) NOT NULL,
  price BIGINT NOT NULL CHECK (price > 0),
  status VARCHAR(12) NOT NULL DEFAULT 'pending',
  request_id VARCHAR(64) NOT NULL,
  admin_id BIGINT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (user_id, request_id)
);
CREATE INDEX ix_orders_status ON orders (status, id DESC);
CREATE TABLE referrals (
  invited_id BIGINT PRIMARY KEY REFERENCES users(id),
  inviter_id BIGINT NOT NULL REFERENCES users(id),
  rewarded BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (invited_id <> inviter_id)
);
CREATE INDEX ix_ref_inviter ON referrals (inviter_id);
CREATE TABLE promocodes (
  id SERIAL PRIMARY KEY,
  code VARCHAR(32) NOT NULL UNIQUE,
  reward INT NOT NULL CHECK (reward > 0),
  max_uses INT NOT NULL CHECK (max_uses > 0),
  used INT NOT NULL DEFAULT 0,
  expires_at TIMESTAMPTZ,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  deleted BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE promocode_uses (
  promo_id INT NOT NULL REFERENCES promocodes(id),
  user_id BIGINT NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (promo_id, user_id)
);
CREATE TABLE channels (
  id SERIAL PRIMARY KEY,
  chat_id VARCHAR(64) NOT NULL UNIQUE,
  title VARCHAR(128) NOT NULL,
  url TEXT NOT NULL
);
CREATE TABLE settings (
  key VARCHAR(40) PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE broadcasts (
  id SERIAL PRIMARY KEY,
  body TEXT NOT NULL,
  photo TEXT NOT NULL DEFAULT '',
  button_text VARCHAR(64) NOT NULL DEFAULT '',
  button_url TEXT NOT NULL DEFAULT '',
  status VARCHAR(12) NOT NULL DEFAULT 'sending',
  total INT NOT NULL DEFAULT 0,
  sent INT NOT NULL DEFAULT 0,
  failed INT NOT NULL DEFAULT 0,
  last_user_id BIGINT NOT NULL DEFAULT 0,
  created_by BIGINT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE admin_logs (
  id BIGSERIAL PRIMARY KEY,
  admin_id BIGINT NOT NULL,
  action VARCHAR(40) NOT NULL,
  details TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
INSERT INTO games (slug, title, icon, position, unit_size, unit_reward, daily_limit) VALUES
  ('tetris', 'Tetris', '🧱', 1, 100, 5, 500),
  ('flappy', 'Flappy Bird', '🐤', 2, 1, 2, 500),
  ('snake', 'Snake', '🐍', 3, 1, 2, 500),
  ('2048', '2048', '🔢', 4, 500, 5, 500),
  ('pong', 'Ping Pong', '🏓', 5, 1, 3, 300),
  ('breakout', 'Breakout', '🏏', 6, 5, 2, 400),
  ('memory', 'Memory', '🧠', 7, 1, 2, 160);
INSERT INTO settings (key, value) VALUES ('referral_reward', '100'), ('announce_chat', '');
