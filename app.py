import json
import os
import sqlite3
from datetime import datetime
from flask import Flask, jsonify, request, render_template

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "fibrafield.db"))

DEFAULT_CREWS = [
    {"id": "c1", "name": "1. Kluivert y Daniel Siso", "zones": ["SANTA CRUZ"], "pin": "1111"},
    {"id": "c2", "name": "2. Ramón y Drilo", "zones": ["SISIPA"], "pin": "2222"},
    {"id": "c3", "name": "3. Mora y Luis", "zones": ["SISIPA"], "pin": "3333"},
]

DEFAULT_ORDERS = []


def get_db():
    db_dir = os.path.dirname(os.path.abspath(DB_PATH))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS crews (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            zones_json TEXT NOT NULL,
            pin TEXT DEFAULT ''
        )
    """)
    cols = [r[1] for r in cur.execute("PRAGMA table_info(crews)").fetchall()]
    if "pin" not in cols:
        cur.execute("ALTER TABLE crews ADD COLUMN pin TEXT DEFAULT ''")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            code TEXT NOT NULL,
            date TEXT NOT NULL,
            type TEXT NOT NULL,
            crewId TEXT NOT NULL,
            zone TEXT NOT NULL,
            client TEXT NOT NULL,
            lastName TEXT DEFAULT '',
            cedula TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            email TEXT DEFAULT '',
            address TEXT DEFAULT '',
            gps TEXT DEFAULT '',
            reference TEXT DEFAULT '',
            plan TEXT DEFAULT '',
            cost TEXT DEFAULT '',
            paymentMethod TEXT DEFAULT '',
            seller TEXT DEFAULT '',
            installDate TEXT DEFAULT '',
            installTime TEXT DEFAULT '',
            status TEXT DEFAULT 'Pendiente',
            nap TEXT DEFAULT '',
            port TEXT DEFAULT '',
            fiberMeters REAL DEFAULT 0,
            ontSerial TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT '',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    order_cols = [r[1] for r in cur.execute("PRAGMA table_info(orders)").fetchall()]
    if "gps" not in order_cols:
        cur.execute("ALTER TABLE orders ADD COLUMN gps TEXT DEFAULT ''")
    for col, typedef in [("lastName", "TEXT DEFAULT ''"), ("installDate", "TEXT DEFAULT ''"), ("installTime", "TEXT DEFAULT ''"), ("created_at", "TEXT DEFAULT ''")]:
        if col not in order_cols:
            cur.execute(f"ALTER TABLE orders ADD COLUMN {col} {typedef}")

    cur.execute("SELECT COUNT(*) FROM crews")
    if cur.fetchone()[0] == 0:
        for c in DEFAULT_CREWS:
            cur.execute(
                "INSERT INTO crews (id, name, zones_json, pin) VALUES (?, ?, ?, ?)",
                (c["id"], c["name"], json.dumps(c["zones"], ensure_ascii=False), c["pin"]),
            )
    cur.execute("SELECT COUNT(*) FROM orders")
    if cur.fetchone()[0] == 0:
        for o in DEFAULT_ORDERS:
            upsert_order(cur, o)
    conn.commit()
    conn.close()


def auto_assign_crew_id(cur, zone_text, requested_crew=""):
    req = str(requested_crew or "").strip()
    if req:
        exists = cur.execute("SELECT id FROM crews WHERE id = ?", (req,)).fetchone()
        if exists:
            return req
    zone_norm = str(zone_text or "").strip().upper()
    if zone_norm:
        rows = cur.execute("SELECT id, zones_json FROM crews ORDER BY rowid ASC").fetchall()
        for r in rows:
            try:
                zones = [str(z).strip().upper() for z in json.loads(r["zones_json"] or "[]")]
            except Exception:
                zones = []
            if zone_norm in zones:
                return r["id"]
    first = cur.execute("SELECT id FROM crews ORDER BY rowid ASC LIMIT 1").fetchone()
    return first["id"] if first else "c1"


def upsert_order(cur, item):
    oid = str(item.get("id") or item.get("code") or f"ORD-{int(datetime.now().timestamp() * 1000)}").strip()
    code = str(item.get("code") or oid).strip()
    status = item.get("status") or item.get("estatus") or "Pendiente"
    meters = item.get("fiberMeters")
    if meters is None:
        meters = item.get("metros_fibra", 0)
    try:
        meters_val = max(0.0, float(meters or 0))
    except (ValueError, TypeError):
        meters_val = 0.0

    zone_val = str(item.get("zone") or item.get("zona") or "GENERAL").strip().upper() or "GENERAL"
    crew_val = auto_assign_crew_id(cur, zone_val, item.get("crewId") or item.get("cuadrilla") or "")

    existing = cur.execute("SELECT created_at FROM orders WHERE id = ?", (oid,)).fetchone()
    created_at = (
        str(item.get("created_at") or item.get("createdAt") or "").strip()
        or (existing["created_at"] if existing and existing["created_at"] else "")
        or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    cur.execute("""
        INSERT INTO orders (
            id, code, date, type, crewId, zone, client, lastName, cedula, phone, email,
            address, gps, reference, plan, cost, paymentMethod, seller, installDate, installTime, status,
            nap, port, fiberMeters, ontSerial, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE SET
            code=excluded.code, date=excluded.date, type=excluded.type,
            crewId=excluded.crewId, zone=excluded.zone, client=excluded.client,
            lastName=excluded.lastName, cedula=excluded.cedula, phone=excluded.phone, email=excluded.email,
            address=excluded.address, gps=excluded.gps, reference=excluded.reference,
            plan=excluded.plan, cost=excluded.cost, paymentMethod=excluded.paymentMethod,
            seller=excluded.seller, installDate=excluded.installDate, installTime=excluded.installTime,
            status=excluded.status, nap=excluded.nap,
            port=excluded.port, fiberMeters=excluded.fiberMeters, ontSerial=excluded.ontSerial,
            notes=excluded.notes,
            created_at=CASE WHEN orders.created_at != '' THEN orders.created_at ELSE excluded.created_at END,
            updated_at=CURRENT_TIMESTAMP
    """, (
        oid,
        code,
        str(item.get("date") or item.get("fecha") or datetime.now().strftime("%Y-%m-%d")),
        str(item.get("type") or item.get("tipo") or "Instalación"),
        crew_val,
        zone_val,
        str(item.get("client") or item.get("cliente") or "Cliente"),
        str(item.get("lastName") or item.get("apellido") or ""),
        str(item.get("cedula") or ""),
        str(item.get("phone") or item.get("telefono") or ""),
        str(item.get("email") or item.get("correo") or ""),
        str(item.get("address") or item.get("direccion") or ""),
        str(item.get("gps") or ""),
        str(item.get("reference") or item.get("referencia") or ""),
        str(item.get("plan") or ""),
        str(item.get("cost") or item.get("costo") or ""),
        str(item.get("paymentMethod") or item.get("metodo_pago") or ""),
        str(item.get("seller") or item.get("vendedor") or ""),
        str(item.get("installDate") or item.get("fecha_instalacion") or ""),
        str(item.get("installTime") or item.get("hora_instalacion") or ""),
        str(status),
        str(item.get("nap") or ""),
        str(item.get("port") or item.get("puerto") or ""),
        meters_val,
        str(item.get("ontSerial") or item.get("serial_ont") or ""),
        str(item.get("notes") or item.get("observaciones") or ""),
        created_at,
    ))


@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state", methods=["GET"])
def get_state():
    conn = get_db()
    crew_rows = conn.execute("SELECT id, name, zones_json, pin FROM crews ORDER BY rowid ASC").fetchall()
    order_rows = conn.execute(
        "SELECT * FROM orders ORDER BY zone ASC, created_at ASC, rowid ASC"
    ).fetchall()
    conn.close()

    crews = [
        {
            "id": r["id"],
            "name": r["name"],
            "zones": json.loads(r["zones_json"]),
            "pin": r["pin"] or ""
        }
        for r in crew_rows
    ]
    orders = [dict(r) for r in order_rows]
    return jsonify({"crews": crews, "orders": orders})


@app.route("/api/orders", methods=["POST"])
def save_orders():
    payload = request.get_json(force=True)
    items = payload if isinstance(payload, list) else payload.get("orders", [payload])
    conn = get_db()
    cur = conn.cursor()
    for item in items:
        upsert_order(cur, item)
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "count": len(items)})


@app.route("/api/orders/<order_id>", methods=["PATCH"])
def patch_order(order_id):
    data = request.get_json(force=True)
    field_map = {
        "code": "code",
        "date": "date",
        "type": "type",
        "status": "status",
        "estatus": "status",
        "client": "client",
        "lastName": "lastName",
        "cedula": "cedula",
        "phone": "phone",
        "email": "email",
        "address": "address",
        "gps": "gps",
        "reference": "reference",
        "plan": "plan",
        "cost": "cost",
        "paymentMethod": "paymentMethod",
        "seller": "seller",
        "installDate": "installDate",
        "installTime": "installTime",
        "nap": "nap",
        "port": "port",
        "puerto": "port",
        "fiberMeters": "fiberMeters",
        "metros_fibra": "fiberMeters",
        "ontSerial": "ontSerial",
        "serial_ont": "ontSerial",
        "notes": "notes",
        "observaciones": "notes",
        "zone": "zone",
        "zona": "zone",
        "crewId": "crewId",
    }
    sets, vals = [], []
    for k, col in field_map.items():
        if k in data:
            sets.append(f"{col} = ?")
            if col == "fiberMeters":
                try:
                    vals.append(max(0.0, float(data[k] or 0)))
                except (ValueError, TypeError):
                    vals.append(0.0)
            elif col == "zone":
                vals.append(str(data[k] or "").strip().upper())
            else:
                vals.append(str(data[k] if data[k] is not None else ""))
    if not sets:
        return jsonify({"ok": False}), 400
    vals.append(order_id)
    conn = get_db()
    conn.execute(f"UPDATE orders SET {', '.join(sets)}, updated_at=CURRENT_TIMESTAMP WHERE id = ?", vals)
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/orders/<order_id>", methods=["DELETE"])
def remove_order(order_id):
    conn = get_db()
    conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/crews", methods=["POST"])
def create_crew():
    data = request.get_json(force=True)
    name = str(data.get("name") or "").strip()
    zones = data.get("zones") or []
    if isinstance(zones, str):
        zones = [z.strip().upper() for z in zones.split(",") if z.strip()]
    else:
        zones = [str(z).strip().upper() for z in zones if str(z).strip()]
    pin = str(data.get("pin") or "").strip()
    if not name:
        return jsonify({"ok": False, "error": "El nombre del grupo es obligatorio"}), 400
    conn = get_db()
    cur = conn.cursor()
    existing_ids = {r[0] for r in cur.execute("SELECT id FROM crews").fetchall()}
    n = 1
    while f"c{n}" in existing_ids:
        n += 1
    crew_id = f"c{n}"
    if not pin:
        pin = str(n) * 4
    cur.execute(
        "INSERT INTO crews (id, name, zones_json, pin) VALUES (?, ?, ?, ?)",
        (crew_id, name, json.dumps(zones, ensure_ascii=False), pin),
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "crew": {"id": crew_id, "name": name, "zones": zones, "pin": pin}})


@app.route("/api/crews/<crew_id>", methods=["DELETE"])
def delete_crew(crew_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM crews")
    if cur.fetchone()[0] <= 1:
        conn.close()
        return jsonify({"ok": False, "error": "Debe existir al menos un grupo"}), 400
    cur.execute("DELETE FROM crews WHERE id = ?", (crew_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/zones", methods=["POST"])
def update_zones():
    data = request.get_json(force=True)
    conn = get_db()
    cur = conn.cursor()
    if isinstance(data, dict) and isinstance(data.get("crews"), list):
        incoming_ids = []
        for c in data["crews"]:
            cid = str(c.get("id") or "").strip()
            if not cid:
                continue
            incoming_ids.append(cid)
            name = str(c.get("name") or cid).strip()
            zones = c.get("zones") or []
            if isinstance(zones, str):
                zones = [z.strip().upper() for z in zones.split(",") if z.strip()]
            else:
                zones = [str(z).strip().upper() for z in zones if str(z).strip()]
            pin = str(c.get("pin") or "").strip()
            existing = cur.execute("SELECT pin FROM crews WHERE id = ?", (cid,)).fetchone()
            final_pin = pin if pin else (existing["pin"] if existing else "")
            cur.execute(
                "INSERT INTO crews (id, name, zones_json, pin) VALUES (?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET name=excluded.name, zones_json=excluded.zones_json, pin=excluded.pin",
                (cid, name, json.dumps(zones, ensure_ascii=False), final_pin),
            )
        if data.get("replace") and incoming_ids:
            placeholders = ",".join("?" * len(incoming_ids))
            cur.execute(f"DELETE FROM crews WHERE id NOT IN ({placeholders})", incoming_ids)
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/load-today", methods=["POST"])
def load_today():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM orders")
    cur.execute("DELETE FROM crews")
    for c in DEFAULT_CREWS:
        cur.execute(
            "INSERT INTO crews (id, name, zones_json, pin) VALUES (?, ?, ?, ?)",
            (c["id"], c["name"], json.dumps(c["zones"], ensure_ascii=False), c["pin"]),
        )
    for o in DEFAULT_ORDERS:
        upsert_order(cur, o)
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"WELLCOMM OPS v8 corriendo en http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
