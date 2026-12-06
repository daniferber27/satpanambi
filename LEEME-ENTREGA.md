# SAT Panambí · Entrega de Ingeniería de Software I

## Ensayo local en Windows

1. Descomprimí el ZIP y ejecutá iniciar-demo.bat con Python 3 instalado.
2. Abrí [SAT Panambí](http://127.0.0.1:3075). Usá exclusivamente datos ficticios. Las claves de prueba de Turnstile requieren acceso a Internet.
3. Abrí **Portal vecinal → Crear cuenta vecinal**. Usá un DNI ficticio de 7 u 8 dígitos y un correo de ejemplo. Entrá por el Portal vecinal con correo, usuario o DNI y tu contraseña. Completá el CAPTCHA y enviá un reporte. Anotá el código.
4. Volvé a reportar de inmediato para mostrar el intervalo mínimo. Cerrá sesión.
5. Ingresá como operador con dcivil.panambi / admin123. Buscá el reporte en Validar alertas, validalo y consultá el historial. El modo de ensayo deja Telegram sin configurar.

SQLite conserva los datos del ensayo en backend/database/demo. Las mediciones del tablero se simulan cada cinco minutos. El enlace de Prefectura en el inicio permite consultar la fuente de referencia.

## Conectar un bot en un grupo privado de prueba

En Windows, ejecutá **iniciar-telegram.bat** después de crear el bot, agregarlo al grupo privado y enviar `/panambi@NombreDeTuBot`. El asistente pide el token sin mostrarlo, busca el ID del grupo y levanta la web en **http://127.0.0.1:3076** con una base de ensayo separada. Usá solo datos ficticios. Las cuentas creadas en el ensayo de 3075 pertenecen a su propia base.

### Configuración manual

1. Creá un bot con [@BotFather](https://t.me/BotFather) y guardá el token como variable de entorno TELEGRAM_BOT_TOKEN del servidor. Agregá el bot al grupo con permiso para escribir.
2. En el grupo enviá /panambi@NombreDelBot. En una terminal que tenga TELEGRAM_BOT_TOKEN ejecutá **python backend/chat_telegram.py**. Usá el ID que devuelve como TELEGRAM_CHAT_ID. Si aparecen varios, repetí con un bot dedicado al grupo de ensayo.
3. Definí las variables de la sección siguiente y ejecutá **python backend/server_testing_final.py** en esa misma terminal. Para ensayo local con bot, conservá SAT_BIND_HOST en 127.0.0.1, usá un chat privado e ingresá una alerta identificada como prueba. El envío incluye área, riesgo, identificador de alerta y texto operativo. Para reportes vecinales el texto es una referencia sin DNI, nombre, descripción ni adjunto.
4. Confirmá el mensaje en Telegram y el evento «Telegram: enviado» en el historial. El contador registra un chat, no la cantidad de personas que leyeron el aviso. Una espera agotada queda como «sin confirmar». Revisá el chat antes de una nueva emisión para evitar duplicados.

## Publicar en Render

Para el paso a paso del servidor y las variables de entorno, consultá [DEPLOY_RENDER.md](DEPLOY_RENDER.md).

Subí esta carpeta a un repositorio propio o autorizado y creá un Blueprint con render.yaml. En Render, cargá TURNSTILE_SITE_KEY, TURNSTILE_SECRET_KEY, SAT_ADMIN_PASSWORD, SAT_OPERATOR_PASSWORD y las dos variables de Telegram. Configurá el dominio público de Render en el widget de Turnstile. Elegí contraseñas operativas distintas de las de demostración, de al menos 12 caracteres. El despliegue utiliza **python backend/server_testing_final.py** y comprueba **/api/health**.

Para conservar datos y adjuntos entre reemplazos del servicio, montá un disco persistente y definí **SAT_DATA_DIR=/var/data/database** y **SAT_UPLOAD_DIR=/var/data/uploads/incidencias**. La opción gratuita de Render carece de disco persistente. Para una demostración normal resulta suficiente el montaje local. Usá una sola instancia con SQLite y el proceso de Telegram.

La pantalla de emisión manual conserva el directorio y los filtros de contactos de la versión anterior como referencia operativa. El nuevo canal envía al chat configurado. El sistema actual no realiza envíos individuales por esos filtros.

- [Turnstile · claves de prueba](https://developers.cloudflare.com/turnstile/troubleshooting/testing/)
- [Telegram · Bot API](https://core.telegram.org/bots/api#sendmessage)
- [Render · discos persistentes](https://render.com/docs/disks)
