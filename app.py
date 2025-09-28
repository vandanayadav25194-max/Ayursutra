from flask import Flask, render_template, request, redirect, url_for, flash, session
from datetime import datetime
import sqlite3
import logging
from functools import wraps
import random

app = Flask(__name__)
app.secret_key = "your_secret_key_here"

# ---------------- Logging Setup ---------------- #
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ---------------- Database ---------------- #
def connect_db():
    conn = sqlite3.connect("ayursutra.db")
    cursor = conn.cursor()
    return conn, cursor

def init_db():
    try:
        conn, cursor = connect_db()
        # Patients table
        cursor.execute("""CREATE TABLE IF NOT EXISTS patients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    email TEXT,
                    username TEXT UNIQUE,
                    password TEXT,
                    role TEXT,
                    therapy TEXT,
                    date TEXT,
                    notes TEXT
                )""")
        # Doctors table
        cursor.execute("""CREATE TABLE IF NOT EXISTS doctors (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            username TEXT UNIQUE,
                            password TEXT,
                            class_code TEXT
                        )""")
        # Admins table
        cursor.execute("""CREATE TABLE IF NOT EXISTS admins (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            username TEXT UNIQUE,
                            password TEXT
                        )""")
        conn.commit()
        logging.info("Database initialized successfully")
    except sqlite3.OperationalError as e:
        logging.error(f"Database initialization error: {e}")
    finally:
        conn.close()

# Run DB init
init_db()

# ---------------- Utility ---------------- #
def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'user' in session or 'admin' in session:
            return func(*args, **kwargs)
        else:
            flash('You need to log in first.', 'warning')
            return redirect(url_for('login'))
    return wrapper

# ---------------- Admin ---------------- #
ADMIN_SECRET_KEY = "EDUNEXUS2024"

# ---------------- Admin Routes ---------------- #
@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if not username or not password:
            flash("Please enter username and password.", "warning")
            return redirect(url_for('admin_login'))

        conn, cursor = connect_db()
        cursor.execute("SELECT username, password FROM admins WHERE username = ?", (username,))
        admin = cursor.fetchone()
        conn.close()

        if admin and admin[1] == password:
            session['admin'] = {"username": username, "role": "admin"}
            flash('Admin Login Successful!', 'success')
            return redirect(url_for('patient_dashboard'))
        else:
            flash('Invalid Admin Credentials!', 'danger')
            return redirect(url_for('admin_login'))

    return render_template('admin_login.html')

@app.route('/admin-dashboard')
@login_required
def admin_dashboard():
    if 'admin' in session and session['admin']['role'] == 'admin':
        return render_template('admin_login.html')
    flash("Access denied!")
    return redirect(url_for('admin_login'))

# ---------------- Login Route ---------------- #
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # IMPORTANT: read by NAME, not ID.
        username = (request.form.get('username') or "").strip()
        password = (request.form.get('password') or "").strip()
        role = (request.form.get('role') or "").strip().lower()  # "doctor" or "patient" from hidden input

        if not username or not password:
            flash("Please fill in username and password.", "warning")
            return redirect(url_for('login'))

        conn, cursor = connect_db()

        # If role is specified by the form, check that table first
        if role == "doctor":
            cursor.execute("SELECT username, password FROM doctors WHERE username = ?", (username,))
            doctor = cursor.fetchone()
            conn.close()
            if doctor and doctor[1] == password:
                session["user"] = {"username": username, "role": "doctor"}
                flash("Doctor login successful!", "success")
                return redirect(url_for('doctor_dashboard'))
            else:
                flash("Invalid doctor credentials.", "error")
                return redirect(url_for('login'))

        elif role == "patient":
            cursor.execute("SELECT username, password FROM patients WHERE username = ?", (username,))
            patient = cursor.fetchone()
            conn.close()
            if patient and patient[1] == password:
                session["user"] = {"username": username, "role": "patient"}
                flash("Patient login successful!", "success")
                return redirect(url_for('patient_dashboard'))
            else:
                flash("Invalid patient credentials.", "error")
                return redirect(url_for('login'))

        # Fallback: no role provided — try doctor -> patient -> admin (doctor priority)
        cursor.execute("SELECT username, password FROM doctors WHERE username = ?", (username,))
        doctor = cursor.fetchone()
        cursor.execute("SELECT username, password FROM patients WHERE username = ?", (username,))
        patient = cursor.fetchone()
        cursor.execute("SELECT username, password FROM admins WHERE username = ?", (username,))
        admin = cursor.fetchone()
        conn.close()

        # Doctor first
        if doctor:
            if doctor[1] == password:
                session["user"] = {"username": username, "role": "doctor"}
                flash("Doctor login successful!", "success")
                return redirect(url_for('doctor_dashboard'))
            else:
                flash("Incorrect password for doctor account.", "error")
                return redirect(url_for('login'))

        # Then patient
        if patient:
            if patient[1] == password:
                session["user"] = {"username": username, "role": "patient"}
                flash("Patient login successful!", "success")
                return redirect(url_for('patient_dashboard'))
            else:
                flash("Incorrect password for patient account.", "error")
                return redirect(url_for('login'))

        # Finally admin
        if admin:
            if admin[1] == password:
                session["admin"] = {"username": username, "role": "admin"}
                flash("Admin login successful!", "success")
                return redirect(url_for('admin_dashboard'))
            else:
                flash("Incorrect password for admin account.", "error")
                return redirect(url_for('login'))

        flash("Username not found.", "error")
        return redirect(url_for('login'))

    return render_template('login/login.html')

# ---------------- Signup ---------------- #
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    error_message = None

    if request.method == 'POST':
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        admin_secret = request.form.get('admin_secret', '').strip()
        class_code = request.form.get('class_code', None)

        conn, cursor = connect_db()
        if role == "doctor":
            cursor.execute("SELECT 1 FROM doctors WHERE username = ?", (username,))
        elif role == "admin":
            cursor.execute("SELECT 1 FROM admins WHERE username = ?", (username,))
        else:  # patient
            cursor.execute("SELECT 1 FROM patients WHERE username = ?", (username,))
        user_exists = cursor.fetchone()

        if user_exists:
            error_message = "Username already exists! Choose another."
        else:
            if role == "admin":
                if admin_secret != ADMIN_SECRET_KEY:
                    error_message = "Invalid Admin Secret Key!"
                else:
                    cursor.execute("INSERT INTO admins (username, password) VALUES (?, ?)", (username, password))
                    conn.commit()
                    conn.close()
                    flash("Admin registered successfully! Now login.", "success")
                    return redirect(url_for('admin_login'))

            elif role == "doctor":
                if not class_code:
                    error_message = "Doctors must enter a valid class code!"
                else:
                    cursor.execute("INSERT INTO doctors (username, password, class_code) VALUES (?, ?, ?)",
                                   (username, password, class_code))
                    conn.commit()
                    conn.close()
                    # Auto-login doctor and go to doctor dashboard
                    session["user"] = {"username": username, "role": "doctor"}
                    flash("Doctor registered and logged in successfully!", "success")
                    return redirect(url_for('doctor_dashboard'))

            else:  # patient
                cursor.execute("INSERT INTO patients (email, username, password, role) VALUES (?, ?, ?, ?)",
                               (email, username, password, role))
                conn.commit()
                conn.close()
                # Auto-login patient and go to patient dashboard
                session["user"] = {"username": username, "role": "patient"}
                flash("Patient registered and logged in successfully!", "success")
                return redirect(url_for('patient_dashboard'))

        conn.close()

    return render_template('signup.html', error_message=error_message)

# ---------------- Logout ---------------- #
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "success")
    return redirect(url_for('login'))

# ---------------- Home ---------------- #
@app.route('/')
def home():
    print("Rendering index.html")
    return render_template('index.html')

# ---------------- Patient Dashboard ---------------- #
@app.route('/patient-dashboard')
@login_required
def patient_dashboard():
    if 'user' in session and session['user']['role'] == 'patient':
        return render_template('patient_dashboard.html', username=session['user']['username'])
    flash("Access denied!")
    return redirect(url_for('login'))

# ---------------- Doctor Dashboard ---------------- #
@app.route('/doctor-dashboard')
@login_required
def doctor_dashboard():
    if 'user' in session and session['user']['role'] == 'doctor':
        return render_template('doctor_dashboard.html', username=session['user']['username'])
    flash("Access denied!")
    return redirect(url_for('login'))

# ---------------- Other Routes (unchanged) ---------------- #
@app.route("/dashboard")
@login_required
def dashboard():
    conn = sqlite3.connect("ayursutra.db")
    c = conn.cursor()

    c.execute("SELECT * FROM patients")
    patients = c.fetchall()

    c.execute("SELECT COUNT(*) FROM patients")
    total_patients = c.fetchone()[0]

    today_str = datetime.now().strftime("%m/%d/%Y")
    c.execute("SELECT COUNT(*) FROM patients WHERE date = ?", (today_str,))
    today_therapies = c.fetchone()[0]

    c.execute("SELECT therapy, COUNT(*) FROM patients GROUP BY therapy ORDER BY COUNT(*) DESC LIMIT 1")
    row = c.fetchone()
    common_therapy = row[0] if row else "N/A"

    c.execute("SELECT therapy, COUNT(*) FROM patients GROUP BY therapy")
    therapy_data = c.fetchall()
    therapy_labels = [row[0] for row in therapy_data]
    therapy_counts = [row[1] for row in therapy_data]

    conn.close()

    analytics = {
        "total_patients": total_patients,
        "today_therapies": today_therapies,
        "common_therapy": common_therapy,
        "therapy_labels": therapy_labels,
        "therapy_counts": therapy_counts
    }

    return render_template("dashboard.html", patients=patients, analytics=analytics)

@app.route('/add_patient', methods=['POST'])
def add_patient():
    name = request.form['name']
    therapy = request.form['therapy']
    date = request.form['date']
    notes = request.form['notes']

    conn = sqlite3.connect("ayursutra.db")
    c = conn.cursor()
    c.execute("INSERT INTO patients (name, therapy, date, notes) VALUES (?, ?, ?, ?)",
              (name, therapy, date, notes))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/dosha_checker', methods=['GET', 'POST'])
def dosha_checker():
    dosha = None
    if request.method == 'POST':
        answers = request.form.getlist("q")
        score = sum(int(a) for a in answers)
        if score < 10:
            dosha = "Vata"
        elif score < 20:
            dosha = "Pitta"
        else:
            dosha = "Kapha"
    return render_template("dosha_checker.html", dosha_result=dosha, show_navbar=False)



@app.route('/telemedicine')
def telemedicine():
    return render_template("telemedicine.html")

@app.route('/wearables')
def wearables():
    data = {"heart_rate": random.randint(60, 100), "stress": random.choice(["Low", "Medium", "High"])}
    return render_template("wearables.html", data=data)

@app.route('/doctor_scheduling')
def doctor_scheduling():
    return render_template("doctor_scheduling.html")

@app.route('/patient_scheduling')
def patient_scheduling():
    return render_template("patient_scheduling.html")

@app.route('/patient_management')
def patient_management():
    return render_template("patient_management.html")

@app.route('/therapy')
def therapy():
    return render_template("therapy.html")

@app.route('/contact')
def contact():
    return render_template("contact.html")

if __name__ == "__main__":
    app.run(debug=True)
