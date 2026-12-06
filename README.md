# Sistema de Alerta Temprana de Inundaciones — Panambí

Aplicación web del Grupo 11 para Ingeniería de Software I. Incluye frontend HTML/CSS/JavaScript y backend en Python con persistencia SQLite.

## Funcionalidades de esta versión

- Login de operadores autorizados.
- Panel principal de Defensa Civil.
- Simulación de sensores y visualización del nivel del río.
- Alertas automáticas y alertas manuales.
- Validación y rechazo de alertas.
- Reporte público de incidencias vecinales.
- Imagen opcional en incidencias.
- Gestión de contactos.
- Administración de usuarios.
- Historial de eventos.
- Mapa de Panambí con OpenStreetMap/Leaflet.
- Backend y frontend servidos desde el mismo dominio.

Los sensores son simulados. El SAT puede enviar avisos reales a un grupo de Telegram mediante un bot configurado por el equipo.

## Ejecutar localmente

Requiere Python 3.

```bash
python backend/server_testing_final.py
```

Después abrir:

```text
http://localhost:3000
```

También se puede usar:

```bash
npm start
```

El `package.json` solamente llama al servidor Python; no hay dependencias Node necesarias para ejecutar el sistema.

## Avisos por Telegram

1. Creá un bot con BotFather, agregalo a un grupo privado y dale permiso para enviar mensajes.
2. Enviá `/panambi@NombreDeTuBot` en el grupo y ejecutá `iniciar-telegram.bat` en Windows. El asistente pide el token de forma oculta y abre una instancia con una base de ensayo separada.
3. Emití una alerta manual de prueba y verificá que llegue al grupo y aparezca como «Telegram: enviado» en el historial.

Para usar el bot con el arranque habitual, definí `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` en el entorno del servidor antes de iniciarlo. El bot envía las alertas manuales y las alertas aprobadas que solicitan notificación al grupo configurado. La [guía de entrega](LEEME-ENTREGA.md) detalla cómo obtener el ID del grupo y configurar el servicio en Render.

### Inicio automático en Windows

Guardá `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` en **Editar las variables de entorno de tu cuenta**. En el ID del grupo, incluí el signo menos. Windows cargará esos valores al iniciar sesión.

Presioná **Win + R**, escribí `shell:startup` y creá allí un acceso directo al archivo `iniciar.bat` del proyecto. Cerrá sesión y volvé a entrar para probarlo. Cuando el servidor arranque, abrí `http://localhost:3000`.

## Usuarios de prueba

### Defensa Civil

```text
Usuario: dcivil.panambi
Contraseña: admin123
```

### Administrador

```text
Usuario: admin
Contraseña: admin
```

Estas credenciales son únicamente datos de demostración del prototipo.

## Base de datos

La base se crea automáticamente al iniciar el servidor:

```text
backend/database/sat_inundaciones.sqlite
```

La base generada no se versiona en Git. Si el archivo no existe, el backend crea las tablas y carga datos iniciales.

Tablas principales:

- `usuarios`
- `contactos`
- `mediciones`
- `alertas`
- `incidencias`
- `historial`

## API principal

```text
GET    /api/health
POST   /api/auth/login
GET    /api/dashboard
GET    /api/usuarios
POST   /api/usuarios
DELETE /api/usuarios/:id
GET    /api/contactos
GET    /api/contactos/destinatarios?zona=Ribera%20Norte
POST   /api/contactos
PUT    /api/contactos/:id
DELETE /api/contactos/:id
GET    /api/historial
GET    /api/alertas?estado=Pendiente
POST   /api/incidencias
POST   /api/alertas/manuales
POST   /api/alertas/accion
```

## Publicación online

El proyecto incluye `render.yaml` para publicarlo como Web Service en Render desde un repositorio de GitHub.

Guía paso a paso:

**[DEPLOY_RENDER.md](DEPLOY_RENDER.md)**

La configuración de Render es:

```text
Build Command: python -m compileall backend
Start Command: python backend/server_testing_final.py
Health Check: /api/health
```

Render define la variable `PORT` automáticamente y el backend ya la utiliza.

## Persistencia en hosting

Por defecto se usa SQLite dentro del filesystem del servicio. Se pueden redirigir los datos mediante:

```text
SAT_DATA_DIR
SAT_UPLOAD_DIR
```

Esto permite apuntar a un almacenamiento persistente sin cambiar el código. Para una versión de producción también es recomendable migrar la persistencia a PostgreSQL y reforzar autenticación/autorización del backend.

## Estructura

```text
.
├── backend/
│   ├── database/
│   └── server.py
├── css/
├── js/
├── uploads/
│   └── incidencias/
├── index.html
├── render.yaml
├── requirements.txt
├── package.json
└── DEPLOY_RENDER.md
```
#Para bot de telegram
9132796171:AAH1unhDPKXIS_QpRYaFgvwG3EGuCXQPnvg
-5531760204
