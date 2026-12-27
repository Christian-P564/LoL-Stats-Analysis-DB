-- Enable foreign key enforcement in SQLite
PRAGMA foreign_keys = ON;

-- 1. Player table (Every unique account pulled from matches)
CREATE TABLE IF NOT EXISTS players (
    puuid TEXT PRIMARY KEY,
    game_name TEXT,
    tag_line TEXT,
    last_updated INTEGER
);

-- 2. Matches table (Matches pulled from the match history with high level data)
CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY,
    game_creation INTEGER,
    game_duration INTEGER,
    queue_id INTEGER,
    game_version TEXT
);

-- 3. Match Participants table (10 players per match joined)
CREATE TABLE IF NOT EXISTS match_participants (
    match_id TEXT NOT NULL,
    puuid TEXT NOT NULL,
    champion_name TEXT,
    team_position TEXT,
    win INTEGER,
    kills INTEGER,
    deaths INTEGER,
    assists INTEGER,
    total_damage_dealt INTEGER,
    gold_earned INTEGER,
    total_minions_killed INTEGER,
    vision_score INTEGER,
    PRIMARY KEY (match_id, puuid),
    FOREIGN KEY (match_id) REFERENCES matches(match_id) ON DELETE CASCADE,
    FOREIGN KEY (puuid) REFERENCES players(puuid) ON DELETE CASCADE
);

-- Indexes to speed up common analytical queries (win rate by champion, player history)
CREATE INDEX IF NOT EXISTS idx_participants_puuid ON match_participants(puuid);
CREATE INDEX IF NOT EXISTS idx_participants_champion ON match_participants(champion_name);