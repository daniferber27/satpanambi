# Montar SAT Panambí en Render

## Preparar GitHub

El ZIP de entrega contiene el repositorio Git y su historial local. Descomprimilo, creá un repositorio privado vacío en tu cuenta de GitHub y abrí una terminal en la carpeta donde están index.html y render.yaml.

    git status
    git remote add origin https://github.com/TU-CUENTA/TU-REPOSITORIO.git
    git push -u origin main

## Crear el servicio web

1. En Render, conectá GitHub y creá un Blueprint desde el repositorio. El archivo render.yaml configura un servicio Python, el arranque con `python backend/server_testing_final.py` y la comprobación `/api/health`.
2. Cargá `SAT_ADMIN_PASSWORD` y `SAT_OPERATOR_PASSWORD` como secretos. Usá contraseñas distintas de las de la demo y de al menos 12 caracteres. Las cuentas iniciales son `admin` y `dcivil.panambi`.
3. Creá un widget en Cloudflare Turnstile para el dominio asignado por Render. Cargá `TURNSTILE_SITE_KEY` y `TURNSTILE_SECRET_KEY` y volvé a desplegar. El servidor público exige claves reales.
4. Para habilitar avisos, agregá `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` como variables del servicio. La web funciona sin ellas y el historial indica «Telegram sin configurar». El responsable del bot puede probar en un grupo privado con `iniciar-telegram.bat` antes de agregarlas a Render.
5. Comprobá que la URL pública cargue y que `/api/health` responda `{"ok": true}`. Probá el portal vecinal con datos ficticios y el panel de personal con su propia cuenta.

## Conservar los datos

SQLite se crea durante el arranque. Si querés conservar usuarios, incidencias y adjuntos entre despliegues, montá un disco persistente en /var/data y configurá:

    SAT_DATA_DIR=/var/data/database
    SAT_UPLOAD_DIR=/var/data/uploads/incidencias

El plan gratuito de Render usa almacenamiento efímero. El plan con disco persistente tiene costo. Mantené una sola instancia mientras uses SQLite. Las mediciones del tablero son simuladas y el sitio ofrece un enlace de consulta a Prefectura.

- [Render Blueprints](https://render.com/docs/blueprint-spec)
- [Discos persistentes en Render](https://render.com/docs/disks)
- [Dominios de Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/additional-configuration/hostname-management/)
