import os
import sqlite3
import time
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("RIOT_API_KEY")
HEADERS = {"X-Riot-Token": API_KEY}
REGION = "americas"  # Use americas, europe, asia, or sea for Account-v1 / Match-v5

def init_db(conn):
    with open("schema.sql", "r") as f:
        conn.executescript(f.read())

def get_puuid(game_name, tag_line):
    url = f"https://{REGION}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
    resp = requests.get(url, headers=HEADERS)
    resp.raise_for_status()
    return resp.json()

def get_match_ids(puuid, count=20):
    url = f"https://{REGION}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
    resp = requests.get(url, headers=HEADERS, params={"count": count})
    resp.raise_for_status()
    return resp.json()

def get_match_detail(match_id):
    url = f"https://{REGION}.api.riotgames.com/lol/match/v5/matches/{match_id}"
    resp = requests.get(url, headers=HEADERS)
    resp.raise_for_status()
    return resp.json()

def update_player_matches(conn, game_name, tag_line, count=10):
    account = get_puuid(game_name, tag_line)
    puuid = account["puuid"]

    conn.execute(
        """
        INSERT INTO players (puuid, game_name, tag_line, last_updated)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(puuid) DO UPDATE SET
            game_name = excluded.game_name,
            tag_line = excluded.tag_line,
            last_updated = excluded.last_updated
        """,
        (puuid, account["gameName"], account["tagLine"], int(time.time())),
    )

    match_ids = get_match_ids(puuid, count=count)
    cur = conn.cursor()

    for match_id in match_ids:
        # Skip if we already stored this match
        if cur.execute("SELECT 1 FROM matches WHERE match_id = ?", (match_id,)).fetchone():
            continue

        data = get_match_detail(match_id)
        info = data["info"]

        cur.execute(
            """
            INSERT OR IGNORE INTO matches (match_id, game_creation, game_duration, queue_id, game_version)
            VALUES (?, ?, ?, ?, ?)
            """,
            (match_id, info["gameCreation"], info["gameDuration"], info["queueId"], info["gameVersion"]),
        )

        for p in info["participants"]:
            cur.execute(
                """
                INSERT OR IGNORE INTO players (puuid, game_name, tag_line, last_updated)
                VALUES (?, ?, ?, ?)
                """,
                (p["puuid"], p.get("riotIdGameName"), p.get("riotIdTagline"), int(time.time())),
            )
            cur.execute(
                """
                INSERT OR IGNORE INTO match_participants (
                    match_id, puuid, champion_name, team_position,
                    win, kills, deaths, assists, total_damage_dealt,
                    gold_earned, total_minions_killed, vision_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    match_id,
                    p["puuid"],
                    p["championName"],
                    p["teamPosition"],
                    int(p["win"]),
                    p["kills"],
                    p["deaths"],
                    p["assists"],
                    p["totalDamageDealtToChampions"],
                    p["goldEarned"],
                    p["totalMinionsKilled"],
                    p["visionScore"],
                ),
            )

        conn.commit()
        time.sleep(1.3)  # Simple throttle to stay safely under 100 requests / 2 min

if __name__ == "__main__":
    with sqlite3.connect("lol_stats.db") as conn:
        init_db(conn)
        update_player_matches(conn, "Emerald", "sosa", count = 5)