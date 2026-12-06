"""Entrega de alertas a un chat de Telegram configurado por el equipo."""
import json
import os
import threading
import urllib.error
import urllib.request

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()


def init_db(get_conn):
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS telegram_envios (
                alerta_id INTEGER PRIMARY KEY REFERENCES alertas(id),
                chat_id TEXT NOT NULL,
                texto TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'pendiente',
                mensaje_id INTEGER
            )
        """)
        conn.execute("UPDATE telegram_envios SET estado = 'sin confirmar' WHERE estado = 'procesando'")


def enqueue(conn, alert_id, zone, risk, message):
    if not TOKEN or not CHAT_ID:
        return "sin configurar"
    text = f"SAT Panambí\nZona: {zone}\nRiesgo: {risk}\n{message}"
    conn.execute(
        "INSERT OR IGNORE INTO telegram_envios (alerta_id, chat_id, texto) VALUES (?, ?, ?)",
        (alert_id, CHAT_ID, text[:4000]),
    )
    return "pendiente"


def send_message(chat_id, text):
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            result = json.load(response)
        if result.get("ok") and result.get("result", {}).get("message_id") is not None:
            return "enviado", result["result"]["message_id"]
        return "falló", None
    except urllib.error.HTTPError as error:
        print(f"Telegram: la API respondió HTTP {error.code}.", flush=True)
        return ("falló" if 400 <= error.code < 500 else "sin confirmar"), None
    except (OSError, ValueError):
        print("Telegram: no se pudo confirmar la respuesta de la API.", flush=True)
        return "sin confirmar", None


def deliver_next(base):
    with base.get_conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""
            SELECT alerta_id, chat_id, texto FROM telegram_envios
            WHERE estado = 'pendiente' ORDER BY alerta_id LIMIT 1
        """).fetchone()
        if not row:
            return False
        conn.execute("UPDATE telegram_envios SET estado = 'procesando' WHERE alerta_id = ?",
                     (row["alerta_id"],))
    status, message_id = send_message(row["chat_id"], row["texto"])
    with base.get_conn() as conn:
        conn.execute("UPDATE telegram_envios SET estado = ?, mensaje_id = ? WHERE alerta_id = ?",
                     (status, message_id, row["alerta_id"]))
        if status == "enviado":
            conn.execute("UPDATE alertas SET notificados = 1 WHERE id = ?", (row["alerta_id"],))
        base.insert_history(
            conn, "Notificación Telegram", f"Telegram: {status} · alerta #{row['alerta_id']}",
            "Destino: chat configurado", badge=status.upper(),
        )
    return True


def start_worker(base):
    if not TOKEN or not CHAT_ID:
        print("Telegram: sin configurar. Definí TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID.", flush=True)
        return

    def run():
        interval = threading.Event()
        while True:
            try:
                if deliver_next(base):
                    continue
            except Exception:
                # No registrar errores que puedan incluir la URL con el token.
                print("Telegram: error al procesar la cola.", flush=True)
            interval.wait(2)

    threading.Thread(target=run, name="telegram-sat", daemon=True).start()
    print("Telegram: servicio de envío iniciado.", flush=True)
