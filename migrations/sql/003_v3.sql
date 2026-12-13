ALTER TABLE users ADD COLUMN draft TEXT NOT NULL DEFAULT '';
ALTER TABLE games ADD COLUMN chat BOOLEAN NOT NULL DEFAULT FALSE;
INSERT INTO games (slug, title, icon, position, unit_size, unit_reward, daily_limit, chat) VALUES
  ('galaxy', 'Galaktika', '🚀', 8, 1, 1, 400, FALSE),
  ('racer', 'Poyga', '🏎', 9, 1, 2, 400, FALSE),
  ('jumper', 'Sakrash', '🦘', 10, 5, 2, 400, FALSE),
  ('stack', 'Minora', '🏗', 11, 1, 2, 300, FALSE),
  ('mines', 'Minalar', '💣', 12, 1, 2, 200, TRUE),
  ('xo', 'X-O', '⭕', 13, 1, 20, 200, TRUE)
  ON CONFLICT (slug) DO NOTHING;
