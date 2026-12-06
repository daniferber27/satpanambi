"""Muestra el ID del grupo donde se escribió /panambi luego de agregar el bot."""
import json
import os
import sys
import urllib.request


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        sys.exit("Definí TELEGRAM_BOT_TOKEN en esta terminal.")
    try:
        with urllib.request.urlopen(
            f"https://api.telegram.org/bot{token}/getUpdates", timeout=10
        ) as response:
            result = json.load(response)
    except (OSError, ValueError):
        sys.exit("No se pudo consultar Telegram. Verificá el token y que el bot no use webhook.")
    chat_ids = set()
    for update in result.get("result", []):
        msg = update.get("message", {})
        chat = msg.get("chat", {})
        command = msg.get("text", "").split(maxsplit=1)
        if (chat.get("type") in {"group", "supergroup"} and command
                and command[0].split("@", 1)[0] == "/panambi"):
            chat_ids.add(chat["id"])
    for chat_id in sorted(chat_ids):
        print(f"TELEGRAM_CHAT_ID={chat_id}")
    if not chat_ids:
        sys.exit("Agregá el bot al grupo y enviá /panambi@NombreDelBot. Volvé a ejecutar el comando.")


if __name__ == "__main__":
    main()
