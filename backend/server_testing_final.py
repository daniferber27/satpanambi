"""Entrada final para la versión entregada a testing.

Mantiene la frecuencia de mediciones cada 5 minutos y agrega la capa de seguridad
para reportes vecinales:
- registro obligatorio de vecinos con DNI y correo únicos;
- contraseñas de vecinos almacenadas con PBKDF2;
- Cloudflare Turnstile validado en backend;
- reportes sólo para vecinos autenticados;
- límite de frecuencia por vecino;
- el SAT recibe la medición del subsistema externo y no calibra precisión física.
"""

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from threading import Lock
import time
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from urllib.parse import urlparse

import telegram_notifications as telegram
import server_testing as previous
import server_rf11 as auth_layer

base = previous.base
SENSOR_READING_INTERVAL_SECONDS = 5 * 60
_underlying_simulator = None

TURNSTILE_SITE_KEY = str(os.environ.get("TURNSTILE_SITE_KEY") or "").strip()
TURNSTILE_SECRET_KEY = str(os.environ.get("TURNSTILE_SECRET_KEY") or "").strip()
REPORT_LIMIT = 3
REPORT_WINDOW_MINUTES = 30
REPORT_COOLDOWN_MINUTES = 2
REGISTRATION_LIMIT_PER_IP = 5
REGISTRATION_WINDOW_SECONDS = 60 * 60
_registration_attempts = {}
_registration_lock = Lock()


def _password_hash(password):
    salt = secrets.token_bytes(16)
    iterations = 210000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "pbkdf2_sha256$%d$%s$%s" % (
        iterations,
        salt.hex(),
        digest.hex(),
    )


def _password_matches(password, stored):
    stored = str(stored or "")
    if not stored.startswith("pbkdf2_sha256$"):
        return hmac.compare_digest(stored.encode("utf-8"), str(password or "").encode("utf-8"))
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$", 3)
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            str(password or "").encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(candidate.hex(), digest_hex)
    except Exception:
        return False


def _client_ip(handler):
    forwarded = str(handler.headers.get("X-Forwarded-For") or "").rsplit(",", 1)[-1].strip() if os.getenv("SAT_BIND_HOST") == "0.0.0.0" else ""
    return forwarded or str(handler.client_address[0] if handler.client_address else "")


def _turnstile_configured():
    return bool(TURNSTILE_SITE_KEY and TURNSTILE_SECRET_KEY)


def _verify_turnstile(token, remote_ip=""):
    if not _turnstile_configured():
        return False, "La protección CAPTCHA todavía no fue configurada en el servidor."
    token = str(token or "").strip()
    if not token:
        return False, "Complete la verificación CAPTCHA."

    body = urllib.parse.urlencode({
        "secret": TURNSTILE_SECRET_KEY,
        "response": token,
        "remoteip": remote_ip,
    }).encode("utf-8")
    try:
        request = urllib.request.Request(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data=body,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urllib.request.urlopen(request, timeout=8) as response:
            result = __import__("json").loads(response.read().decode("utf-8"))
        return (True, "") if bool(result.get("success")) else (False, "No se pudo validar el CAPTCHA. Intente nuevamente.")
    except Exception:
        return False, "No se pudo validar el CAPTCHA en este momento."


def _registration_allowed(ip):
    now = time.time()
    attempts = [t for t in _registration_attempts.get(ip, []) if now - t < REGISTRATION_WINDOW_SECONDS]
    if len(attempts) >= REGISTRATION_LIMIT_PER_IP:
        _registration_attempts[ip] = attempts
        return False
    attempts.append(now)
    _registration_attempts[ip] = attempts
    return True


def simulate_sensor_readings_every_five_minutes(conn):
    """Simula la llegada de datos ya procesados desde el subsistema externo.

    El SAT no corrige ni calibra la precisión física del sensor. Sólo recibe el
    nivel informado y aplica los umbrales de riesgo propios del sistema.
    """
    last = conn.execute("SELECT MAX(registrado_en) FROM mediciones").fetchone()[0]
    if last:
        elapsed = conn.execute(
            "SELECT CAST((julianday('now') - julianday(?)) * 86400 AS INTEGER)",
            (last,),
        ).fetchone()[0]
        if elapsed is not None and int(elapsed) < SENSOR_READING_INTERVAL_SECONDS:
            return

    if _underlying_simulator:
        return _underlying_simulator(conn)


def init_db():
    previous.init_db()
    telegram.init_db(base.get_conn)

    with base.get_conn() as conn:
        base.ensure_column(conn, "usuarios", "dni", "TEXT")
        base.ensure_column(conn, "usuarios", "email", "TEXT")
        base.ensure_column(conn, "usuarios", "zona", "TEXT")
        base.ensure_column(conn, "usuarios", "telefono", "TEXT")
        base.ensure_column(conn, "incidencias", "vecino_usuario_id", "INTEGER REFERENCES usuarios(id)")
        conn.execute("CREATE INDEX IF NOT EXISTS ix_incidencia_vecino_fecha ON incidencias(vecino_usuario_id, creada_en)")
        if os.getenv("SAT_BIND_HOST", "127.0.0.1") != "127.0.0.1":
            for account, key in (("admin", "SAT_ADMIN_PASSWORD"), ("dcivil.panambi", "SAT_OPERATOR_PASSWORD")):
                password = os.environ.get(key, "")
                if len(password) < 12 or password in {"admin", "admin123"}:
                    raise RuntimeError(f"Configure {key} con al menos 12 caracteres.")
                conn.execute("UPDATE usuarios SET password = ? WHERE usuario = ?",
                             (_password_hash(password), account))
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_usuarios_dni ON usuarios(dni) WHERE dni IS NOT NULL AND dni <> ''")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_usuarios_email ON usuarios(LOWER(email)) WHERE email IS NOT NULL AND email <> ''")

    global _underlying_simulator
    if _underlying_simulator is None:
        _underlying_simulator = base.simulate_sensor_readings
        base.simulate_sensor_readings = simulate_sensor_readings_every_five_minutes


class AppHandler(previous.AppHandler):
    def _admin_reset_password_value(self, password, role):
        if role == "Vecino":
            return _password_hash(password)
        return super()._admin_reset_password_value(password, role)

    _cached_json = None

    def read_json(self):
        if self._cached_json is not None:
            return self._cached_json
        self._cached_json = super().read_json()
        return self._cached_json

    def _require_session(self, admin=False):
        if not super()._require_session(admin=admin):
            return False
        if self.auth_user["rol"] == "Vecino" and urlparse(self.path).path not in {
            "/api/incidencias", "/api/auth/session",
        }:
            self.send_json({"ok": False, "error": "Acceso reservado al personal del SAT."}, 403)
            return False
        return True

    def _login_secure(self):
        data = self.read_json()
        usuario = str(data.get("usuario") or "").strip().lower()
        password = str(data.get("password") or "")
        portal = str(data.get("portal") or "")
        document = re.sub(r"[.\s-]", "", usuario)
        dni = document if re.fullmatch(r"[0-9]{7,8}", document) else None
        if not usuario or not password:
            return self.send_json({"ok": False, "error": "Debe ingresar usuario y contraseña."}, 400)

        with base.get_conn() as conn:
            row = conn.execute(
                """
                SELECT id, usuario, password, nombre, rol, dni, email, zona, telefono
                FROM usuarios
                WHERE activo = 1 AND (
                    LOWER(usuario) = ? OR (
                        ? = 'vecinos' AND rol = 'Vecino' AND (LOWER(email) = ? OR dni = ?)
                    )
                )
                ORDER BY CASE WHEN ? = 'vecinos' AND rol = 'Vecino' THEN 0 ELSE 1 END,
                         CASE WHEN LOWER(usuario) = ? THEN 0 ELSE 1 END
                LIMIT 1
                """,
                (usuario, portal, usuario, dni, portal, usuario),
            ).fetchone()

        if not row or not _password_matches(password, row["password"]):
            message = (
                "Revisá el correo, usuario o DNI y la contraseña de tu cuenta vecinal."
                if portal == "vecinos" else "Usuario o contraseña incorrectos."
            )
            return self.send_json({"ok": False, "error": message}, 401)

        if portal == "vecinos" and row["rol"] != "Vecino":
            return self.send_json({"ok": False, "error": "Esta cuenta debe entrar por Ingreso del personal."}, 403)
        if portal == "personal" and row["rol"] == "Vecino":
            return self.send_json({"ok": False, "error": "Esta cuenta debe entrar por el Portal vecinal."}, 403)

        user = dict(row)
        user.pop("password", None)
        token = auth_layer._new_session(user)
        return self.send_json({
            "ok": True,
            "user": user,
            "token": token,
            "expires_in": auth_layer.SESSION_TTL_SECONDS,
        })

    def _register_neighbor(self):
        data = self.read_json()
        ip = _client_ip(self)
        with _registration_lock:
            allowed = _registration_allowed(ip)
        if not allowed:
            return self.send_json({"ok": False, "error": "Se alcanzó el límite temporal de registros desde esta conexión. Intente más tarde."}, 429)

        valid_captcha, captcha_error = _verify_turnstile(data.get("turnstileToken"), ip)
        if not valid_captcha:
            return self.send_json({"ok": False, "error": captcha_error}, 400)

        nombre = re.sub(r"\s+", " ", str(data.get("nombre") or "").strip())
        dni = re.sub(r"\D", "", str(data.get("dni") or ""))
        email = str(data.get("email") or "").strip().lower()
        password = str(data.get("password") or "")
        zona = str(data.get("zona") or "").strip()
        telefono = str(data.get("telefono") or "").strip()

        if len(nombre) > 100 or len(email) > 160 or len(password) > 128 or len(zona) > 80:
            return self.send_json({"ok": False, "error": "Uno de los campos supera su longitud permitida."}, 400)
        if not nombre or not dni or not email or not password or not zona:
            return self.send_json({"ok": False, "error": "Nombre, DNI, correo, contraseña y zona son obligatorios."}, 400)
        if len(dni) not in (7, 8):
            return self.send_json({"ok": False, "error": "El DNI debe tener 7 u 8 números."}, 400)
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return self.send_json({"ok": False, "error": "Ingrese un correo electrónico válido."}, 400)
        if len(password) < 8:
            return self.send_json({"ok": False, "error": "La contraseña debe tener al menos 8 caracteres."}, 400)

        with base.get_conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM usuarios WHERE dni = ? LIMIT 1", (dni,)).fetchone():
                return self.send_json({"ok": False, "error": "Ya existe una cuenta asociada a ese DNI."}, 409)
            if conn.execute("SELECT 1 FROM usuarios WHERE LOWER(email) = ? OR LOWER(usuario) = ? LIMIT 1", (email, email)).fetchone():
                return self.send_json({"ok": False, "error": "Ya existe una cuenta asociada a ese correo."}, 409)

            cur = conn.execute(
                """
                INSERT INTO usuarios (usuario, password, nombre, rol, dni, email, zona, telefono)
                VALUES (?, ?, ?, 'Vecino', ?, ?, ?, ?)
                """,
                (email, _password_hash(password), nombre, dni, email, zona, telefono),
            )
            user_id = int(cur.lastrowid)
            base.insert_history(
                conn,
                "Usuario",
                "Registro de vecino",
                "Cuenta vecinal verificada por CAPTCHA · DNI único en SAT",
                badge="ALTA",
                zona=zona,
                riesgo="Verde",
            )

        return self.send_json({
            "ok": True,
            "message": "Registro completado. Ya puede iniciar sesión con su correo.",
            "userId": user_id,
        }, 201)

    def _authorize_neighbor_report(self, data):
        if not self._require_session(admin=False):
            return False

        user = self.auth_user or {}
        if str(user.get("rol") or "") != "Vecino":
            self.send_json({"ok": False, "error": "Los reportes vecinales sólo pueden enviarse desde una cuenta de vecino."}, 403)
            return False

        ip = _client_ip(self)
        valid_captcha, captcha_error = _verify_turnstile(data.get("turnstileToken"), ip)
        if not valid_captcha:
            self.send_json({"ok": False, "error": captcha_error}, 400)
            return False

        data["nombre"] = user.get("nombre") or ""
        data["dni"] = user.get("dni") or ""
        if not data["dni"]:
            self.send_json({"ok": False, "error": "La cuenta vecinal no tiene un DNI asociado."}, 403)
            return False
        return True

    def check_incident_quota(self, conn):
        user_id = self.auth_user["id"]
        recent = conn.execute(
            """SELECT count(*), max(creada_en) FROM incidencias
               WHERE vecino_usuario_id = ? AND creada_en > datetime('now', ?)""",
            (user_id, f"-{REPORT_WINDOW_MINUTES} minutes"),
        ).fetchone()
        if recent[0] >= REPORT_LIMIT:
            return f"Se permiten hasta {REPORT_LIMIT} reportes cada {REPORT_WINDOW_MINUTES} minutos."
        if recent[1] and conn.execute(
            "SELECT ? > datetime('now', ?)",
            (recent[1], f"-{REPORT_COOLDOWN_MINUTES} minutes"),
        ).fetchone()[0]:
            return f"Espere {REPORT_COOLDOWN_MINUTES} minutos entre reportes."
        return None

    def do_GET(self):
        if urlparse(self.path).path.startswith("/uploads/"):
            if not self._require_session():
                return

        path = urlparse(self.path).path
        if path == "/api/public-config":
            return self.send_json({
                "ok": True,
                "turnstileSiteKey": TURNSTILE_SITE_KEY,
                "turnstileConfigured": _turnstile_configured(),
                "reportLimit": REPORT_LIMIT,
                "reportWindowMinutes": REPORT_WINDOW_MINUTES,
            })
        return super().do_GET()

    def do_POST(self):
        self._cached_json = None
        path = urlparse(self.path).path

        if path in {"/api/alertas/accion", "/api/alertas/manuales"}:
            if not self._require_session():
                return
            if self.auth_user["rol"] not in {"Administrador", "Operador Defensa Civil", "Operador Municipalidad"}:
                return self.send_json({"ok": False, "error": "Se requiere un operador del SAT."}, 403)

        if path in {"/api/incidencias", "/api/vecinos/registro", "/api/auth/login"}:
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 <= length <= 5 * 1024 * 1024:
                    return self.send_json({"ok": False, "error": "Solicitud demasiado grande."}, 413)
                if not isinstance(self.read_json(), dict):
                    raise ValueError()
            except (ValueError, UnicodeError):
                return self.send_json({"ok": False, "error": "Solicitud JSON inválida."}, 400)

        if path == "/api/auth/login":
            return self._login_secure()

        if path == "/api/vecinos/registro":
            return self._register_neighbor()

        if path == "/api/incidencias":
            data = self.read_json()
            if not self._authorize_neighbor_report(data):
                return

            return super().do_POST()

        return super().do_POST()


if __name__ == "__main__":
    if os.getenv("SAT_BIND_HOST", "127.0.0.1") != "127.0.0.1" and (
        not _turnstile_configured() or TURNSTILE_SITE_KEY.startswith(("1x0000", "2x0000", "3x0000"))
    ):
        raise SystemExit("Para publicar configure claves reales de Cloudflare Turnstile.")
    init_db()
    bind = os.getenv("SAT_BIND_HOST", "127.0.0.1")
    httpd = ThreadingHTTPServer((bind, base.PORT), AppHandler)
    telegram.start_worker(base)

    print(f"SAT Inundaciones escuchando en {bind}:{base.PORT}")
    print("Seguridad vecinal: registro, CAPTCHA y límites de reportes habilitados")
    print("Demostración: mediciones de sensores simuladas cada 5 minutos")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        httpd.server_close()
