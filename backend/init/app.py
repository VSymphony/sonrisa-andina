from sonrisa_db import get_connection, response

STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS sedes (
        id INT AUTO_INCREMENT PRIMARY KEY,
        nombre VARCHAR(100) NOT NULL UNIQUE,
        direccion VARCHAR(255) NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS pacientes (
        id INT AUTO_INCREMENT PRIMARY KEY,
        dni VARCHAR(8) NOT NULL UNIQUE,
        nombres VARCHAR(120) NOT NULL,
        apellidos VARCHAR(120) NOT NULL,
        telefono VARCHAR(20) NULL,
        email VARCHAR(120) NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS atenciones (
        id INT AUTO_INCREMENT PRIMARY KEY,
        paciente_id INT NOT NULL,
        sede_id INT NOT NULL,
        motivo VARCHAR(255) NOT NULL,
        diagnostico VARCHAR(255) NOT NULL,
        tratamiento VARCHAR(255) NULL,
        fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_atencion_paciente FOREIGN KEY (paciente_id) REFERENCES pacientes (id),
        CONSTRAINT fk_atencion_sede FOREIGN KEY (sede_id) REFERENCES sedes (id),
        INDEX idx_atencion_paciente (paciente_id),
        INDEX idx_atencion_sede (sede_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
]

SEDES = [
    ("San Isidro", "Av. Los Proceres 123, San Isidro"),
    ("Surco", "Av. Caminos del Inca 456, Surco"),
]


def _seed(cursor):
    for nombre, direccion in SEDES:
        cursor.execute("SELECT id FROM sedes WHERE nombre = %s", (nombre,))
        row = cursor.fetchone()
        if row:
            cursor.execute("UPDATE sedes SET direccion = %s WHERE id = %s", (direccion, row["id"]))
        else:
            cursor.execute("INSERT INTO sedes (nombre, direccion) VALUES (%s, %s)", (nombre, direccion))

    cursor.execute("SELECT id FROM pacientes WHERE dni = %s", ("12345678",))
    paciente = cursor.fetchone()
    if paciente:
        paciente_id = paciente["id"]
    else:
        cursor.execute(
            "INSERT INTO pacientes (dni, nombres, apellidos, telefono, email) VALUES (%s, %s, %s, %s, %s)",
            ("12345678", "Paciente", "Demo", "999999999", "demo@sonrisaandina.pe"),
        )
        paciente_id = cursor.lastrowid

    cursor.execute("SELECT id FROM sedes WHERE nombre = %s", ("San Isidro",))
    sede_id = cursor.fetchone()["id"]

    cursor.execute(
        "SELECT id FROM atenciones WHERE paciente_id = %s AND sede_id = %s AND motivo = %s",
        (paciente_id, sede_id, "Dolor dental"),
    )
    if not cursor.fetchone():
        cursor.execute(
            """
            INSERT INTO atenciones (paciente_id, sede_id, motivo, diagnostico, tratamiento)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (paciente_id, sede_id, "Dolor dental", "Caries oclusal", "Restauracion con resina"),
        )


def handler(event, context):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            for statement in STATEMENTS:
                cursor.execute(statement)
            _seed(cursor)
        connection.commit()

        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM sedes")
            sedes = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM pacientes")
            pacientes = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM atenciones")
            atenciones = cursor.fetchone()["total"]

        return response(
            200,
            {
                "ok": True,
                "message": "Schema and seed data ready",
                "sedes": sedes,
                "pacientes": pacientes,
                "atenciones": atenciones,
            },
        )
    except Exception as exc:
        connection.rollback()
        return response(500, {"ok": False, "error": str(exc)})
    finally:
        connection.close()
