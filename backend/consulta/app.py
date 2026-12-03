import re

from sonrisa_db import get_connection, response


def _list_sedes():
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, nombre, direccion FROM sedes ORDER BY nombre")
            return cursor.fetchall()
    finally:
        connection.close()


def _get_historia(dni):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, dni, nombres, apellidos, telefono, email, created_at
                FROM pacientes
                WHERE dni = %s
                """,
                (dni,),
            )
            paciente = cursor.fetchone()
            if not paciente:
                return None

            cursor.execute(
                """
                SELECT
                    a.id,
                    a.fecha,
                    a.motivo,
                    a.diagnostico,
                    a.tratamiento,
                    s.id AS sede_id,
                    s.nombre AS sede
                FROM atenciones a
                JOIN sedes s ON s.id = a.sede_id
                WHERE a.paciente_id = %s
                ORDER BY a.fecha DESC, a.id DESC
                """,
                (paciente["id"],),
            )
            paciente["atenciones"] = cursor.fetchall()
            return paciente
    finally:
        connection.close()


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "")
    if method == "OPTIONS":
        return response(204, {})

    path = event.get("rawPath", "")
    if path.rstrip("/") == "/sedes":
        return response(200, {"sedes": _list_sedes()})

    match = re.match(r"^/pacientes/([^/]+)/historia/?$", path)
    if match:
        dni = match.group(1)
        historia = _get_historia(dni)
        if not historia:
            return response(404, {"error": "Paciente no encontrado"})
        return response(200, historia)

    return response(404, {"error": "Ruta no encontrada"})
