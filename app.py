
from flask import Flask, render_template, render_template_string, request, redirect, url_for, session, flash, Response, jsonify
import sqlite3
from datetime import datetime, date, timedelta
from functools import wraps
from pathlib import Path
import os
import csv
import io
import shutil
import sys

APP_NAME = "Esadi Tailors Modern Live Pro"

BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def _db_row_score(path):
    """Return a simple score for choosing the most useful existing database."""
    try:
        if not Path(path).exists():
            return -1
        conn = sqlite3.connect(path)
        total = 0
        for table in ("customers", "measurements", "orders", "payments", "reminders"):
            try:
                total += int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] or 0)
            except Exception:
                pass
        conn.close()
        return total
    except Exception:
        return -1


def resolve_db_path():
    """
    Use one shared Windows database for System, App and TV Display.
    This fixes the common issue where each extracted ZIP folder has its own
    esadi_tailors.db, so the TV window cannot see updates made in the system.
    """
    env_path = os.environ.get("ESADI_DB_PATH")
    if env_path:
        return Path(env_path)

    local_db = BASE_DIR / "esadi_tailors.db"

    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        shared_db = Path(base) / "EsadiTailors" / "esadi_tailors.db"
        shared_db.parent.mkdir(parents=True, exist_ok=True)

        local_score = _db_row_score(local_db)
        shared_score = _db_row_score(shared_db)

        # First run or migration: keep the database that already has more business records.
        if local_db.exists() and (not shared_db.exists() or local_score > shared_score):
            if shared_db.exists():
                backup = shared_db.with_name(f"esadi_tailors_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
                try:
                    shutil.copy2(shared_db, backup)
                except Exception:
                    pass
            try:
                shutil.copy2(local_db, shared_db)
            except Exception:
                pass
        return shared_db

    # Linux/hosting fallback. Render/PythonAnywhere can still override ESADI_DB_PATH.
    return local_db


DB_PATH = resolve_db_path()

SHOP_NAME = "Esadi Tailors"
SHOP_PHONE = "0776001972"
SHOP_WHATSAPP = "0776001972"
SHOP_ADDRESS = "Pasyala Road, Mirigama"
DEFAULT_LOGO_FILE = "esadi-logo.jpg"

app = Flask(__name__, template_folder=str(BASE_DIR / "templates"), static_folder=str(BASE_DIR / "static"))
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-online-hosting")


@app.after_request
def add_no_cache_headers(response):
    # Live business pages must always come from the server.
    # This prevents stale dashboard/orders/payments/TV data in browser or PWA cache.
    live_paths = (
        "/dashboard", "/sales-dashboard", "/orders", "/customers",
        "/measurements", "/payments", "/reminders", "/settings", "/mobile-app",
        "/tv", "/tv-display", "/tv-auto", "/tv-startup", "/api/"
    )
    if request.path == "/" or request.path.startswith(live_paths):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        shop_name TEXT NOT NULL,
        phone TEXT NOT NULL,
        whatsapp TEXT NOT NULL,
        address TEXT NOT NULL,
        accent_color TEXT DEFAULT '#00aeea',
        logo_path TEXT DEFAULT ''
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'admin'
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        address TEXT DEFAULT '',
        gender TEXT DEFAULT '',
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS measurements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        chest TEXT DEFAULT '',
        waist TEXT DEFAULT '',
        hip TEXT DEFAULT '',
        shoulder TEXT DEFAULT '',
        sleeve TEXT DEFAULT '',
        neck TEXT DEFAULT '',
        length TEXT DEFAULT '',
        trouser_length TEXT DEFAULT '',
        remarks TEXT DEFAULT '',
        updated_at TEXT NOT NULL,
        FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_no TEXT UNIQUE NOT NULL,
        customer_id INTEGER NOT NULL,
        dress_type TEXT NOT NULL,
        fabric TEXT DEFAULT '',
        total_amount REAL DEFAULT 0,
        advance_amount REAL DEFAULT 0,
        balance_amount REAL DEFAULT 0,
        delivery_date TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Pending',
        priority TEXT NOT NULL DEFAULT 'Normal',
        assigned_to TEXT DEFAULT '',
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        method TEXT DEFAULT 'Cash',
        note TEXT DEFAULT '',
        paid_at TEXT NOT NULL,
        FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        action TEXT NOT NULL,
        details TEXT DEFAULT '',
        created_at TEXT NOT NULL
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        reminder_type TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Pending',
        sent_at TEXT DEFAULT '',
        created_at TEXT NOT NULL
    )
    """)

    c.execute("SELECT COUNT(*) AS cnt FROM settings")
    if c.fetchone()["cnt"] == 0:
        c.execute(
            "INSERT INTO settings (id, shop_name, phone, whatsapp, address, accent_color, logo_path) VALUES (1,?,?,?,?,?,?)",
            (SHOP_NAME, SHOP_PHONE, SHOP_WHATSAPP, SHOP_ADDRESS, "#00aeea", DEFAULT_LOGO_FILE)
        )

    # Default role-based users. Existing users are not deleted.
    # Passwords can be overridden from hosting Environment Variables.
    default_users = [
        (os.environ.get("ADMIN_USERNAME", "admin"), os.environ.get("ADMIN_PASSWORD", "admin123"), "admin"),
        (os.environ.get("SALES_USERNAME", "sales"), os.environ.get("SALES_PASSWORD", "sales123"), "sales"),
        (os.environ.get("CUSTOMER_USERNAME", "customer"), os.environ.get("CUSTOMER_PASSWORD", "customer123"), "customer"),
    ]
    for username, password, role in default_users:
        c.execute(
            "INSERT OR IGNORE INTO users (username, password, role) VALUES (?,?,?)",
            (username, password, role)
        )
        c.execute("UPDATE users SET role = ? WHERE username = ?", (role, username))

    # Keep the uploaded shop logo active by default, even when an older database is used.
    c.execute("UPDATE settings SET logo_path = ? WHERE logo_path IS NULL OR TRIM(logo_path) = ''", (DEFAULT_LOGO_FILE,))
    c.execute("UPDATE settings SET accent_color = ? WHERE accent_color IS NULL OR TRIM(accent_color) = '' OR accent_color = '#00aeea'", ("#00aeea",))

    conn.commit()
    conn.close()


def log_action(action, details=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO audit_logs (action, details, created_at) VALUES (?,?,?)",
        (action, details, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()


def require_login(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def current_role():
    return session.get("user", {}).get("role", "")


def is_admin():
    return current_role() == "admin"


def require_roles(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not session.get("user"):
                return redirect(url_for("login"))
            if current_role() not in allowed_roles:
                flash("You do not have permission to open that page.", "warning")
                if current_role() == "customer":
                    return redirect(url_for("tv_display"))
                if current_role() == "sales":
                    return redirect(url_for("sales_dashboard"))
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


def get_settings():
    conn = get_conn()
    row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    conn.close()
    return row


def parse_money(value, default=0.0):
    try:
        return float(value or default)
    except (TypeError, ValueError):
        return float(default)


def order_balance(total, advance, order_id=None):
    paid = advance
    if order_id is not None:
        conn = get_conn()
        row = conn.execute("SELECT COALESCE(SUM(amount), 0) AS paid FROM payments WHERE order_id = ?", (order_id,)).fetchone()
        conn.close()
        paid = parse_money(row["paid"]) + parse_money(advance)
    return max(parse_money(total) - parse_money(paid), 0)


def refresh_order_balance(conn, order_id):
    row = conn.execute("""
        SELECT o.total_amount, o.advance_amount, COALESCE(SUM(p.amount), 0) AS paid_extra
        FROM orders o
        LEFT JOIN payments p ON p.order_id = o.id
        WHERE o.id = ?
        GROUP BY o.id
    """, (order_id,)).fetchone()
    if not row:
        return 0.0
    balance = max(parse_money(row["total_amount"]) - parse_money(row["advance_amount"]) - parse_money(row["paid_extra"]), 0)
    conn.execute(
        "UPDATE orders SET balance_amount = ?, updated_at = ? WHERE id = ?",
        (balance, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), order_id)
    )
    return balance


@app.context_processor
def inject_globals():
    shop = get_settings()
    logo_file = DEFAULT_LOGO_FILE
    if shop and shop["logo_path"]:
        logo_file = shop["logo_path"]
    return dict(
        shop=shop,
        app_name=APP_NAME,
        logo_file=logo_file,
        today=date.today().isoformat(),
        now=datetime.now().strftime("%Y-%m-%d %H:%M"),
        current_user=session.get("user", {}),
        current_role=current_role(),
        is_admin=is_admin()
    )


@app.route("/")
def root():
    return redirect(url_for("dashboard") if session.get("user") else url_for("login"))


@app.route("/manifest.webmanifest")
def manifest():
    shop = get_settings()
    return jsonify({
        "name": f"{shop['shop_name']} Modern Live Pro" if shop else APP_NAME,
        "short_name": shop["shop_name"] if shop else "Esadi Tailors",
        "description": "Mobile-ready tailor shop management system",
        "start_url": url_for("dashboard"),
        "scope": "/",
        "display": "standalone",
        "background_color": "#0b0d10",
        "theme_color": shop["accent_color"] if shop else "#00aeea",
        "orientation": "portrait",
        "icons": [
            {"src": url_for("static", filename="icon-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
            {"src": url_for("static", filename="icon-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
            {"src": url_for("static", filename="icon.svg"), "sizes": "512x512", "type": "image/svg+xml", "purpose": "any maskable"}
        ]
    })


@app.route("/service-worker.js")
def service_worker():
    js = app.send_static_file("sw.js")
    js.headers["Content-Type"] = "application/javascript; charset=utf-8"
    js.headers["Service-Worker-Allowed"] = "/"
    return js


@app.route("/mobile-app")
@require_roles("admin", "sales")
def mobile_app():
    return render_template("mobile_app.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_conn()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, password)
        ).fetchone()
        conn.close()

        if user:
            session["user"] = dict(user)
            log_action("login", f"{username} logged in")
            if user["role"] == "customer":
                return redirect(url_for("tv_display"))
            if user["role"] == "sales":
                return redirect(url_for("sales_dashboard"))
            return redirect(url_for("dashboard"))
        flash("Invalid username or password", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    user = session.get("user", {}).get("username", "unknown")
    session.clear()
    log_action("logout", f"{user} logged out")
    return redirect(url_for("login"))


@app.route("/dashboard")
@require_login
def dashboard():
    if current_role() == "customer":
        return redirect(url_for("tv_display"))
    if current_role() == "sales":
        return redirect(url_for("sales_dashboard"))

    conn = get_conn()
    customers_count = conn.execute("SELECT COUNT(*) AS c FROM customers").fetchone()["c"]
    orders_count = conn.execute("SELECT COUNT(*) AS c FROM orders").fetchone()["c"]
    pending_count = conn.execute("SELECT COUNT(*) AS c FROM orders WHERE status != 'Delivered'").fetchone()["c"]
    delivered_count = conn.execute("SELECT COUNT(*) AS c FROM orders WHERE status = 'Delivered'").fetchone()["c"]
    extra_income = conn.execute("SELECT COALESCE(SUM(amount), 0) AS s FROM payments").fetchone()["s"]
    advance_income = conn.execute("SELECT COALESCE(SUM(advance_amount), 0) AS s FROM orders").fetchone()["s"]
    income = float(extra_income or 0) + float(advance_income or 0)

    upcoming = conn.execute("""
        SELECT o.*, c.name AS customer_name, c.phone
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        WHERE date(o.delivery_date) BETWEEN date('now') AND date('now', '+7 day')
        ORDER BY date(o.delivery_date) ASC
        LIMIT 10
    """).fetchall()

    overdue = conn.execute("""
        SELECT o.*, c.name AS customer_name, c.phone
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        WHERE date(o.delivery_date) < date('now') AND o.status != 'Delivered'
        ORDER BY date(o.delivery_date) ASC
        LIMIT 10
    """).fetchall()

    recent_payments = conn.execute("""
        SELECT p.*, o.order_no, c.name AS customer_name
        FROM payments p
        JOIN orders o ON o.id = p.order_id
        JOIN customers c ON c.id = o.customer_id
        ORDER BY p.id DESC
        LIMIT 6
    """).fetchall()
    conn.close()

    return render_template(
        "dashboard.html",
        customers_count=customers_count,
        orders_count=orders_count,
        pending_count=pending_count,
        delivered_count=delivered_count,
        income=income,
        upcoming=upcoming,
        overdue=overdue,
        recent_payments=recent_payments
    )


def get_system_live_token():
    conn = get_conn()
    try:
        customers = conn.execute("SELECT COUNT(*) AS c, COALESCE(MAX(id), 0) AS m FROM customers").fetchone()
        measurements = conn.execute("SELECT COUNT(*) AS c, COALESCE(MAX(id), 0) AS m, COALESCE(MAX(updated_at), '') AS u FROM measurements").fetchone()
        orders = conn.execute("""
            SELECT COUNT(*) AS c, COALESCE(MAX(id), 0) AS m, COALESCE(MAX(updated_at), '') AS u,
                   COALESCE(SUM(total_amount), 0) AS total_sum,
                   COALESCE(SUM(advance_amount), 0) AS advance_sum,
                   COALESCE(SUM(balance_amount), 0) AS balance_sum
            FROM orders
        """).fetchone()
        payments = conn.execute("SELECT COUNT(*) AS c, COALESCE(MAX(id), 0) AS m, COALESCE(SUM(amount), 0) AS s FROM payments").fetchone()
        reminders_row = conn.execute("SELECT COUNT(*) AS c, COALESCE(MAX(id), 0) AS m FROM reminders").fetchone()
        audit_row = conn.execute("SELECT COUNT(*) AS c, COALESCE(MAX(id), 0) AS m, COALESCE(MAX(created_at), '') AS u FROM audit_logs").fetchone()
        settings_row = conn.execute("SELECT shop_name, phone, whatsapp, address, accent_color, logo_path FROM settings WHERE id = 1").fetchone()
    finally:
        conn.close()

    settings_token = ""
    if settings_row:
        settings_token = "~".join(str(settings_row[k] or "") for k in settings_row.keys())

    parts = [
        f"customers:{customers['c']}:{customers['m']}",
        f"measurements:{measurements['c']}:{measurements['m']}:{measurements['u']}",
        f"orders:{orders['c']}:{orders['m']}:{orders['u']}:{orders['total_sum']}:{orders['advance_sum']}:{orders['balance_sum']}",
        f"payments:{payments['c']}:{payments['m']}:{payments['s']}",
        f"reminders:{reminders_row['c']}:{reminders_row['m']}",
        f"audit:{audit_row['c']}:{audit_row['m']}:{audit_row['u']}",
        f"settings:{settings_token}",
    ]
    return "|".join(parts)


@app.route("/api/system-live-token")
@require_login
def api_system_live_token():
    response = jsonify({
        "token": get_system_live_token(),
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


def no_cache_json(payload):
    response = jsonify(payload)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


def row_to_dict(row):
    return dict(row) if row is not None else None


@app.route("/api/customers-live-data")
@require_roles("admin", "sales")
def api_customers_live_data():
    conn = get_conn()
    rows = conn.execute("""
        SELECT c.id, c.name, c.phone, c.address, c.gender, c.notes, c.created_at,
               (SELECT COUNT(*) FROM orders o WHERE o.customer_id = c.id) AS order_count
        FROM customers c
        ORDER BY c.id DESC
    """).fetchall()
    conn.close()
    return no_cache_json({
        "customers": [row_to_dict(row) for row in rows],
        "token": get_system_live_token(),
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


@app.route("/api/orders-live-data")
@require_roles("admin", "sales")
def api_orders_live_data():
    conn = get_conn()
    rows = conn.execute("""
        SELECT o.id, o.order_no, o.customer_id, o.dress_type, o.fabric,
               o.total_amount, o.advance_amount, o.balance_amount,
               o.delivery_date, o.status, o.priority, o.assigned_to, o.notes,
               o.created_at, o.updated_at, c.name AS customer_name, c.phone
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        ORDER BY o.id DESC
    """).fetchall()
    conn.close()
    return no_cache_json({
        "orders": [row_to_dict(row) for row in rows],
        "token": get_system_live_token(),
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


def get_order_display_data(limit=60):
    conn = get_conn()
    stats = {
        "customers_count": conn.execute("SELECT COUNT(*) AS c FROM customers").fetchone()["c"],
        "orders_count": conn.execute("SELECT COUNT(*) AS c FROM orders").fetchone()["c"],
        "active_count": conn.execute("SELECT COUNT(*) AS c FROM orders WHERE status != 'Delivered'").fetchone()["c"],
        "due_today_count": conn.execute("SELECT COUNT(*) AS c FROM orders WHERE date(delivery_date) = date('now') AND status != 'Delivered'").fetchone()["c"],
        "overdue_count": conn.execute("SELECT COUNT(*) AS c FROM orders WHERE date(delivery_date) < date('now') AND status != 'Delivered'").fetchone()["c"],
        "delivered_count": conn.execute("SELECT COUNT(*) AS c FROM orders WHERE status = 'Delivered'").fetchone()["c"],
    }
    active_orders = conn.execute("""
        SELECT o.id, o.order_no, o.dress_type, o.delivery_date, o.status, o.priority,
               o.assigned_to, o.created_at, c.name AS customer_name, c.phone
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        WHERE o.status != 'Delivered'
        ORDER BY
            CASE WHEN date(o.delivery_date) < date('now') THEN 0 ELSE 1 END,
            date(o.delivery_date) ASC,
            o.id DESC
        LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return stats, active_orders


def get_order_display_payload(limit=60):
    shop = get_settings()
    stats, active_orders = get_order_display_data(limit)
    return {
        "shop": dict(shop) if shop else None,
        "stats": dict(stats),
        "active_orders": [dict(row) for row in active_orders],
        "today": date.today().isoformat(),
        "now": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


@app.route("/api/tv-display-data")
@app.route("/api/tv-data")
def api_tv_display_data():
    payload = get_order_display_payload()
    payload["token"] = get_system_live_token()
    return no_cache_json(payload)


def render_orders_display(title="TV Orders Display", subtitle="Active orders only - no income details", show_links=False, refresh_seconds=5):
    shop = get_settings()
    initial_payload = get_order_display_payload()
    logo_file = shop["logo_path"] if shop and shop["logo_path"] else DEFAULT_LOGO_FILE
    logo_url = url_for("static", filename=logo_file)
    return render_template_string("""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Cache-Control" content="no-store, no-cache, must-revalidate, max-age=0">
  <meta http-equiv="Pragma" content="no-cache">
  <meta http-equiv="Expires" content="0">
  <title>{{ title }}</title>
  <style>
    :root { --accent: {{ shop['accent_color'] if shop else '#00aeea' }}; }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: Arial, Helvetica, sans-serif;
      background: radial-gradient(circle at top left, #273449 0, #0b0d10 38%, #050607 100%);
      color: #f7f7f7;
      overflow-x: hidden;
    }
    .wrap { padding: 28px; }
    .top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 20px;
      margin-bottom: 22px;
    }
    .title-wrap { display:flex; align-items:center; gap:18px; }
    .tv-logo { width:86px; height:86px; object-fit:cover; border-radius:24px; background:#fff; border:1px solid rgba(255,255,255,.22); box-shadow:0 18px 44px rgba(0,0,0,.35); }
    h1 { margin: 0; font-size: clamp(30px, 3.4vw, 58px); letter-spacing: -1px; }
    .sub { margin-top: 8px; color: #cbd5e1; font-size: clamp(16px, 1.25vw, 24px); }
    .clock { text-align: right; color: #cbd5e1; font-size: clamp(16px, 1.25vw, 22px); line-height:1.35; }
    .shop { color: var(--accent); font-weight: 800; }
    .nav { display:flex; gap:10px; flex-wrap:wrap; margin-bottom:18px; }
    .nav a { color:#111827; background:var(--accent); padding:10px 14px; border-radius:999px; text-decoration:none; font-weight:800; }
    .cards {
      display: grid;
      grid-template-columns: repeat(5, minmax(130px, 1fr));
      gap: 16px;
      margin-bottom: 22px;
    }
    .card {
      background: rgba(255,255,255,.08);
      border: 1px solid rgba(255,255,255,.12);
      border-radius: 22px;
      padding: 20px;
      box-shadow: 0 18px 45px rgba(0,0,0,.28);
    }
    .card .num { font-size: clamp(34px, 4vw, 68px); font-weight: 900; line-height: 1; }
    .card .lbl { color: #cbd5e1; margin-top: 8px; font-size: clamp(13px, 1vw, 18px); text-transform: uppercase; letter-spacing:.08em; }
    .orders {
      background: rgba(255,255,255,.07);
      border: 1px solid rgba(255,255,255,.12);
      border-radius: 26px;
      overflow: hidden;
      box-shadow: 0 24px 70px rgba(0,0,0,.35);
    }
    table { width: 100%; border-collapse: collapse; }
    th, td { padding: 16px 18px; text-align: left; border-bottom: 1px solid rgba(255,255,255,.09); }
    th { color: #dbeafe; background: rgba(255,255,255,.08); font-size: clamp(13px, 1vw, 18px); text-transform: uppercase; letter-spacing: .08em; }
    td { font-size: clamp(16px, 1.35vw, 26px); }
    tr.overdue { background: rgba(239, 68, 68, .17); }
    .order-no { color: var(--accent); font-weight: 900; }
    .badge { display:inline-block; padding:8px 12px; border-radius:999px; font-weight:900; background:rgba(255,255,255,.13); }
    .urgent { color:#fecaca; }
    .empty { padding: 46px; text-align:center; color:#cbd5e1; font-size: 28px; }
    .refresh-status { margin-top:10px; color:#94a3b8; font-size:14px; }
    .refresh-status.warning { color:#fde68a; }
    @media (max-width: 900px) {
      .wrap { padding: 16px; }
      .top { align-items:flex-start; flex-direction:column; }
      .title-wrap { align-items:flex-start; }
      .tv-logo { width:62px; height:62px; border-radius:18px; }
      .clock { text-align:left; }
      .cards { grid-template-columns: repeat(2, 1fr); }
      table, thead, tbody, th, td, tr { display:block; }
      thead { display:none; }
      tr { border-bottom: 1px solid rgba(255,255,255,.14); padding: 12px 0; }
      td { border: 0; padding: 7px 16px; }
      td:before { content: attr(data-label); display:block; color:#94a3b8; font-size:12px; text-transform:uppercase; letter-spacing:.08em; }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div class="title-wrap">
        <img class="tv-logo" src="{{ logo_url }}" alt="Esadi Tailors logo">
        <div>
          <h1><span class="shop">{{ shop['shop_name'] if shop else 'Esadi Tailors' }}</span> - {{ title }}</h1>
          <div class="sub">{{ subtitle }}</div>
        </div>
      </div>
      <div class="clock"><span id="tvNow">{{ now }}</span><br>Live refresh: {{ refresh_seconds }}s<div id="refreshStatus" class="refresh-status">Waiting for latest data...</div></div>
    </div>

    {% if show_links %}
    <div class="nav">
      <a href="{{ url_for('orders') }}">Orders</a>
      <a href="{{ url_for('measurements') }}">Measurements</a>
      <a href="{{ url_for('payments') }}">Payments</a>
      <a href="{{ url_for('tv_display') }}">TV Display</a>
      <a href="{{ url_for('logout') }}">Logout</a>
    </div>
    {% endif %}

    <div class="cards">
      <div class="card"><div class="num" id="activeCount">0</div><div class="lbl">Active Orders</div></div>
      <div class="card"><div class="num" id="dueTodayCount">0</div><div class="lbl">Due Today</div></div>
      <div class="card"><div class="num urgent" id="overdueCount">0</div><div class="lbl">Overdue</div></div>
      <div class="card"><div class="num" id="deliveredCount">0</div><div class="lbl">Delivered</div></div>
      <div class="card"><div class="num" id="customersCount">0</div><div class="lbl">Customers</div></div>
    </div>

    <div class="orders">
      <table id="ordersTable" style="display:none">
        <thead>
          <tr>
            <th>Order</th><th>Customer</th><th>Phone</th><th>Dress</th><th>Delivery</th><th>Status</th><th>Priority</th><th>Assigned</th>
          </tr>
        </thead>
        <tbody id="ordersBody"></tbody>
      </table>
      <div class="empty" id="ordersEmpty">No active orders to display.</div>
    </div>
  </div>

  <script>
    const INITIAL_TV_DATA = {{ initial_payload|tojson }};
    const DATA_URL = "{{ url_for('api_tv_display_data') }}";
    const REFRESH_SECONDS = {{ refresh_seconds }};

    // Sales and Customer/TV screens do not load static/app.js, so clear old PWA caches here too.
    // This fixes the issue where admin updates live but sales/customer screens keep showing old cached data.
    function clearOldBrowserCaches() {
      if ("serviceWorker" in navigator) {
        navigator.serviceWorker.getRegistrations()
          .then((registrations) => registrations.forEach((registration) => registration.unregister()))
          .catch(() => {});
      }
      if ("caches" in window) {
        caches.keys()
          .then((keys) => keys.forEach((key) => caches.delete(key)))
          .catch(() => {});
      }
    }

    function escapeHtml(value) {
      const htmlMap = {};
      htmlMap["&"] = "&amp;";
      htmlMap["<"] = "&lt;";
      htmlMap[">"] = "&gt;";
      htmlMap[String.fromCharCode(34)] = "&quot;";
      htmlMap[String.fromCharCode(39)] = "&#39;";
      return String(value ?? "").replace(/[&<>"']/g, function(ch) {
        return htmlMap[ch];
      });
    }

    function setText(id, value) {
      const el = document.getElementById(id);
      if (el) el.textContent = value;
    }

    function pad2(value) {
      return String(value).padStart(2, "0");
    }

    function getLocalDateTimeText() {
      const d = new Date();
      return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate()) + " " +
             pad2(d.getHours()) + ":" + pad2(d.getMinutes()) + ":" + pad2(d.getSeconds());
    }

    function updateLiveClock() {
      setText("tvNow", getLocalDateTimeText());
    }

    function updateTvDisplay(data) {
      if (!data || !data.stats) return;
      setText("activeCount", data.stats.active_count ?? 0);
      setText("dueTodayCount", data.stats.due_today_count ?? 0);
      setText("overdueCount", data.stats.overdue_count ?? 0);
      setText("deliveredCount", data.stats.delivered_count ?? 0);
      setText("customersCount", data.stats.customers_count ?? 0);
      setText("tvNow", data.now || new Date().toLocaleString());

      const orders = data.active_orders || [];
      const tbody = document.getElementById("ordersBody");
      const table = document.getElementById("ordersTable");
      const empty = document.getElementById("ordersEmpty");
      if (!tbody || !table || !empty) return;

      if (!orders.length) {
        table.style.display = "none";
        empty.style.display = "block";
        tbody.innerHTML = "";
        return;
      }

      table.style.display = "table";
      empty.style.display = "none";
      tbody.innerHTML = orders.map(function(o) {
        const overdueClass = (o.delivery_date && data.today && o.delivery_date < data.today) ? "overdue" : "";
        return `<tr class="${overdueClass}">
          <td data-label="Order" class="order-no">${escapeHtml(o.order_no)}</td>
          <td data-label="Customer">${escapeHtml(o.customer_name)}</td>
          <td data-label="Phone">${escapeHtml(o.phone)}</td>
          <td data-label="Dress">${escapeHtml(o.dress_type)}</td>
          <td data-label="Delivery">${escapeHtml(o.delivery_date)}</td>
          <td data-label="Status"><span class="badge">${escapeHtml(o.status)}</span></td>
          <td data-label="Priority">${escapeHtml(o.priority)}</td>
          <td data-label="Assigned">${escapeHtml(o.assigned_to || "-")}</td>
        </tr>`;
      }).join("");
    }

    async function refreshTvData() {
      const status = document.getElementById("refreshStatus");
      try {
        const response = await fetch(DATA_URL + "?t=" + Date.now(), {
          cache: "no-store",
          credentials: "same-origin",
          headers: { "Cache-Control": "no-cache", "Pragma": "no-cache" }
        });
        if (!response.ok) throw new Error("HTTP " + response.status);
        const data = await response.json();
        updateTvDisplay(data);
        if (status) {
          status.classList.remove("warning");
          status.textContent = "Updated " + new Date().toLocaleTimeString();
        }
      } catch (err) {
        if (status) {
          status.classList.add("warning");
          status.textContent = "Refresh failed. Check server/window.";
        }
      }
    }

    document.addEventListener("DOMContentLoaded", function() {
      clearOldBrowserCaches();
      updateTvDisplay(INITIAL_TV_DATA);
      updateLiveClock();
      setInterval(updateLiveClock, 1000);
      refreshTvData();
      setInterval(refreshTvData, REFRESH_SECONDS * 1000);
    });
  </script>
</body>
</html>
    """, title=title, subtitle=subtitle, show_links=show_links, refresh_seconds=refresh_seconds,
       shop=shop, logo_url=logo_url, initial_payload=initial_payload, now=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


@app.route("/tv")
@app.route("/tv-display")
@require_login
def tv_display():
    return render_orders_display(
        title="TV Orders Display",
        subtitle="Active / pending orders only. Income and payment amounts are hidden.",
        show_links=current_role() in ("admin", "sales"),
        refresh_seconds=5
    )


@app.route("/tv-auto")
@app.route("/tv-startup")
def tv_auto_display():
    # Public local TV display for auto-start. No income, payment or balance amounts are shown.
    return render_orders_display(
        title="TV Orders Display",
        subtitle="Auto-start display. Active / pending orders only. Income and payment amounts are hidden.",
        show_links=False,
        refresh_seconds=5
    )


@app.route("/sales-dashboard")
@require_roles("admin", "sales")
def sales_dashboard():
    return render_orders_display(
        title="Sales Dashboard",
        subtitle="Sales view without income cards. Use the buttons below to manage orders and measurements.",
        show_links=True,
        refresh_seconds=5
    )


@app.route("/customers")
@require_roles("admin", "sales")
def customers():
    conn = get_conn()
    rows = conn.execute("""
        SELECT c.*,
               (SELECT COUNT(*) FROM orders o WHERE o.customer_id = c.id) AS order_count
        FROM customers c
        ORDER BY c.id DESC
    """).fetchall()
    conn.close()
    return render_template("customers.html", customers=rows)


@app.route("/customers/add", methods=["GET", "POST"])
@require_roles("admin", "sales")
def add_customer():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        gender = request.form.get("gender", "").strip()
        notes = request.form.get("notes", "").strip()

        if not name or not phone:
            flash("Customer name and phone are required.", "warning")
            return redirect(url_for("add_customer"))

        conn = get_conn()
        conn.execute(
            "INSERT INTO customers (name, phone, address, gender, notes, created_at) VALUES (?,?,?,?,?,?)",
            (name, phone, address, gender, notes, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        conn.close()
        log_action("customer_add", f"{name} / {phone}")
        flash("Customer added successfully.", "success")
        return redirect(url_for("customers"))

    return render_template("customer_form.html", mode="Add", customer=None)


@app.route("/customers/<int:customer_id>/edit", methods=["GET", "POST"])
@require_roles("admin", "sales")
def edit_customer(customer_id):
    conn = get_conn()
    customer = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()

    if not customer:
        conn.close()
        flash("Customer not found.", "danger")
        return redirect(url_for("customers"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        gender = request.form.get("gender", "").strip()
        notes = request.form.get("notes", "").strip()

        conn.execute("""
            UPDATE customers
            SET name = ?, phone = ?, address = ?, gender = ?, notes = ?
            WHERE id = ?
        """, (name, phone, address, gender, notes, customer_id))
        conn.commit()
        conn.close()
        log_action("customer_edit", f"ID {customer_id}")
        flash("Customer updated successfully.", "success")
        return redirect(url_for("customers"))

    conn.close()
    return render_template("customer_form.html", mode="Edit", customer=customer)


@app.route("/customers/<int:customer_id>/delete")
@require_roles("admin")
def delete_customer(customer_id):
    conn = get_conn()
    conn.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
    conn.commit()
    conn.close()
    log_action("customer_delete", f"ID {customer_id}")
    flash("Customer deleted.", "info")
    return redirect(url_for("customers"))


@app.route("/measurements")
@require_roles("admin", "sales")
def measurements():
    conn = get_conn()
    rows = conn.execute("""
        SELECT m.*, c.name AS customer_name, c.phone, c.address
        FROM measurements m
        JOIN customers c ON c.id = m.customer_id
        ORDER BY m.id DESC
    """).fetchall()
    customers = conn.execute("SELECT id, name, phone FROM customers ORDER BY name ASC").fetchall()
    conn.close()
    return render_template("measurements.html", measurements=rows, customers=customers)


@app.route("/measurements/add", methods=["GET", "POST"])
@require_roles("admin", "sales")
def add_measurement():
    conn = get_conn()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        gender = request.form.get("gender", "").strip()
        notes = request.form.get("notes", "").strip()

        if not name or not phone:
            conn.close()
            flash("Customer name and phone are required.", "warning")
            return redirect(url_for("add_measurement"))

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # If the same phone number already exists, reuse that customer record.
        # Otherwise create the customer automatically from this measurement form.
        customer = conn.execute(
            "SELECT id FROM customers WHERE phone = ? ORDER BY id DESC LIMIT 1",
            (phone,)
        ).fetchone()
        if customer:
            customer_id = customer["id"]
            conn.execute("""
                UPDATE customers
                SET name = ?, phone = ?, address = ?, gender = ?, notes = ?
                WHERE id = ?
            """, (name, phone, address, gender, notes, customer_id))
        else:
            cur = conn.execute(
                "INSERT INTO customers (name, phone, address, gender, notes, created_at) VALUES (?,?,?,?,?,?)",
                (name, phone, address, gender, notes, now_str)
            )
            customer_id = cur.lastrowid

        fields = ["chest", "waist", "hip", "shoulder", "sleeve", "neck", "length", "trouser_length", "remarks"]
        values = [request.form.get(f, "").strip() for f in fields]

        existing = conn.execute("SELECT id FROM measurements WHERE customer_id = ?", (customer_id,)).fetchone()
        if existing:
            conn.execute("""
                UPDATE measurements
                SET chest=?, waist=?, hip=?, shoulder=?, sleeve=?, neck=?, length=?, trouser_length=?, remarks=?, updated_at=?
                WHERE customer_id=?
            """, (*values, now_str, customer_id))
        else:
            conn.execute("""
                INSERT INTO measurements
                (customer_id, chest, waist, hip, shoulder, sleeve, neck, length, trouser_length, remarks, updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, (customer_id, *values, now_str))

        conn.commit()
        conn.close()
        log_action("measurement_save", f"customer_id={customer_id}")
        flash("Customer details and measurement saved.", "success")
        return redirect(url_for("measurements"))

    conn.close()
    return render_template("measurement_form.html", measurement=None, customer=None, mode="Add")


@app.route("/measurements/<int:measurement_id>/edit", methods=["GET", "POST"])
@require_roles("admin", "sales")
def edit_measurement(measurement_id):
    conn = get_conn()
    measurement = conn.execute("SELECT * FROM measurements WHERE id = ?", (measurement_id,)).fetchone()

    if not measurement:
        conn.close()
        flash("Measurement not found.", "danger")
        return redirect(url_for("measurements"))

    customer = conn.execute("SELECT * FROM customers WHERE id = ?", (measurement["customer_id"],)).fetchone()
    if not customer:
        conn.close()
        flash("Customer record linked to this measurement was not found.", "danger")
        return redirect(url_for("measurements"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        gender = request.form.get("gender", "").strip()
        notes = request.form.get("notes", "").strip()

        if not name or not phone:
            conn.close()
            flash("Customer name and phone are required.", "warning")
            return redirect(url_for("edit_measurement", measurement_id=measurement_id))

        conn.execute("""
            UPDATE customers
            SET name = ?, phone = ?, address = ?, gender = ?, notes = ?
            WHERE id = ?
        """, (name, phone, address, gender, notes, measurement["customer_id"]))

        fields = ["chest", "waist", "hip", "shoulder", "sleeve", "neck", "length", "trouser_length", "remarks"]
        values = [request.form.get(f, "").strip() for f in fields]
        conn.execute("""
            UPDATE measurements
            SET chest=?, waist=?, hip=?, shoulder=?, sleeve=?, neck=?, length=?, trouser_length=?, remarks=?, updated_at=?
            WHERE id=?
        """, (*values, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), measurement_id))
        conn.commit()
        conn.close()
        log_action("measurement_edit", f"ID {measurement_id}")
        flash("Customer details and measurement updated.", "success")
        return redirect(url_for("measurements"))

    conn.close()
    return render_template("measurement_form.html", measurement=measurement, customer=customer, mode="Edit")


@app.route("/orders")
@require_roles("admin", "sales")
def orders():
    conn = get_conn()
    rows = conn.execute("""
        SELECT o.*, c.name AS customer_name, c.phone
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        ORDER BY o.id DESC
    """).fetchall()
    customers = conn.execute("SELECT id, name, phone FROM customers ORDER BY name ASC").fetchall()
    conn.close()
    return render_template("orders.html", orders=rows, customers=customers)


@app.route("/orders/add", methods=["GET", "POST"])
@require_roles("admin", "sales")
def add_order():
    conn = get_conn()
    customers = conn.execute("SELECT id, name, phone FROM customers ORDER BY name ASC").fetchall()

    if request.method == "POST":
        customer_id = request.form.get("customer_id")
        dress_type = request.form.get("dress_type", "").strip()
        fabric = request.form.get("fabric", "").strip()
        total_amount = parse_money(request.form.get("total_amount", "0"))
        advance_amount = parse_money(request.form.get("advance_amount", "0"))
        delivery_date = request.form.get("delivery_date", "")
        priority = request.form.get("priority", "Normal")
        assigned_to = request.form.get("assigned_to", "").strip()
        notes = request.form.get("notes", "").strip()

        if not customer_id or not dress_type or not delivery_date:
            flash("Customer, dress type and delivery date are required.", "warning")
            return redirect(url_for("add_order"))

        order_no = "ESD-" + datetime.now().strftime("%Y%m%d-%H%M%S")
        balance = max(total_amount - advance_amount, 0)

        conn.execute("""
            INSERT INTO orders
            (order_no, customer_id, dress_type, fabric, total_amount, advance_amount, balance_amount,
             delivery_date, status, priority, assigned_to, notes, created_at, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            order_no, customer_id, dress_type, fabric, total_amount, advance_amount, balance,
            delivery_date, "Pending", priority, assigned_to, notes,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()
        conn.close()
        log_action("order_add", f"{order_no}")
        flash("Order created.", "success")
        return redirect(url_for("orders"))

    conn.close()
    return render_template("order_form.html", customers=customers, order=None, mode="Add")


@app.route("/orders/<int:order_id>/edit", methods=["GET", "POST"])
@require_roles("admin", "sales")
def edit_order(order_id):
    conn = get_conn()
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    customers = conn.execute("SELECT id, name, phone FROM customers ORDER BY name ASC").fetchall()

    if not order:
        conn.close()
        flash("Order not found.", "danger")
        return redirect(url_for("orders"))

    if request.method == "POST":
        customer_id = request.form.get("customer_id")
        dress_type = request.form.get("dress_type", "").strip()
        fabric = request.form.get("fabric", "").strip()
        total_amount = parse_money(request.form.get("total_amount", "0"))
        advance_amount = parse_money(request.form.get("advance_amount", "0"))
        delivery_date = request.form.get("delivery_date", "")
        status = request.form.get("status", "Pending")
        priority = request.form.get("priority", "Normal")
        assigned_to = request.form.get("assigned_to", "").strip()
        notes = request.form.get("notes", "").strip()

        paid_sum = conn.execute("SELECT COALESCE(SUM(amount), 0) AS s FROM payments WHERE order_id = ?", (order_id,)).fetchone()["s"]
        balance = max(total_amount - (advance_amount + parse_money(paid_sum)), 0)

        conn.execute("""
            UPDATE orders
            SET customer_id=?, dress_type=?, fabric=?, total_amount=?, advance_amount=?, balance_amount=?,
                delivery_date=?, status=?, priority=?, assigned_to=?, notes=?, updated_at=?
            WHERE id=?
        """, (
            customer_id, dress_type, fabric, total_amount, advance_amount, balance,
            delivery_date, status, priority, assigned_to, notes,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), order_id
        ))
        conn.commit()
        conn.close()
        log_action("order_edit", f"ID {order_id}")
        flash("Order updated.", "success")
        return redirect(url_for("orders"))

    conn.close()
    return render_template("order_form.html", customers=customers, order=order, mode="Edit")


@app.route("/orders/<int:order_id>/status", methods=["POST"])
@require_roles("admin", "sales")
def update_status(order_id):
    status = request.form.get("status", "Pending")
    conn = get_conn()
    conn.execute(
        "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
        (status, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), order_id)
    )
    conn.commit()
    conn.close()
    log_action("status_update", f"order_id={order_id} -> {status}")
    flash("Status updated.", "success")
    return redirect(url_for("orders"))


@app.route("/orders/<int:order_id>/delete")
@require_roles("admin")
def delete_order(order_id):
    conn = get_conn()
    conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    log_action("order_delete", f"ID {order_id}")
    flash("Order deleted.", "info")
    return redirect(url_for("orders"))


@app.route("/payments")
@require_roles("admin", "sales")
def payments():
    conn = get_conn()
    rows = conn.execute("""
        SELECT p.*, o.order_no, c.name AS customer_name
        FROM payments p
        JOIN orders o ON o.id = p.order_id
        JOIN customers c ON c.id = o.customer_id
        ORDER BY p.id DESC
    """).fetchall()
    orders = conn.execute("""
        SELECT o.id, o.order_no, c.name AS customer_name, o.total_amount, o.advance_amount,
               o.balance_amount, COALESCE(SUM(p.amount), 0) AS paid_extra
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        LEFT JOIN payments p ON p.order_id = o.id
        GROUP BY o.id
        ORDER BY o.id DESC
    """).fetchall()
    conn.close()
    return render_template("payments.html", payments=rows, orders=orders)


@app.route("/payments/add", methods=["POST"])
@require_roles("admin", "sales")
def add_payment():
    order_id = request.form.get("order_id")
    amount = parse_money(request.form.get("amount", "0"))
    method = request.form.get("method", "Cash")
    note = request.form.get("note", "").strip()

    if not order_id or amount <= 0:
        flash("Valid order and amount required.", "warning")
        return redirect(url_for("payments"))

    conn = get_conn()
    order = conn.execute("SELECT total_amount, advance_amount, balance_amount FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        conn.close()
        flash("Order not found.", "danger")
        return redirect(url_for("payments"))

    current_balance = refresh_order_balance(conn, order_id)
    if amount > current_balance and current_balance > 0:
        amount = current_balance

    conn.execute("""
        INSERT INTO payments (order_id, amount, method, note, paid_at)
        VALUES (?,?,?,?,?)
    """, (order_id, amount, method, note, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

    balance = refresh_order_balance(conn, order_id)
    conn.commit()
    conn.close()

    log_action("payment_add", f"order_id={order_id}, amount={amount}, balance={balance}")
    flash(f"Payment saved. Remaining balance: Rs. {balance:.2f}", "success")
    return redirect(url_for("payments"))


@app.route("/invoice/<int:order_id>")
@require_roles("admin", "sales")
def invoice(order_id):
    conn = get_conn()
    order = conn.execute("""
        SELECT o.*, c.name AS customer_name, c.phone, c.address AS customer_address
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        WHERE o.id = ?
    """, (order_id,)).fetchone()

    if not order:
        conn.close()
        flash("Invoice not found.", "danger")
        return redirect(url_for("orders"))

    payments = conn.execute("SELECT * FROM payments WHERE order_id = ? ORDER BY id ASC", (order_id,)).fetchall()
    measurement = conn.execute("SELECT * FROM measurements WHERE customer_id = ?", (order["customer_id"],)).fetchone()
    conn.close()

    paid = sum(float(p["amount"]) for p in payments) + float(order["advance_amount"])
    balance = max(float(order["total_amount"]) - paid, 0)

    return render_template("invoice.html", order=order, payments=payments, measurement=measurement, paid=paid, balance=balance)


@app.route("/reminders")
@require_roles("admin", "sales")
def reminders():
    conn = get_conn()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    due_tomorrow = conn.execute("""
        SELECT o.*, c.name AS customer_name, c.phone
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        WHERE date(o.delivery_date) = ?
          AND o.status != 'Delivered'
        ORDER BY o.id DESC
    """, (tomorrow,)).fetchall()

    overdue = conn.execute("""
        SELECT o.*, c.name AS customer_name, c.phone
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        WHERE date(o.delivery_date) < date('now')
          AND o.status != 'Delivered'
        ORDER BY o.delivery_date ASC
    """).fetchall()

    sent = conn.execute("""
        SELECT r.*, o.order_no
        FROM reminders r
        LEFT JOIN orders o ON o.id = r.order_id
        ORDER BY r.id DESC
        LIMIT 25
    """).fetchall()
    conn.close()

    return render_template("reminders.html", due_tomorrow=due_tomorrow, overdue=overdue, sent=sent)


@app.route("/reminders/send", methods=["POST"])
@require_roles("admin", "sales")
def send_reminder():
    order_id = request.form.get("order_id")
    reminder_type = request.form.get("reminder_type", "Reminder")
    message = request.form.get("message", "").strip()

    if not order_id or not message:
        flash("Order and message are required.", "warning")
        return redirect(url_for("reminders"))

    conn = get_conn()
    conn.execute("""
        INSERT INTO reminders (order_id, reminder_type, message, status, sent_at, created_at)
        VALUES (?,?,?,?,?,?)
    """, (
        order_id,
        reminder_type,
        message,
        "Sent",
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    conn.commit()
    conn.close()
    log_action("sms_reminder_stub", f"order_id={order_id}, type={reminder_type}")
    flash("Reminder saved. Connect SMS API here to send real SMS.", "success")
    return redirect(url_for("reminders"))


@app.route("/settings", methods=["GET", "POST"])
@require_roles("admin")
def settings():
    conn = get_conn()
    s = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    if request.method == "POST":
        shop_name = request.form.get("shop_name", "").strip()
        phone = request.form.get("phone", "").strip()
        whatsapp = request.form.get("whatsapp", "").strip()
        address = request.form.get("address", "").strip()
        accent_color = request.form.get("accent_color", "#00aeea").strip()
        logo_path = request.form.get("logo_path", "").strip()

        conn.execute("""
            UPDATE settings
            SET shop_name=?, phone=?, whatsapp=?, address=?, accent_color=?, logo_path=?
            WHERE id = 1
        """, (shop_name, phone, whatsapp, address, accent_color, logo_path))
        conn.commit()
        conn.close()
        log_action("settings_update", "shop settings updated")
        flash("Settings updated.", "success")
        return redirect(url_for("settings"))
    conn.close()
    return render_template("settings.html", settings=s)


@app.route("/export/orders.csv")
@require_roles("admin", "sales")
def export_orders():
    conn = get_conn()
    rows = conn.execute("""
        SELECT o.order_no, c.name AS customer_name, c.phone, o.dress_type, o.total_amount, o.advance_amount,
               o.balance_amount, o.delivery_date, o.status, o.priority, o.assigned_to, o.notes
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        ORDER BY o.id DESC
    """).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Order No", "Customer", "Phone", "Dress Type", "Total", "Advance", "Balance", "Delivery", "Status", "Priority", "Assigned To", "Notes"])
    for r in rows:
        writer.writerow([r[k] for k in r.keys()])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=esadi_tailors_orders.csv"}
    )


@app.route("/live-check")
def live_check():
    conn = get_conn()
    try:
        counts = {}
        for table in ("customers", "measurements", "orders", "payments", "reminders"):
            try:
                counts[table] = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"]
            except Exception:
                counts[table] = "not ready"
    finally:
        conn.close()
    return render_template_string("""
<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<meta http-equiv='refresh' content='5'><title>Esadi Live Check</title>
<style>body{font-family:Arial;background:#0b0d10;color:#fff;padding:24px}.box{background:#151922;border:1px solid #333;border-radius:18px;padding:18px;margin:12px 0}code{color:#00aeea;word-break:break-all}.ok{color:#22c55e;font-weight:800}</style></head>
<body><h1>Esadi Tailors Live Check</h1><div class='box'><div class='ok'>Auto refresh: 5 seconds</div><p>Server time: <b>{{ now }}</b></p><p>Database path:<br><code>{{ db_path }}</code></p></div>
<div class='box'><h2>Record counts</h2>{% for k,v in counts.items() %}<p>{{ k }}: <b>{{ v }}</b></p>{% endfor %}</div>
<p>System and TV windows must show the same database path. If this page count changes after adding an order, live data is connected correctly.</p></body></html>
    """, now=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), db_path=str(DB_PATH), counts=counts)


@app.route("/bootstrap-db")
def bootstrap_db():
    # one-time manual fallback route; harmless if visited
    init_db()
    return "Database initialized."


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(debug=False, host="0.0.0.0", port=port, use_reloader=False)
