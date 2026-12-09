# CUY6142 · Evaluación (práctica Forma A)

Integrantes: Abiatar Ramirez y Martín Chandía.

| Carpeta | Contenido |
|---|---|
| `parte2_jitsi/` | Script de instalación de Jitsi Meet en Ubuntu (EC2) |
| `parte3_python/` | Script con menú para Webex: crear sala, agregar usuario y enviar mensaje |
| `parte3_postman/` | Colección de Postman para el bot `bot_abiatar_ramirez` y la sala `ramirez_chandia` |
| `parte3_widget/sitio/` | Sitio de prueba con el widget de Webex y videollamada |

## Script Python

```bash
cd parte3_python
pip3 install -r requirements.txt
cp .env.ejemplo .env   # pegar el token en WEBEX_TOKEN
python3 webex_menu.py
```

El archivo `.env` no se sube al repositorio.
