import os
import json
import random
import secrets
import sqlite3
import string
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template, request
from flask_socketio import SocketIO, join_room

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "breakroom_blitz.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

QUESTIONS = [
    {"q": "Which planet is known as the Red Planet?", "options": ["Venus", "Mars", "Jupiter", "Mercury"], "answer": 1},
    {"q": "What does CPU stand for?", "options": ["Central Processing Unit", "Computer Personal Unit", "Core Program Utility", "Central Power User"], "answer": 0},
    {"q": "Which language is primarily used to style web pages?", "options": ["Python", "HTML", "CSS", "SQL"], "answer": 2},
    {"q": "How many bits are in a byte?", "options": ["4", "8", "16", "32"], "answer": 1},
    {"q": "Which one is a version control system?", "options": ["Docker", "Git", "Flask", "SQLite"], "answer": 1},
    {"q": "What is the capital of Japan?", "options": ["Seoul", "Beijing", "Bangkok", "Tokyo"], "answer": 3},
    {"q": "Which data structure follows FIFO?", "options": ["Stack", "Queue", "Tree", "Graph"], "answer": 1},
    {"q": "What is the result of 9 × 7?", "options": ["56", "63", "72", "79"], "answer": 1},
    {"q": "Which company created Python?", "options": ["Microsoft", "Google", "Python Software Foundation community", "Apple"], "answer": 2},
    {"q": "Which SQL command retrieves data?", "options": ["GET", "SELECT", "PULL", "OPEN"], "answer": 1},
    {"q": "What does URL stand for?", "options": ["Uniform Resource Locator", "Universal Record Link", "User Routing Language", "Unified Reference List"], "answer": 0},
    {"q": "Which one is not a programming language?", "options": ["Java", "Ruby", "HTTP", "Go"], "answer": 2},
]

def db():
    conn = sqlite3.connect(DATABASE, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            host_token TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'lobby',
            round_index INTEGER NOT NULL DEFAULT -1,
            questions TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
            nickname TEXT NOT NULL,
            player_token TEXT NOT NULL,
            score INTEGER NOT NULL DEFAULT 0,
            joined_at TEXT NOT NULL,
            UNIQUE(room_id, nickname),
            UNIQUE(player_token)
        );
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
            player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
            round_index INTEGER NOT NULL,
            choice INTEGER NOT NULL,
            correct INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(player_id, round_index)
        );
        """)

def now():
    return datetime.now(timezone.utc).isoformat()

def get_room(conn, code):
    return conn.execute("SELECT * FROM rooms WHERE code = ?", (code.upper(),)).fetchone()

def public_state(conn, room):
    players = conn.execute(
        "SELECT id, nickname, score FROM players WHERE room_id = ? ORDER BY score DESC, joined_at ASC",
        (room["id"],)
    ).fetchall()
    answers = []
    if room["round_index"] >= 0:
        answers = conn.execute(
            "SELECT player_id FROM answers WHERE room_id = ? AND round_index = ?",
            (room["id"], room["round_index"])
        ).fetchall()
    question_set = json.loads(room["questions"])
    current = None
    reveal = False
    if room["round_index"] >= 0 and room["round_index"] < len(question_set):
        current = question_set[room["round_index"]]
        total_players = len(players)
        reveal = len(answers) >= total_players and total_players > 0
    return {
        "code": room["code"],
        "status": room["status"],
        "round_index": room["round_index"],
        "total_rounds": len(question_set),
        "players": [dict(p) for p in players],
        "answered_count": len(answers),
        "question": current if reveal or room["status"] == "finished" else (
            {k: v for k, v in current.items() if k != "answer"} if current else None
        ),
        "reveal": reveal or room["status"] == "finished",
        "correct_answer": current["answer"] if current and (reveal or room["status"] == "finished") else None,
    }

def emit_state(code):
    with db() as conn:
        room = get_room(conn, code)
        if room:
            state = public_state(conn, room)
    socketio.emit("game_update", state, to=code)

@app.route("/")
def home():
    return render_template("index.html")

@app.get("/health")
def health():
    return jsonify({"ok": True})

@app.post("/api/rooms")
def create_room():
    host_name = (request.json or {}).get("nickname", "Host").strip()[:18] or "Host"
    with db() as conn:
        for _ in range(20):
            code = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
            if not get_room(conn, code):
                break
        host_token = secrets.token_urlsafe(24)
        selected = random.sample(QUESTIONS, 5)
        conn.execute(
            "INSERT INTO rooms(code, host_token, status, round_index, questions, created_at) VALUES (?, ?, 'lobby', -1, ?, ?)",
            (code, host_token, json.dumps(selected), now())
        )
        room = get_room(conn, code)
        player_token = secrets.token_urlsafe(24)
        conn.execute(
            "INSERT INTO players(room_id, nickname, player_token, joined_at) VALUES (?, ?, ?, ?)",
            (room["id"], host_name, player_token, now())
        )
        state = public_state(conn, get_room(conn, code))
    return jsonify({"code": code, "host_token": host_token, "player_token": player_token, "state": state})

@app.post("/api/rooms/<code>/join")
def join_game(code):
    nickname = (request.json or {}).get("nickname", "").strip()[:18]
    if not nickname:
        return jsonify({"error": "Enter a nickname."}), 400
    with db() as conn:
        room = get_room(conn, code)
        if not room:
            return jsonify({"error": "Room not found. Check the code."}), 404
        if room["status"] != "lobby":
            return jsonify({"error": "This game has already started."}), 409
        count = conn.execute("SELECT COUNT(*) AS n FROM players WHERE room_id = ?", (room["id"],)).fetchone()["n"]
        if count >= 80:
            return jsonify({"error": "This room is full (80 players maximum)."}), 409
        token = secrets.token_urlsafe(24)
        try:
            conn.execute(
                "INSERT INTO players(room_id, nickname, player_token, joined_at) VALUES (?, ?, ?, ?)",
                (room["id"], nickname, token, now())
            )
        except sqlite3.IntegrityError:
            return jsonify({"error": "That nickname is already taken in this room."}), 409
        state = public_state(conn, get_room(conn, code))
    socketio.emit("game_update", state, to=code.upper())
    return jsonify({"player_token": token, "state": state})

@app.get("/api/rooms/<code>")
def room_state(code):
    with db() as conn:
        room = get_room(conn, code)
        if not room:
            return jsonify({"error": "Room not found."}), 404
        return jsonify(public_state(conn, room))

@app.post("/api/rooms/<code>/start")
def start_game(code):
    data = request.json or {}
    with db() as conn:
        room = get_room(conn, code)
        if not room:
            return jsonify({"error": "Room not found."}), 404
        if data.get("host_token") != room["host_token"]:
            return jsonify({"error": "Only the host can start the game."}), 403
        if room["status"] != "lobby":
            return jsonify({"error": "The game has already started."}), 409
        conn.execute("UPDATE rooms SET status = 'playing', round_index = 0 WHERE id = ?", (room["id"],))
    emit_state(code.upper())
    return jsonify({"ok": True})

@app.post("/api/rooms/<code>/next")
def next_round(code):
    data = request.json or {}
    with db() as conn:
        room = get_room(conn, code)
        if not room:
            return jsonify({"error": "Room not found."}), 404
        if data.get("host_token") != room["host_token"]:
            return jsonify({"error": "Only the host can move to the next round."}), 403
        question_count = len(json.loads(room["questions"]))
        if room["round_index"] + 1 >= question_count:
            conn.execute("UPDATE rooms SET status = 'finished' WHERE id = ?", (room["id"],))
        else:
            conn.execute("UPDATE rooms SET round_index = round_index + 1 WHERE id = ?", (room["id"],))
    emit_state(code.upper())
    return jsonify({"ok": True})

@app.post("/api/rooms/<code>/answer")
def submit_answer(code):
    data = request.json or {}
    token = data.get("player_token", "")
    try:
        choice = int(data.get("choice"))
    except (TypeError, ValueError):
        return jsonify({"error": "Choose an answer."}), 400
    with db() as conn:
        room = get_room(conn, code)
        if not room or room["status"] != "playing":
            return jsonify({"error": "This round is not accepting answers."}), 409
        player = conn.execute(
            "SELECT * FROM players WHERE room_id = ? AND player_token = ?", (room["id"], token)
        ).fetchone()
        if not player:
            return jsonify({"error": "Player session not found. Rejoin the room."}), 403
        question = json.loads(room["questions"])[room["round_index"]]
        if choice < 0 or choice >= len(question["options"]):
            return jsonify({"error": "Invalid answer."}), 400
        try:
            conn.execute(
                "INSERT INTO answers(room_id, player_id, round_index, choice, correct, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (room["id"], player["id"], room["round_index"], choice, int(choice == question["answer"]), now())
            )
            if choice == question["answer"]:
                conn.execute("UPDATE players SET score = score + 100 WHERE id = ?", (player["id"],))
        except sqlite3.IntegrityError:
            return jsonify({"error": "You have already answered this round."}), 409
    emit_state(code.upper())
    return jsonify({"ok": True})

@socketio.on("join_room")
def on_join(data):
    code = (data or {}).get("code", "").upper()
    if code:
        join_room(code)

init_db()

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
