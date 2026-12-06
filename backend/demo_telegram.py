"""Arranca el SAT local para probar Telegram en un grupo privado."""
from getpass import getpass
import os
from pathlib import Path
import re
import socket
import subprocess
import sys

import chat_telegram

ROOT = Path(__file__).resolve().parent.parent
PORT = 3076


def main():
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", PORT))
        except OSError:
            sys.exit(f"El puerto {PORT} está en uso. Cerrá la otra demo de Telegram.")

    print("En el grupo privado enviá /panambi@NombreDeTuBot antes de continuar.")
    token = getpass("Pegá el token de BotFather (queda oculto): ").strip()
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
        sys.exit("El token no tiene el formato de BotFather.")
    os.environ["TELEGRAM_BOT_TOKEN"] = token
    chat_telegram.main()

    chat_id = input("Pegá solo el número del ID del grupo, incluido el signo menos: ").strip()
    if not re.fullmatch(r"-[0-9]+", chat_id):
        sys.exit("Ingresá el ID numérico de un grupo de Telegram.")

    env = {
        **os.environ,
        "TELEGRAM_CHAT_ID": chat_id,
        "SAT_BIND_HOST": "127.0.0.1",
        "PORT": str(PORT),
        "SAT_DATA_DIR": str(ROOT / "backend" / "database" / "telegram-demo"),
        "SAT_UPLOAD_DIR": str(ROOT / "uploads" / "telegram-demo"),
        "TURNSTILE_SITE_KEY": "1x00000000000000000000AA",
        "TURNSTILE_SECRET_KEY": "1x0000000000000000000000000000000AA",
    }
    print(f"Abrí http://127.0.0.1:{PORT}. La demo usa una base de ensayo separada.", flush=True)
    try:
        return subprocess.call(
            [sys.executable, "-u", str(ROOT / "backend" / "server_testing_final.py")],
            cwd=ROOT,
            env=env,
        )
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
