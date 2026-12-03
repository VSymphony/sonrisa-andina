# Inventario de recursos desplegados

Cuenta `003157937533`, region `us-east-2`, proyecto `sonrisa-andina`.
Fecha de despliegue: 03/12/2026.

## Red

| Recurso | Identificador |
| --- | --- |
| VPC | `vpc-07d00cebb276b6761` (default, 172.31.0.0/16) |
| Subredes | `subnet-0781cc4be99cd407f` (us-east-2c), `subnet-0b70d6731c243246d` (us-east-2a), `subnet-06435886bc6bcaade` (us-east-2b) |
| Security group Lambda | `sg-01265a63fc68e4537` (`sonrisa-lambda-sg`) |
| Security group RDS | `sg-05a917869dd22f8d3` (`sonrisa-rds-sg`), ingreso TCP 3306 solo desde el SG de Lambda |
| DB subnet group | `sonrisa-db-subnet-group` |

## Base de datos

| Recurso | Valor |
| --- | --- |
| Identificador | `sonrisa-andina-db` |
| Motor | MySQL 8.4.11 |
| Clase | `db.t4g.micro`, single-AZ (us-east-2a) |
| Storage | 20 GB gp3, cifrado |
| Base | `sonrisa` |
| Usuario | `admin` (password administrado por RDS en Secrets Manager) |
| Endpoint | `sonrisa-andina-db.c902s2wkinj2.us-east-2.rds.amazonaws.com:3306` |
| Backup | deshabilitado (retencion 0) |

## Compute

| Funcion | Paquete | Configuracion |
| --- | --- | --- |
| `sonrisa-atenciones` | `s3://sonrisa-andina-artifacts-003157937533/lambda/atenciones.zip` | Python 3.12, 256 MB, timeout 20 s, VPC |
| `sonrisa-consulta` | `s3://sonrisa-andina-artifacts-003157937533/lambda/consulta.zip` | Python 3.12, 256 MB, timeout 20 s, VPC |
| `sonrisa-init` | `s3://sonrisa-andina-artifacts-003157937533/lambda/init.zip` | Python 3.12, 256 MB, timeout 20 s, VPC |

Variables de entorno comunes: `DB_HOST`, `DB_PORT=3306`, `DB_NAME=sonrisa`,
`DB_USER=admin`, `DB_PASSWORD`.

Rol de ejecucion: `arn:aws:iam::003157937533:role/sonrisa-andina-lambda-role`
(`AWSLambdaBasicExecutionRole`, `AWSLambdaVPCAccessExecutionRole` y lectura del
secreto de RDS).

## API

| Recurso | Valor |
| --- | --- |
| API | `sonrisa-andina-api` (`d5hhbudlpg`), HTTP API |
| Stage | `$default`, auto-deploy |
| Endpoint | `https://d5hhbudlpg.execute-api.us-east-2.amazonaws.com` |
| Integraciones | `AWS_PROXY`, payload 2.0, timeout 29 s |
| CORS | origen `*`, metodos GET/POST/OPTIONS, header `Content-Type` |

Rutas: `GET /sedes`, `GET /pacientes/{dni}/historia`, `POST /atenciones`.

## Front

| Recurso | Valor |
| --- | --- |
| Bucket web | `sonrisa-andina-web-003157937533` (privado, bloqueo publico total) |
| Distribucion | `E1MXX49IP18OQS`, `PriceClass_100`, HTTP/2 + IPv6 |
| Dominio | `d2nh5a7sk8305u.cloudfront.net` |
| Acceso al bucket | Origin Access Control `EXDSNZ4YVP0Q4`; la politica del bucket solo permite `s3:GetObject` al servicio CloudFront con `AWS:SourceArn` de esta distribucion |
| Root object | `index.html`, errores 403/404 devuelven `index.html` con 200 |

## Bucket de artefactos

`sonrisa-andina-artifacts-003157937533`, prefijo `lambda/`. Guarda los ZIP de las
tres funciones; no es publico.
