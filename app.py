import os, sqlite3, uuid
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

BASE=os.path.dirname(os.path.abspath(__file__))
DB=os.path.join(BASE,"smart_city.db")
app=Flask(__name__)
app.secret_key=os.environ.get("SECRET_KEY","local-dev-change-this")
def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init_db():
    with connect() as c:
        c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT DEFAULT 'citizen')")
        c.execute("""CREATE TABLE IF NOT EXISTS complaints(id INTEGER PRIMARY KEY,ticket TEXT UNIQUE,user_id INTEGER,category TEXT,description TEXT,location TEXT,status TEXT DEFAULT 'Pending',created TEXT)""")
        if not c.execute("SELECT id FROM users WHERE email='admin@smartcity.local'").fetchone():
            c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",("Demo Admin","admin@smartcity.local",generate_password_hash("Admin@123"),"admin"))
def logged(fn):
    @wraps(fn)
    def w(*a,**k):
        if not session.get("uid"): return redirect(url_for("citizen_login"))
        return fn(*a,**k)
    return w
def admin(fn):
    @wraps(fn)
    def w(*a,**k):
        if session.get("role")!="admin": return redirect(url_for("admin_login"))
        return fn(*a,**k)
    return w
def classify(s):
    s=s.lower()
    rules={"Road / Pothole":["pothole","road","crack"],"Garbage":["garbage","waste","trash"],"Water Leakage":["leak","pipe burst"],"Streetlight":["streetlight","street light","lamp"],"Drainage":["drain","sewage"]}
    return next((cat for cat,words in rules.items() if any(x in s for x in words)),"Other")
@app.route("/")
def home(): return render_template("home.html")
@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        try:
            with connect() as c: c.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",(request.form["name"],request.form["email"].lower(),generate_password_hash(request.form["password"])))
            flash("Account created. Please log in."); return redirect(url_for("citizen_login"))
        except sqlite3.IntegrityError: flash("Email already registered.")
    return render_template("register.html")
@app.route("/login", methods=["GET", "POST"])
@app.route("/citizen/login", methods=["GET", "POST"])
def citizen_login():
    return role_login("citizen")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    return role_login("admin")

def role_login(role):
    if request.method == "POST":
        with connect() as c:
            u = c.execute("SELECT * FROM users WHERE email=? AND role=?", (request.form["email"].strip().lower(), role)).fetchone()
        if u and check_password_hash(u["password"], request.form["password"]):
            session.clear()
            session.update(uid=u["id"], name=u["name"], role=u["role"])
            return redirect(url_for("admin_page" if role == "admin" else "dashboard"))
        flash("Invalid credentials for this portal.")
    return render_template("login.html", role=role)
@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("home"))
@app.route("/report",methods=["GET","POST"])
@logged
def report():
    if session.get("role") != "citizen": return redirect(url_for("admin_page"))
    if request.method=="POST":
        desc=request.form["description"].strip(); loc=request.form["location"].strip()
        if len(desc)<8 or not loc: flash("Please enter a clear description and location."); return render_template("report.html")
        ticket="SC-"+uuid.uuid4().hex[:8].upper()
        with connect() as c: c.execute("INSERT INTO complaints(ticket,user_id,category,description,location,created) VALUES(?,?,?,?,?,?)",(ticket,session["uid"],classify(desc),desc,loc,datetime.now().strftime("%Y-%m-%d %H:%M")))
        flash("Report saved. Ticket: "+ticket); return redirect(url_for("dashboard"))
    return render_template("report.html")
@app.route("/dashboard")
@logged
def dashboard():
    if session.get("role") != "citizen": return redirect(url_for("admin_page"))
    with connect() as c: rows=c.execute("SELECT * FROM complaints WHERE user_id=? ORDER BY id DESC",(session["uid"],)).fetchall()
    return render_template("dashboard.html",rows=rows)
@app.route("/admin")
@logged
@admin
def admin_page():
    with connect() as c: rows=c.execute("SELECT complaints.*,users.name AS citizen FROM complaints JOIN users ON users.id=complaints.user_id ORDER BY complaints.id DESC").fetchall()
    return render_template("admin.html",rows=rows)
@app.route("/update/<int:i>",methods=["POST"])
@logged
@admin
def update(i):
    st=request.form["status"]
    if st in ["Pending","In Progress","Resolved"]:
        with connect() as c: c.execute("UPDATE complaints SET status=? WHERE id=?",(st,i))
    return redirect(url_for("admin_page"))
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)
