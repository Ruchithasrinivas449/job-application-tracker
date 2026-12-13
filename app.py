import sqlite3
from datetime import date
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

DATABASE = Path(__file__).with_name("jobs.db")
STATUSES = ["Saved", "Applied", "Interview", "Offer", "Rejected"]


def connect_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with connect_db() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                location TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL,
                job_url TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                applied_date TEXT NOT NULL
            )
        """)


@app.get("/")
def index():
    status_filter = request.args.get("status", "")
    search = request.args.get("search", "").strip()

    query = "SELECT * FROM applications WHERE 1=1"
    parameters = []

    if status_filter in STATUSES:
        query += " AND status = ?"
        parameters.append(status_filter)

    if search:
        query += " AND (company LIKE ? OR role LIKE ? OR location LIKE ?)"
        term = f"%{search}%"
        parameters.extend([term, term, term])

    query += " ORDER BY applied_date DESC, id DESC"

    with connect_db() as connection:
        applications = connection.execute(query, parameters).fetchall()
        totals = connection.execute("""
            SELECT status, COUNT(*) AS count
            FROM applications
            GROUP BY status
        """).fetchall()

    counts = {status: 0 for status in STATUSES}
    for row in totals:
        counts[row["status"]] = row["count"]

    return render_template(
        "index.html",
        applications=applications,
        statuses=STATUSES,
        counts=counts,
        status_filter=status_filter,
        search=search,
        today=date.today().isoformat(),
    )


@app.post("/applications")
def add_application():
    company = request.form.get("company", "").strip()
    role = request.form.get("role", "").strip()
    location = request.form.get("location", "").strip()
    status = request.form.get("status", "Saved")
    job_url = request.form.get("job_url", "").strip()
    notes = request.form.get("notes", "").strip()
    applied_date = request.form.get("applied_date", "")

    if not company or not role:
        flash("Company and role are required.", "error")
        return redirect(url_for("index"))

    if status not in STATUSES:
        status = "Saved"

    try:
        date.fromisoformat(applied_date)
    except ValueError:
        flash("Enter a valid date.", "error")
        return redirect(url_for("index"))

    with connect_db() as connection:
        connection.execute("""
            INSERT INTO applications
            (company, role, location, status, job_url, notes, applied_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (company, role, location, status, job_url, notes, applied_date))

    flash("Application added.", "success")
    return redirect(url_for("index"))


@app.post("/applications/<int:application_id>/status")
def update_status(application_id):
    status = request.form.get("status", "")

    if status not in STATUSES:
        flash("Choose a valid status.", "error")
        return redirect(url_for("index"))

    with connect_db() as connection:
        connection.execute(
            "UPDATE applications SET status = ? WHERE id = ?",
            (status, application_id),
        )

    flash("Application status updated.", "success")
    return redirect(url_for("index"))


@app.post("/applications/<int:application_id>/delete")
def delete_application(application_id):
    with connect_db() as connection:
        connection.execute(
            "DELETE FROM applications WHERE id = ?",
            (application_id,),
        )

    flash("Application deleted.", "success")
    return redirect(url_for("index"))


initialize_database()

if __name__ == "__main__":
    app.run(debug=True)