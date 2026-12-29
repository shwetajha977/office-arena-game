# Office Arena

**Where Teams Compete, Connect & Conquer!**

Office Arena is a mobile-friendly multiplayer office quiz game designed to bring teams together through fun and friendly competition. A host creates a game room, shares a six-character room code, and teammates join instantly from their phones or computers.

## 🚀 Live Demo

**Play Office Arena:** https://office-arena-game.onrender.com

The application is hosted on Render. Anyone with the public deployment link can access the game.

## ✨ Features

- Create a multiplayer game room with a unique six-character code.
- Join games using a room code and nickname.
- Host and player roles.
- Supports up to 80 players per room.
- Five randomly selected quiz rounds.
- 100 points for every correct answer.
- Real-time multiplayer updates using Flask-SocketIO.
- Live player leaderboard.
- Final scores and rankings.
- SQLite database for storing game information.
- Responsive interface for mobile phones and desktops.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Flask | Web application and APIs |
| Flask-SocketIO | Real-time multiplayer communication |
| SQLite | Database |
| HTML5 | Frontend structure |
| CSS3 | Responsive styling |
| JavaScript | Frontend interactions |
| Render | Cloud deployment |

## 💻 Run Locally on Windows

### Prerequisites
- Python 3.10 or newer
- Visual Studio Code
- Git (optional)

### Installation

1. Clone the repository:

```bash
git clone https://github.com/shwetajha977/office-arena-game.git
```

2. Open the project folder:

```bash
cd office-arena-game
```

3. Create a virtual environment:

```powershell
py -m venv .venv
```

4. Activate the virtual environment:

```powershell
.venv\Scripts\activate
```

5. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

6. Run the application:

```bash
python app.py
```

7. Open your browser:

```text
http://127.0.0.1:5000
```

### Play from a Mobile Phone

To access the game from another device connected to the same Wi-Fi:

1. Run `ipconfig` on your laptop.
2. Find your IPv4 address.
3. Open `http://YOUR-LAPTOP-IP:5000` on your phone.
4. Join using the room code.

## ☁️ Deployment on Render

Office Arena is configured for deployment on Render using `render.yaml`.

Deployment configuration:
- Build command: `pip install -r requirements.txt`
- Start command: Gunicorn with Flask-SocketIO support.
- Hosting platform: Render.

**Live application:** [ADD YOUR RENDER URL HERE]

For persistent game data in production, PostgreSQL is recommended instead of a temporary SQLite filesystem.

## 📁 Project Structure

```text
office-arena-game/
│
├── app.py
├── requirements.txt
├── Procfile
├── render.yaml
├── README.md
│
├── templates/
│   └── index.html
│
└── static/
    ├── style.css
    └── game.js
```

## 👩‍💻 Developer

**Shweta Jha**

AI & Software Developer

- Email: shwetajha977@gmail.com
- Phone: +91 8810637251
- GitHub: https://github.com/shwetajha977
- Linkedin: www.linkedin.com/in/shwetajha21/ 

---

*Built with Python and Flask to make workplace interactions more engaging, collaborative, and fun.*