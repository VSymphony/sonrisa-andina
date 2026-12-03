# Sonrisa Andina — MVP en AWS

Prueba de concepto desplegada de la historia clinica compartida entre las sedes de
San Isidro y Surco. Resuelve el corte vertical minimo del proyecto: registrar una
atencion en una sede y consultarla desde la otra.

- **Region:** `us-east-2` (Ohio)
- **Front:** https://d2nh5a7sk8305u.cloudfront.net
- **API:** https://d5hhbudlpg.execute-api.us-east-2.amazonaws.com
- **Cuenta:** `003157937533` (plan FREE, creditos USD 100)

## Arquitectura desplegada

```
Navegador
   |
   v
CloudFront  (d2nh5a7sk8305u.cloudfront.net)
   |  OAC, bucket privado
   v
S3  sonrisa-andina-web-003157937533   (HTML + CSS + JS)
   |
   |  fetch HTTPS
   v
API Gateway HTTP API  sonrisa-andina-api
   |  GET /sedes                     -> sonrisa-consulta
   |  GET /pacientes/{dni}/historia  -> sonrisa-consulta
   |  POST /atenciones               -> sonrisa-atenciones
   v
Lambda (Python 3.12, 256 MB, VPC default)
   |
   v
RDS MySQL 8.4  db.t4g.micro  /  base `sonrisa`
```

Tres funciones Lambda comparten el mismo paquete base (`pymysql` + `sonrisa_db.py`):

| Funcion | Rol |
| --- | --- |
| `sonrisa-atenciones` | Alta de paciente y registro de atencion |
| `sonrisa-consulta` | Catalogo de sedes e historia clinica por DNI |
| `sonrisa-init` | Crea el schema y carga los datos semilla (idempotente) |

Tablas: `sedes`, `pacientes`, `atenciones` (FK a paciente y sede, indices por
paciente y por sede). El historial de un paciente incluye las atenciones de todas
las sedes: ese es el punto que resuelve la problematica.

## Endpoints

```bash
API=https://d5hhbudlpg.execute-api.us-east-2.amazonaws.com

curl -s "$API/sedes"
curl -s "$API/pacientes/12345678/historia"

curl -s -X POST "$API/atenciones" \
  -H "Content-Type: application/json" \
  -d '{"dni":"45678912","nombres":"Ana Maria","apellidos":"Quispe Rojas",
       "sede_id":2,"motivo":"Dolor en molar inferior",
       "diagnostico":"Caries oclusal","tratamiento":"Restauracion con resina"}'
```

Respuestas: `201` al registrar, `400` con campo faltante o DNI invalido, `404` si
el paciente no existe, `500` con el detalle del error de base de datos.

## Demo (3 minutos)

1. Abrir la URL de CloudFront con la sede **San Isidro** seleccionada.
2. Registrar una atencion con un DNI nuevo.
3. Cambiar la sede activa a **Surco**.
4. Buscar ese DNI en la pestana *Consultar historia*.
5. Mostrar que la atencion figura con la etiqueta **San Isidro** aunque la
   consulta se hace desde Surco.

## Que esta desplegado y que no

Desplegado: S3, CloudFront con OAC, API Gateway HTTP API, 3 Lambda en VPC, RDS
MySQL single-AZ, security groups, IAM role de ejecucion.

Fuera del MVP (arquitectura objetivo, no desplegada): Cognito, SQS para procesos
asincronos, Multi-AZ, WAF, AWS Backup, Object Lock, Auto Scaling, Kubernetes y
EC2. El detalle del diseno objetivo esta en el deck y en el documento de la
entrega.

Desviaciones conscientes respecto del diseno objetivo, por tiempo y costo:

- VPC default en lugar de VPC dedicada con subredes privadas.
- Credenciales de base de datos en variables de entorno de Lambda; en produccion
  corresponden Secrets Manager + VPC endpoints o NAT.
- Sin NAT Gateway: las funciones solo alcanzan RDS dentro de la VPC.

## Reproducir

Ver [docs/despliegue.md](docs/despliegue.md). Costos estimados en
[docs/costos.md](docs/costos.md). Inventario de recursos en
[docs/recursos.md](docs/recursos.md).

## Limpieza

El stack completo cuesta aproximadamente USD 0.02 por hora. Para detener el gasto
sin perder el trabajo: detener la instancia RDS (se reinicia sola a los 7 dias).
Para eliminarlo: borrar CloudFront, el bucket web, la API, las 3 funciones, la
instancia RDS, el subnet group, los security groups y el rol IAM.
