"""
webex_menu.py  ·  CUY6142 · Práctica ET (Forma A) · Parte 3, punto 4
---------------------------------------------------------------------
Script con MENÚ que usa la API REST de Webex para:
  1) Verificar el token (GET /people/me)
  2) Crear una sala            (POST /rooms)          -> IE 3 de la pauta
  3) Listar mis salas          (GET  /rooms)
  4) Agregar un usuario a la sala (POST /memberships) -> IE 4 de la pauta
  5) Enviar un mensaje personalizado (POST /messages) -> IE 4 de la pauta
  6) Ver los miembros de la sala (GET /memberships)
  0) Salir

Por qué un menú: la pauta da 100% solo si TODO está en un único script
con menú; scripts sueltos sin menú bajan a 60% / 30%.

Requisitos:
  pip install requests python-dotenv
Archivo .env (misma carpeta, NO se sube a GitHub):
  WEBEX_TOKEN=tu_token_personal_sin_Bearer
Si no hay .env, el script pide el token por teclado (sin mostrarlo).
"""

import getpass
import os
import sys

import requests

API = "https://webexapis.com/v1"

# Explicación en español de los códigos HTTP más comunes
ERRORES = {
    400: "Solicitud mal formada (revisa roomId, correo o texto).",
    401: "Token inválido o vencido (el personal dura 12 h): copia uno nuevo.",
    403: "Sin permiso para esa acción.",
    404: "No encontrado: el ID no existe o no eres miembro de la sala.",
    409: "Conflicto: esa persona ya es miembro de la sala.",
    429: "Demasiadas solicitudes: espera unos segundos.",
}


# ----------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------
def cargar_token():
    """Lee el token desde .env (o lo pide) y le quita 'Bearer ' si viene."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass  # sin python-dotenv igual funciona: se pide por teclado
    token = os.getenv("WEBEX_TOKEN", "").strip().strip('"')
    if not token:
        token = getpass.getpass("Pega tu token de Webex (no se mostrará): ").strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    return token


def api(metodo, recurso, token, **kwargs):
    """Llama a la API de Webex. Devuelve el JSON o None si hubo error."""
    url = "{}/{}".format(API, recurso)
    cabeceras = {"Authorization": "Bearer " + token}
    try:
        r = requests.request(metodo, url, headers=cabeceras, timeout=20, **kwargs)
    except requests.exceptions.RequestException as e:
        print("[ERROR] Sin conexión con Webex:", e)
        return None
    if r.ok:
        return r.json() if r.text else {}
    print("[ERROR] HTTP {}: {}".format(r.status_code, ERRORES.get(r.status_code, "Error no previsto.")))
    try:
        print("        Webex dice:", r.json().get("message"))
    except ValueError:
        pass
    return None


def pedir(texto):
    """input() que no acepta respuestas vacías."""
    while True:
        valor = input(texto).strip()
        if valor:
            return valor
        print("  (no puede quedar vacío)")


# ----------------------------------------------------------------------
# Opciones del menú
# ----------------------------------------------------------------------
def quien_soy(token, estado):
    yo = api("GET", "people/me", token)
    if yo:
        print("[OK] Token válido. Usuario: {} <{}>".format(yo["displayName"], yo["emails"][0]))


def crear_sala(token, estado):
    titulo = pedir("Nombre de la nueva sala: ")
    # GET antes del POST: si ya existe una sala con ese título, se reutiliza
    salas = api("GET", "rooms", token, params={"type": "group", "max": 100})
    if salas:
        for s in salas["items"]:
            if s["title"] == titulo:
                estado["sala"] = s
                print("[OK] La sala '{}' ya existía; queda seleccionada.".format(titulo))
                return
    sala = api("POST", "rooms", token, json={"title": titulo})
    if sala:
        estado["sala"] = sala
        print("[OK] Sala creada: {}  (ID {}...)".format(sala["title"], sala["id"][:20]))


def listar_salas(token, estado):
    salas = api("GET", "rooms", token, params={"type": "group", "max": 20, "sortBy": "lastactivity"})
    if not salas:
        return
    items = salas["items"]
    if not items:
        print("No tienes salas grupales.")
        return
    for i, s in enumerate(items, 1):
        print("  {:2d}) {}".format(i, s["title"]))
    eleccion = input("Número de la sala a seleccionar (Enter = ninguna): ").strip()
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(items):
        estado["sala"] = items[int(eleccion) - 1]
        print("[OK] Sala seleccionada:", estado["sala"]["title"])


def requiere_sala(estado):
    if not estado.get("sala"):
        print("Primero crea (opción 2) o selecciona (opción 3) una sala.")
        return False
    return True


def agregar_usuario(token, estado):
    if not requiere_sala(estado):
        return
    correo = pedir("Correo Webex del usuario a agregar: ")
    m = api("POST", "memberships", token,
            json={"roomId": estado["sala"]["id"], "personEmail": correo})
    if m:
        print("[OK] {} agregado(a) a '{}'.".format(m["personEmail"], estado["sala"]["title"]))


def enviar_mensaje(token, estado):
    if not requiere_sala(estado):
        return
    texto = pedir("Mensaje a enviar (admite **negrita** Markdown): ")
    msg = api("POST", "messages", token,
              json={"roomId": estado["sala"]["id"], "markdown": texto})
    if msg:
        print("[OK] Mensaje publicado en '{}'.".format(estado["sala"]["title"]))


def ver_miembros(token, estado):
    if not requiere_sala(estado):
        return
    r = api("GET", "memberships", token, params={"roomId": estado["sala"]["id"]})
    if r:
        print("Miembros de '{}':".format(estado["sala"]["title"]))
        for m in r["items"]:
            print("  -", m.get("personDisplayName", ""), "<{}>".format(m["personEmail"]))


OPCIONES = {
    "1": ("Verificar mi token", quien_soy),
    "2": ("Crear una sala", crear_sala),
    "3": ("Listar / seleccionar una sala", listar_salas),
    "4": ("Agregar un usuario a la sala", agregar_usuario),
    "5": ("Enviar un mensaje personalizado", enviar_mensaje),
    "6": ("Ver miembros de la sala", ver_miembros),
}


def main():
    token = cargar_token()
    estado = {"sala": None}  # sala con la que se está trabajando
    while True:
        actual = estado["sala"]["title"] if estado["sala"] else "ninguna"
        print("\n===== MENÚ WEBEX · BioTec Andes =====   sala actual: {}".format(actual))
        for clave, (nombre, _) in OPCIONES.items():
            print("  {}) {}".format(clave, nombre))
        print("  0) Salir")
        opcion = input("Elige una opción: ").strip()
        if opcion == "0":
            print("Hasta luego.")
            sys.exit(0)
        if opcion in OPCIONES:
            OPCIONES[opcion][1](token, estado)
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrumpido por el usuario.")
