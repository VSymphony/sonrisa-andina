# Despliegue paso a paso

Reproduce el MVP desde cero. Requiere AWS CLI v2 con un perfil con permisos de
administrador sobre la cuenta y `pip`.

```bash
export AWS_PROFILE=sonrisa-andina
export AWS_REGION=us-east-2
export ACCOUNT=003157937533
```

En Windows PowerShell, `$env:AWS_PROFILE = "sonrisa-andina"`.

## 1. Paquete de las funciones

Cada funcion incluye `pymysql`, `cryptography` (necesaria para
`caching_sha2_password`, el plugin por defecto de MySQL 8.4) y `sonrisa_db.py`.

```bash
mkdir -p build/deps build/wheels
pip install --target build/deps pymysql==1.1.1
pip download --dest build/wheels --only-binary=:all: \
  --platform manylinux2014_x86_64 --python-version 3.12 --implementation cp cryptography

# extraer los wheels en build/deps y comprimir app.py + sonrisa_db.py + dependencias
```

Los ZIP ya construidos estan en `s3://sonrisa-andina-artifacts-003157937533/lambda/`.

## 2. Red y base de datos

1. Crear dos security groups en la VPC default: `sonrisa-lambda-sg` y
   `sonrisa-rds-sg`.
2. Permitir TCP 3306 en `sonrisa-rds-sg` solo desde `sonrisa-lambda-sg`.
3. Crear el DB subnet group con las tres subredes default.
4. Crear la instancia:

```bash
aws rds create-db-instance \
  --db-instance-identifier sonrisa-andina-db \
  --db-instance-class db.t4g.micro \
  --engine mysql \
  --master-username admin \
  --manage-master-user-password \
  --allocated-storage 20 \
  --storage-type gp3 \
  --db-name sonrisa \
  --vpc-security-group-ids <sg-rds> \
  --db-subnet-group-name sonrisa-db-subnet-group \
  --no-publicly-accessible \
  --backup-retention-period 0 \
  --no-multi-az \
  --no-deletion-protection
```

La password queda en el secreto `rds!db-...` de Secrets Manager.

## 3. Funciones Lambda

Rol `sonrisa-andina-lambda-role` con `AWSLambdaBasicExecutionRole` y
`AWSLambdaVPCAccessExecutionRole`. Crear las tres funciones desde los ZIP en S3,
runtime `python3.12`, handler `app.handler`, 256 MB, timeout 20 s, en las tres
subredes default con `sonrisa-lambda-sg`, y las variables `DB_*` del inventario.

Invocar `sonrisa-init` una vez: crea tablas, carga las dos sedes y el paciente de
prueba `12345678`. Es idempotente.

> La primera invocacion puede fallar mientras Lambda crea la interfaz de red en la
> VPC; reintentar a los 60 segundos.

## 4. API Gateway

1. Crear un HTTP API con CORS (`*`, GET/POST/OPTIONS, header `Content-Type`).
2. Dos integraciones `AWS_PROXY` con payload 2.0 hacia `sonrisa-consulta` y
   `sonrisa-atenciones`.
3. Rutas: `GET /sedes`, `GET /pacientes/{dni}/historia`, `POST /atenciones`.
4. Stage `$default` con auto-deploy.
5. `lambda:AddPermission` para `apigateway.amazonaws.com` con
   `SourceArn = arn:aws:execute-api:us-east-2:<cuenta>:<api-id>/*`.

## 5. Front

1. Bucket privado `sonrisa-andina-web-<cuenta>` con bloqueo total de acceso
   publico.
2. Subir `front/` y ajustar `config.js` con la URL de la API.
3. Crear un Origin Access Control y una distribucion CloudFront con origen S3,
   `DefaultRootObject=index.html`, `PriceClass_100` y errores 403/404 hacia
   `index.html`.
4. Politica del bucket: `s3:GetObject` para `cloudfront.amazonaws.com` con
   condicion `AWS:SourceArn` igual al ARN de la distribucion.
5. Invalidar `/*` despues de cada cambio.

## 6. Verificacion

```bash
curl -s "$API/sedes"
curl -s "$API/pacientes/12345678/historia"
curl -s -X POST "$API/atenciones" -H "Content-Type: application/json" -d @atencion.json
```

Si `POST` devuelve `{"error":"JSON invalido"}` desde PowerShell, el problema es el
escapado de comillas de `curl.exe`; usar `--data-binary @archivo.json`.

## Problemas encontrados

| Sintoma | Causa | Solucion |
| --- | --- | --- |
| `cryptography package is required` | MySQL 8.4 usa `caching_sha2_password` | incluir el wheel `cryptography` manylinux en el ZIP |
| `ResourceConflictException ... Pending` | Lambda creando la ENI de la VPC | reintentar la invocacion |
| `{"error":"JSON invalido"}` en el POST | comillas rotas por PowerShell | enviar el cuerpo desde archivo |
| Sin salida a internet desde Lambda | no hay NAT ni VPC endpoints | el MVP no los necesita: solo habla con RDS |
