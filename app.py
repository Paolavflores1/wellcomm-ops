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

DEFAULT_ORDERS = [
    {
        "id": "ORD-001", "code": "ORD-001", "date": "2026-12-07", "type": "Instalación",
        "crewId": "c1", "zone": "SANTA CRUZ", "client": "Marbys Lemus", "cedula": "16007342",
        "phone": "04123789923", "email": "Marbyslemus20@gamil.com", "address": "Final calle unión",
        "reference": "Preescolar indio baruta", "plan": "35$", "cost": "", "paymentMethod": "Pago móvil",
        "seller": "Kluivert Mejias", "status": "Pendiente", "nap": "", "port": "",
        "fiberMeters": 0, "ontSerial": "", "notes": "Video de la casa hasta el punto de referencia"
    },
    {
        "id": "ORD-002", "code": "ORD-002", "date": "2026-12-07", "type": "Instalación",
        "crewId": "c2", "zone": "SISIPA", "client": "Daryeli González", "cedula": "23950772",
        "phone": "04141021384", "email": "gonzalesdaryeli@gmail.com", "address": "Gavilán",
        "reference": "Colegio del peñon", "plan": "", "cost": "", "paymentMethod": "",
        "seller": "Kluivert Mejias", "status": "Pendiente", "nap": "", "port": "",
        "fiberMeters": 0, "ontSerial": "", "notes": "Video de la casa hasta el punto de referencia"
    },
    {
        "id": "ORD-003", "code": "ORD-003", "date": "2026-12-07", "type": "Instalación",
        "crewId": "c2", "zone": "SISIPA", "client": "Zulimar Marcano", "cedula": "17408047",
        "phone": "04128276765", "email": "Zulimarmarcano366@gmail.com", "address": "Gavilan sector Antolin",
        "reference": "El pozo de gavilan", "plan": "200 mbps", "cost": "", "paymentMethod": "",
        "seller": "Adriana Ascanio", "status": "Pendiente", "nap": "", "port": "",
        "fiberMeters": 0, "ontSerial": "", "notes": ""
    },
    {
        "id": "ORD-004", "code": "ORD-004", "date": "2026-12-07", "type": "Instalación",
        "crewId": "c2", "zone": "SISIPA", "client": "Mayker Bastidas", "cedula": "22359169",
        "phone": "04143890378", "email": "chinodj2020@gmail.com", "address": "Sisipa, sector copey",
        "reference": "Panadería de copey", "plan": "200mbps", "cost": "0$", "paymentMethod": "Divisas",
        "seller": "Valentina", "status": "Pendiente", "nap": "", "port": "",
        "fiberMeters": 0, "ontSerial": "", "notes": ""
    },
    {
        "id": "ORD-005", "code": "ORD-005", "date": "2026-12-07", "type": "Instalación",
        "crewId": "c3", "zone": "SISIPA", "client": "Miyorquis Salazar", "cedula": "16927814",
        "phone": "+584124736838", "email": "miyorquissalazar@gmail.com", "address": "Sisipa, Bucarito",
        "reference": "Callejón el Carmen", "plan": "200mbps", "cost": "0$ + el plan", "paymentMethod": "Pago móvil",
        "seller": "Valentina", "status": "Pendiente", "nap": "", "port": "",
        "fiberMeters": 0, "ontSerial": "", "notes": ""
    },
    {
        "id": "ORD-006", "code": "ORD-006", "date": "2026-12-07", "type": "Instalación",
        "crewId": "c3", "zone": "SISIPA", "client": "Sergio Manuel Morón Rivas", "cedula": "31229558",
        "phone": "04241883449", "email": "moronsergio75@gmail.com", "address": "Zona rural Gavilán, Carretera sisipa",
        "reference": "Sector San juan, frente al parquesito al lado de la cancha de bola", "plan": "200 mbps",
        "cost": "", "paymentMethod": "", "seller": "Adriana Ascanio", "status": "Pendiente",
        "nap": "", "port": "", "fiberMeters": 0, "ontSerial": "", "notes": ""
    },
]


def get_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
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
            cedula TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            email TEXT DEFAULT '',
            address TEXT DEFAULT '',
            reference TEXT DEFAULT '',
            plan TEXT DEFAULT '',
            cost TEXT DEFAULT '',
            paymentMethod TEXT DEFAULT '',
            seller TEXT DEFAULT '',
            status TEXT DEFAULT 'Pendiente',
            nap TEXT DEFAULT '',
            port TEXT DEFAULT '',
            fiberMeters REAL DEFAULT 0,
            ontSerial TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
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

    cur.execute("""
        INSERT INTO orders (
            id, code, date, type, crewId, zone, client, cedula, phone, email,
            address, reference, plan, cost, paymentMethod, seller, status,
            nap, port, fiberMeters, ontSerial, notes, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE SET
            code=excluded.code, date=excluded.date, type=excluded.type,
            crewId=excluded.crewId, zone=excluded.zone, client=excluded.client,
            cedula=excluded.cedula, phone=excluded.phone, email=excluded.email,
            address=excluded.address, reference=excluded.reference, plan=excluded.plan,
            cost=excluded.cost, paymentMethod=excluded.paymentMethod, seller=excluded.seller,
            status=excluded.status, nap=excluded.nap, port=excluded.port,
            fiberMeters=excluded.fiberMeters, ontSerial=excluded.ontSerial,
            notes=excluded.notes, updated_at=CURRENT_TIMESTAMP
    """, (
        oid,
        code,
        str(item.get("date") or item.get("fecha") or datetime.now().strftime("%Y-%m-%d")),
        str(item.get("type") or item.get("tipo") or "Instalación"),
        str(item.get("crewId") or item.get("cuadrilla") or "c1"),
        str(item.get("zone") or item.get("zona") or "GENERAL"),
        str(item.get("client") or item.get("cliente") or "Cliente"),
        str(item.get("cedula") or ""),
        str(item.get("phone") or item.get("telefono") or ""),
        str(item.get("email") or item.get("correo") or ""),
        str(item.get("address") or item.get("direccion") or ""),
        str(item.get("reference") or item.get("referencia") or ""),
        str(item.get("plan") or ""),
        str(item.get("cost") or item.get("costo") or ""),
        str(item.get("paymentMethod") or item.get("metodo_pago") or ""),
        str(item.get("seller") or item.get("vendedor") or ""),
        str(status),
        str(item.get("nap") or ""),
        str(item.get("port") or item.get("puerto") or ""),
        meters_val,
        str(item.get("ontSerial") or item.get("serial_ont") or ""),
        str(item.get("notes") or item.get("observaciones") or ""),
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
    order_rows = conn.execute("SELECT * FROM orders ORDER BY rowid ASC").fetchall()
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
        "cedula": "cedula",
        "phone": "phone",
        "email": "email",
        "address": "address",
        "reference": "reference",
        "plan": "plan",
        "cost": "cost",
        "paymentMethod": "paymentMethod",
        "seller": "seller",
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
    zones = data.get("zones") or ["GENERAL"]
    if isinstance(zones, str):
        zones = [z.strip() for z in zones.split(",") if z.strip()] or ["GENERAL"]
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
        for c in data["crews"]:
            zones = c.get("zones") or ["GENERAL"]
            pin = str(c.get("pin") or "").strip()
            cur.execute(
                "INSERT INTO crews (id, name, zones_json, pin) VALUES (?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET name=excluded.name, zones_json=excluded.zones_json, pin=CASE WHEN excluded.pin != '' THEN excluded.pin ELSE crews.pin END",
                (c["id"], c["name"], json.dumps(zones, ensure_ascii=False), pin),
            )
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
    print(f"WELLCOMM OPS corriendo en http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
