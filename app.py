import os
from datetime import datetime
from flask import Flask, redirect, render_template, request, url_for
import sqlite3

app = Flask(__name__)
app.config["DATABASE_URL"] = os.environ.get("DATABASE_URL", "production.db")
app.config["TEMPLATES_AUTO_RELOAD"] = True


def get_db():
    conn = sqlite3.connect(app.config["DATABASE_URL"])
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS production_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_date TEXT NOT NULL,
            day_shift REAL NOT NULL,
            night_shift REAL NOT NULL,
            total_daily REAL NOT NULL,
            total_monthly REAL NOT NULL,
            month TEXT NOT NULL,
            year INTEGER NOT NULL,
            observations TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            user_name TEXT
        )
        """
    )
    conn.commit()
    conn.close()


init_db()


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if request.method == "POST":
        now = datetime.now()
        day_shift = float(request.form.get("day_shift", 0))
        night_shift = float(request.form.get("night_shift", 0))
        total_daily = day_shift + night_shift
        month = now.strftime("%B")
        year = now.year
        record_date = now.strftime("%Y-%m-%d")
        conn = get_db()
        conn.execute(
            """
            INSERT INTO production_records (
                record_date, day_shift, night_shift, total_daily, total_monthly, month, year,
                observations, created_at, updated_at, user_name
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_date,
                day_shift,
                night_shift,
                total_daily,
                total_daily,
                month,
                year,
                request.form.get("observations", ""),
                now.isoformat(),
                now.isoformat(),
                "",
            ),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("dashboard"))

    current_date = datetime.now().strftime("%d de %B de %Y")
    conn = get_db()
    records = conn.execute(
        "SELECT * FROM production_records ORDER BY record_date DESC LIMIT 10"
    ).fetchall()
    daily_production = conn.execute(
        "SELECT COALESCE(SUM(total_daily), 0) FROM production_records WHERE record_date = ?",
        (datetime.now().strftime("%Y-%m-%d"),),
    ).fetchone()[0]
    monthly_production = conn.execute(
        "SELECT COALESCE(SUM(total_daily), 0) FROM production_records WHERE month = ? AND year = ?",
        (datetime.now().strftime("%B"), datetime.now().year),
    ).fetchone()[0]
    avg_daily = conn.execute(
        "SELECT COALESCE(AVG(total_daily), 0) FROM production_records"
    ).fetchone()[0]
    best_day = conn.execute(
        "SELECT COALESCE(MAX(total_daily), 0) FROM production_records"
    ).fetchone()[0]
    worst_day = conn.execute(
        "SELECT COALESCE(MIN(total_daily), 0) FROM production_records"
    ).fetchone()[0]
    days_registered = conn.execute(
        "SELECT COUNT(*) FROM production_records"
    ).fetchone()[0]
    conn.close()
    return render_template(
        "dashboard.html",
        current_date=current_date,
        records=records,
        daily_production=daily_production,
        monthly_production=monthly_production,
        avg_daily=avg_daily,
        best_day=best_day,
        worst_day=worst_day,
        days_registered=days_registered,
    )


@app.route("/historial")
def historial():
    search = request.args.get("search", "")
    month = request.args.get("month", "")
    year = request.args.get("year", "")
    conn = get_db()
    query = "SELECT * FROM production_records"
    params = []
    filters = []
    if search:
        filters.append("(record_date LIKE ? OR month LIKE ? OR year LIKE ? OR CAST(total_daily AS TEXT) LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"])
    if month:
        filters.append("month = ?")
        params.append(month)
    if year:
        filters.append("year = ?")
        params.append(int(year))
    if filters:
        query += " WHERE " + " AND ".join(filters)
    query += " ORDER BY record_date DESC"
    records = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("historial.html", records=records, search=search, month=month, year=year)


@app.route("/historial/<int:record_id>/editar", methods=["GET", "POST"])
def editar_registro(record_id):
    conn = get_db()
    record = conn.execute("SELECT * FROM production_records WHERE id = ?", (record_id,)).fetchone()
    if not record:
        conn.close()
        return redirect(url_for("historial"))

    if request.method == "POST":
        day_shift = float(request.form.get("day_shift", 0))
        night_shift = float(request.form.get("night_shift", 0))
        total_daily = day_shift + night_shift
        record_date = request.form.get("record_date", record["record_date"])
        now = datetime.now().isoformat()
        conn.execute(
            """
            UPDATE production_records
            SET record_date = ?, day_shift = ?, night_shift = ?, total_daily = ?,
                month = ?, year = ?, observations = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                record_date,
                day_shift,
                night_shift,
                total_daily,
                datetime.strptime(record_date, "%Y-%m-%d").strftime("%B"),
                datetime.strptime(record_date, "%Y-%m-%d").year,
                request.form.get("observations", ""),
                now,
                record_id,
            ),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("historial"))

    conn.close()
    return render_template("editar_registro.html", record=record)


@app.route("/historial/<int:record_id>/eliminar", methods=["POST"])
def eliminar_registro(record_id):
    conn = get_db()
    conn.execute("DELETE FROM production_records WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("historial"))


@app.route("/estadisticas")
def estadisticas():
    conn = get_db()
    monthly_production = conn.execute(
        "SELECT COALESCE(SUM(total_daily), 0) FROM production_records WHERE month = ? AND year = ?",
        (datetime.now().strftime("%B"), datetime.now().year),
    ).fetchone()[0]
    avg_daily = conn.execute("SELECT COALESCE(AVG(total_daily), 0) FROM production_records").fetchone()[0]
    avg_day_shift = conn.execute("SELECT COALESCE(AVG(day_shift), 0) FROM production_records").fetchone()[0]
    avg_night_shift = conn.execute("SELECT COALESCE(AVG(night_shift), 0) FROM production_records").fetchone()[0]
    best_day = conn.execute("SELECT COALESCE(MAX(total_daily), 0) FROM production_records").fetchone()[0]
    worst_day = conn.execute("SELECT COALESCE(MIN(total_daily), 0) FROM production_records").fetchone()[0]
    days_registered = conn.execute("SELECT COUNT(*) FROM production_records").fetchone()[0]
    conn.close()
    return render_template(
        "estadisticas.html",
        monthly_production=monthly_production,
        avg_daily=avg_daily,
        avg_day_shift=avg_day_shift,
        avg_night_shift=avg_night_shift,
        best_day=best_day,
        worst_day=worst_day,
        days_registered=days_registered,
    )


@app.route("/comparativas")
def comparativas():
    selected_month = request.args.get("month", "")
    selected_year = request.args.get("year", "")
    conn = get_db()
    query = "SELECT * FROM production_records"
    params = []
    if selected_month:
        query += " WHERE month = ?"
        params.append(selected_month)
    if selected_year:
        if params:
            query += " AND year = ?"
        else:
            query += " WHERE year = ?"
        params.append(int(selected_year))
    query += " ORDER BY record_date ASC"
    records = conn.execute(query, params).fetchall()
    conn.close()
    labels = [record["record_date"] for record in records]
    day_values = [record["day_shift"] for record in records]
    night_values = [record["night_shift"] for record in records]
    total_values = [record["total_daily"] for record in records]
    return render_template(
        "comparativas.html",
        records=records,
        labels=labels,
        day_values=day_values,
        night_values=night_values,
        total_values=total_values,
        selected_month=selected_month,
        selected_year=selected_year,
    )


@app.route("/exportaciones")
def exportaciones():
    return render_template("exportaciones.html")


@app.route("/exportaciones/csv")
def exportar_csv():
    conn = get_db()
    records = conn.execute("SELECT * FROM production_records ORDER BY record_date DESC").fetchall()
    conn.close()
    rows = ["record_date,day_shift,night_shift,total_daily,observations"]
    for record in records:
        rows.append(
            f"{record['record_date']},{record['day_shift']},{record['night_shift']},{record['total_daily']},{record['observations'] or ''}"
        )
    csv_content = "\n".join(rows)
    return csv_content, 200, {"Content-Type": "text/csv; charset=utf-8", "Content-Disposition": "attachment; filename=produccion.csv"}


@app.route("/configuracion")
def configuracion():
    return render_template("configuracion.html")


if __name__ == "__main__":
    app.run(debug=True)
