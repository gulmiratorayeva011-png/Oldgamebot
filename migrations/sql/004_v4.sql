ALTER TABLE users ADD COLUMN streak INT NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN bonus_day DATE;
INSERT INTO settings (key, value) VALUES ('daily_bonus', '20,30,40,50,60,70,100'), ('task_rewards', '20,30,50')
  ON CONFLICT (key) DO NOTHING;
INSERT INTO games (slug, title, icon, position, unit_size, unit_reward, daily_limit) VALUES
  ('ninja', 'Meva Ninja', '🍉', 14, 1, 1, 150),
  ('knife', 'Pichoq', '🔪', 15, 1, 2, 150),
  ('mole', 'Krot urish', '🔨', 16, 1, 1, 150)
  ON CONFLICT (slug) DO NOTHING;
