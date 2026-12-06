from flask import (
    Flask, request, redirect, render_template_string,
    session, flash, url_for
)
import sqlite3
from datetime import date
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "plant-care-amc17-secret-key"

DATABASE = "plants.db"


# ================= DATABASE =================

def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def create_tables():
    db = get_db()

    # Users table
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    # Plants table
    db.execute("""
        CREATE TABLE IF NOT EXISTS plants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            plant_type TEXT,
            water_date TEXT,
            fertilizer_date TEXT,
            user_id INTEGER
        )
    """)

    # Migrate older plants database
    plant_columns = [
        row["name"]
        for row in db.execute("PRAGMA table_info(plants)").fetchall()
    ]

    if "user_id" not in plant_columns:
        db.execute("ALTER TABLE plants ADD COLUMN user_id INTEGER")

    # Migrate an older users table if necessary
    user_columns = [
        row["name"]
        for row in db.execute("PRAGMA table_info(users)").fetchall()
    ]

    if "name" not in user_columns:
        db.execute(
            "ALTER TABLE users ADD COLUMN name TEXT DEFAULT 'User'"
        )

    if "username" not in user_columns:
        db.execute("ALTER TABLE users ADD COLUMN username TEXT")

    if "password" not in user_columns:
        db.execute("ALTER TABLE users ADD COLUMN password TEXT")

        if "hashed_password" in user_columns:
            db.execute("""
                UPDATE users
                SET password = hashed_password
                WHERE password IS NULL
            """)

    # Create default AMC account if it does not exist
    default_user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        ("amc17",)
    ).fetchone()

    if default_user is None:
        cursor = db.execute("""
            INSERT INTO users (name, username, password)
            VALUES (?, ?, ?)
        """, (
            "AMC Student",
            "amc17",
            generate_password_hash("amc17")
        ))

        default_user_id = cursor.lastrowid

    else:
        default_user_id = default_user["id"]

    # Assign older plants without an owner to AMC account
    db.execute("""
        UPDATE plants
        SET user_id = ?
        WHERE user_id IS NULL
    """, (default_user_id,))

    db.commit()
    db.close()


create_tables()


# ================= LOGIN PROTECTION =================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)

    return wrapper


# ================= COMMON CSS =================

STYLE = """
<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #edf6ee;
    color: #23452e;
}

header {
    background: linear-gradient(120deg, #104d2b, #2e9955);
    color: white;
    padding: 25px 7%;
}

header h1 {
    margin: 0;
}

.container {
    max-width: 1050px;
    width: 92%;
    margin: 30px auto;
}

.card {
    background: white;
    padding: 25px;
    border-radius: 18px;
    margin-bottom: 22px;
    box-shadow: 0 5px 18px #00000010;
}

.auth-card {
    max-width: 430px;
    margin: 65px auto;
    text-align: center;
    padding: 35px;
}

.logo {
    font-size: 55px;
}

h2 {
    color: #176b3a;
}

input {
    width: 100%;
    padding: 14px;
    margin: 8px 0 17px;
    border: 1px solid #d1e3d4;
    border-radius: 9px;
    font-size: 15px;
}

input:focus {
    outline: 2px solid #54ad70;
}

label {
    display: block;
    text-align: left;
    font-weight: bold;
}

button, .btn {
    display: inline-block;
    background: #238348;
    color: white;
    border: none;
    padding: 13px 20px;
    border-radius: 9px;
    cursor: pointer;
    text-decoration: none;
    font-size: 15px;
}

button:hover, .btn:hover {
    background: #155e32;
}

.full {
    width: 100%;
}

.logout {
    background: white;
    color: #176b3a;
    float: right;
}

.stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 18px;
    margin-bottom: 22px;
}

.stat {
    background: white;
    padding: 22px;
    border-radius: 15px;
    border-bottom: 4px solid #35a45d;
    box-shadow: 0 3px 12px #0000000c;
}

.stat h2 {
    font-size: 30px;
    margin: 8px 0;
}

.plant-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 17px;
}

.plant {
    background: #eff8ef;
    padding: 20px;
    border-radius: 13px;
    border-left: 5px solid #36a45b;
    overflow-wrap: anywhere;
}

.delete {
    background: #d94343;
    margin-top: 10px;
}

.delete:hover {
    background: #a51e1e;
}

.message {
    padding: 13px;
    border-radius: 9px;
    margin-bottom: 15px;
    background: #e4f6e8;
    color: #176b3a;
}

.error {
    background: #ffe5e5;
    color: #b42323;
    padding: 12px;
    border-radius: 9px;
    margin-bottom: 15px;
}

.reminder {
    padding: 13px;
    border-radius: 9px;
    margin: 9px 0;
    background: #fff5d9;
}

footer {
    background: #104d2b;
    color: white;
    text-align: center;
    padding: 22px;
    margin-top: 40px;
}

a {
    color: #238348;
}

@media(max-width: 600px) {
    .auth-card {
        margin: 30px auto;
        padding: 23px;
    }

    header {
        padding: 22px;
    }
}
</style>
"""


# ================= REGISTER PAGE =================

REGISTER_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Plant Care | Register</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
""" + STYLE + """
</head>
<body>

<div class="container">

<div class="card auth-card">

<div class="logo">🌿</div>

<h1 style="color:#176b3a;">Create Account</h1>

<p>Join us and take care of your garden!</p>

{% with messages = get_flashed_messages() %}
    {% for message in messages %}
        <div class="message">{{ message }}</div>
    {% endfor %}
{% endwith %}

{% if error %}
<div class="error">{{ error }}</div>
{% endif %}

<form method="POST" action="{{ url_for('register') }}">

<label>Full Name</label>
<input type="text" name="name"
placeholder="Enter your full name" required>

<label>Username</label>
<input type="text" name="username"
placeholder="Create a username" required>

<label>Password</label>
<input type="password" name="password"
placeholder="Create a password" required>

<label>Confirm Password</label>
<input type="password" name="confirm_password"
placeholder="Confirm your password" required>

<button class="full" type="submit">
Create Account 🌱
</button>

</form>

<p>Already have an account?
<a href="{{ url_for('login') }}">Login here</a>
</p>

</div>
</div>

</body>
</html>
"""


# ================= LOGIN PAGE =================

LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Plant Care | Login</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
""" + STYLE + """
</head>
<body>

<div class="container">

<div class="card auth-card">

<div class="logo">🌱</div>

<h1 style="color:#176b3a;">Plant Care</h1>

<p>Welcome back! Login to your garden.</p>

{% with messages = get_flashed_messages() %}
    {% for message in messages %}
        <div class="message">{{ message }}</div>
    {% endfor %}
{% endwith %}

{% if error %}
<div class="error">{{ error }}</div>
{% endif %}

<form method="POST" action="{{ url_for('login') }}">

<label>Username</label>
<input type="text" name="username"
placeholder="Enter username" required>

<label>Password</label>
<input type="password" name="password"
placeholder="Enter password" required>

<button class="full" type="submit">
Login to Dashboard →
</button>

</form>

<p>New user?
<a href="{{ url_for('register') }}">Register here</a>
</p>

</div>
</div>

</body>
</html>
"""


# ================= DASHBOARD PAGE =================

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Plant Care Dashboard</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
""" + STYLE + """
</head>

<body>

<header>
<a href="{{ url_for('logout') }}" class="btn logout">Logout ↗</a>
<h1>🌿 Plant Care Reminder</h1>
<p>Your personal garden management system</p>
</header>

<main class="container">

<div class="card">
<h2>Welcome, {{ username }}! 🌱</h2>
<p>Keep your plants healthy, green and beautiful.</p>
<p><b>Today's Date:</b> {{ today }}</p>
</div>

{% with messages = get_flashed_messages() %}
    {% for message in messages %}
        <div class="message">{{ message }}</div>
    {% endfor %}
{% endwith %}

<div class="stats">

<div class="stat">
<p>🪴 Total Plants</p>
<h2>{{ plants|length }}</h2>
</div>

<div class="stat">
<p>💧 Watering Due</p>
<h2>{{ water_due }}</h2>
</div>

<div class="stat">
<p>🌾 Fertilizer Due</p>
<h2>{{ fertilizer_due }}</h2>
</div>

</div>

<div class="card">

<h2>➕ Add New Plant</h2>

<form action="{{ url_for('add_plant') }}" method="POST">

<label>Plant Name</label>
<input type="text" name="name"
placeholder="Example: Money Plant" required>

<label>Plant Type</label>
<input type="text" name="plant_type"
placeholder="Indoor / Outdoor">

<label>Next Watering Date</label>
<input type="date" name="water_date" required>

<label>Next Fertilizer Date</label>
<input type="date" name="fertilizer_date" required>

<button type="submit">Add Plant 🌱</button>

</form>
</div>

<div class="card">

<h2>🪴 My Plants ({{ plants|length }})</h2>

<div class="plant-grid">

{% for plant in plants %}

<div class="plant">

<h3>🌿 {{ plant.name }}</h3>

<p><b>Plant Type:</b>
{{ plant.plant_type or "Not specified" }}</p>

<p>💧 <b>Watering:</b><br>
{{ plant.water_date }}</p>

<p>🌾 <b>Fertilizer:</b><br>
{{ plant.fertilizer_date }}</p>

<form action="{{ url_for('delete_plant', plant_id=plant.id) }}"
method="POST"
onsubmit="return confirm('Delete this plant?')">

<button class="delete" type="submit">
Delete Plant 🗑
</button>

</form>

</div>

{% else %}

<p>No plants added yet. Add your first plant! 🌱</p>

{% endfor %}

</div>
</div>

<div class="card">

<h2>🔔 Today's Reminders</h2>

<div id="reminder-list">Checking reminders...</div>

</div>

</main>

<footer>
<p>Made with 💚 for a greener world.</p>
<p>Plant Care Reminder System | AMC Engineering College</p>
</footer>

<script>
function checkReminders() {

    const list = document.getElementById("reminder-list");
    const plants = document.querySelectorAll(".plant");

    list.innerHTML = "";
    let found = false;

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    plants.forEach(plant => {

        const name = plant.querySelector("h3").textContent;

        const dates = [
            {
                label: "Watering",
                value: plant.dataset.water
            },
            {
                label: "Fertilizer",
                value: plant.dataset.fertilizer
            }
        ];

        dates.forEach(task => {

            if (!task.value) return;

            const due = new Date(task.value + "T00:00:00");

            const difference = Math.round(
                (due - today) / 86400000
            );

            if (difference <= 0 || difference <= 2) {

                found = true;

                const div = document.createElement("div");
                div.className = "reminder";

                if (difference < 0) {
                    div.textContent =
                        "⚠️ " + name + ": " + task.label + " overdue!";
                } else if (difference === 0) {
                    div.textContent =
                        "🔔 " + name + ": " + task.label + " due today!";
                } else {
                    div.textContent =
                        "🌱 " + name + ": " + task.label +
                        " due in " + difference + " day(s).";
                }

                list.appendChild(div);
            }
        });
    });

    if (!found) {
        list.textContent =
            "No upcoming reminders. Your garden is happy! 🌿";
    }
}

checkReminders();
</script>

</body>
</html>
"""


# ================= REGISTER ROUTE =================

@app.route("/register", methods=["GET", "POST"])
def register():

    if "user_id" in session:
        return redirect(url_for("home"))

    error = None

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not username or not password:
            error = "Please fill all required fields."

        elif len(username) < 3:
            error = "Username must contain at least 3 characters."

        elif len(password) < 4:
            error = "Password must contain at least 4 characters."

        elif password != confirm_password:
            error = "Passwords do not match."

        else:
            db = get_db()

            try:
                existing = db.execute(
                    "SELECT id FROM users WHERE username = ?",
                    (username,)
                ).fetchone()

                if existing:
                    error = "Username already exists. Choose another one."

                else:
                    hashed_password = generate_password_hash(password)

                    db.execute("""
                        INSERT INTO users (name, username, password)
                        VALUES (?, ?, ?)
                    """, (name, username, hashed_password))

                    db.commit()
                    db.close()

                    flash("Account created successfully! Please login.")
                    return redirect(url_for("login"))

            except sqlite3.IntegrityError:
                db.rollback()
                error = "This username is already registered."

            except sqlite3.Error as e:
                db.rollback()
                error = "Database error: " + str(e)

            finally:
                db.close()

    return render_template_string(
        REGISTER_HTML,
        error=error
    )


# ================= LOGIN ROUTE =================

@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("home"))

    error = None

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        db.close()

        if user and user["password"] and check_password_hash(
            user["password"], password
        ):

            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]

            return redirect(url_for("home"))

        error = "Invalid username or password."

    return render_template_string(
        LOGIN_HTML,
        error=error
    )


# ================= HOME / DASHBOARD =================

@app.route("/")
@app.route("/dashboard")
@login_required
def home():

    db = get_db()

    plants = db.execute("""
        SELECT * FROM plants
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    today = date.today().isoformat()

    water_due = sum(
        1 for p in plants
        if p["water_date"] and p["water_date"] <= today
    )

    fertilizer_due = sum(
        1 for p in plants
        if p["fertilizer_date"] and p["fertilizer_date"] <= today
    )

    db.close()

    return render_template_string(
        DASHBOARD_HTML,
        plants=plants,
        username=session["username"],
        today=today,
        water_due=water_due,
        fertilizer_due=fertilizer_due
    )


# ================= ADD PLANT =================

@app.route("/add", methods=["POST"])
@login_required
def add_plant():

    name = request.form.get("name", "").strip()
    plant_type = request.form.get("plant_type", "").strip()
    water_date = request.form.get("water_date", "")
    fertilizer_date = request.form.get("fertilizer_date", "")

    if not name or not water_date or not fertilizer_date:
        flash("Please fill all required fields.")
        return redirect(url_for("home"))

    try:
        date.fromisoformat(water_date)
        date.fromisoformat(fertilizer_date)
    except ValueError:
        flash("Please enter valid dates.")
        return redirect(url_for("home"))

    db = get_db()

    db.execute("""
        INSERT INTO plants
        (name, plant_type, water_date, fertilizer_date, user_id)
        VALUES (?, ?, ?, ?, ?)
    """, (
        name,
        plant_type,
        water_date,
        fertilizer_date,
        session["user_id"]
    ))

    db.commit()
    db.close()

    flash("Plant added successfully! 🌱")

    return redirect(url_for("home"))


# ================= DELETE PLANT =================

@app.route("/delete/<int:plant_id>", methods=["POST"])
@login_required
def delete_plant(plant_id):

    db = get_db()

    db.execute("""
        DELETE FROM plants
        WHERE id = ? AND user_id = ?
    """, (plant_id, session["user_id"]))

    db.commit()
    db.close()

    flash("Plant deleted successfully.")

    return redirect(url_for("home"))


# ================= LOGOUT =================

@app.route("/logout")
@login_required
def logout():

    session.clear()
    return redirect(url_for("login"))


# ================= RUN APPLICATION =================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False
    )
