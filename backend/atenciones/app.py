import json

from sonrisa_db import get_connection, response

REQUIRED_FIELDS = ["dni", "nombres", "apellidos", "sede_id", "motivo", "diagnostico"]


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "")
    if method == "OPTIONS":
        return response(204, {})
    if method != "POST":
        return response(405, {"error": "Metodo no permitido"})

    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return response(400, {"error": "JSON invalido"})

    missing = [field for field in REQUIRED_FIELDS if body.get(field) in (None, "")]
    if missing:
        return response(400, {"error": "Faltan campos: " + ", ".join(missing)})

    dni = str(body["dni"]).strip()
    if not dni.isdigit() or len(dni) != 8:
        return response(400, {"error": "El DNI debe tener 8 digitos"})

    try:
        sede_id = int(body["sede_id"])
    except (TypeError, ValueError):
        return response(400, {"error": "Sede invalida"})

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, nombre FROM sedes WHERE id = %s", (sede_id,))
            sede = cursor.fetchone()
            if not sede:
                return response(400, {"error": "Sede invalida"})

            nombres = body["nombres"].strip()
            apellidos = body["apellidos"].strip()
            telefono = (body.get("telefono") or "").strip() or None
            email = (body.get("email") or "").strip() or None

            cursor.execute("SELECT id FROM pacientes WHERE dni = %s", (dni,))
            paciente = cursor.fetchone()
            if paciente:
                paciente_id = paciente["id"]
                cursor.execute(
                    """
                    UPDATE pacientes
                    SET nombres = %s, apellidos = %s, telefono = %s, email = %s
                    WHERE id = %s
                    """,
                    (nombres, apellidos, telefono, email, paciente_id),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO pacientes (dni, nombres, apellidos, telefono, email)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (dni, nombres, apellidos, telefono, email),
                )
                paciente_id = cursor.lastrowid

            cursor.execute(
                """
                INSERT INTO atenciones (paciente_id, sede_id, motivo, diagnostico, tratamiento)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    paciente_id,
                    sede_id,
                    body["motivo"].strip(),
                    body["diagnostico"].strip(),
                    (body.get("tratamiento") or "").strip() or None,
                ),
            )
            atencion_id = cursor.lastrowid

        connection.commit()
        return response(
            201,
            {
                "ok": True,
                "atencion_id": atencion_id,
                "paciente_id": paciente_id,
                "sede": sede["nombre"],
                "mensaje": "Atencion registrada",
            },
        )
    except Exception as exc:
        connection.rollback()
        return response(500, {"error": str(exc)})
    finally:
        connection.close()
