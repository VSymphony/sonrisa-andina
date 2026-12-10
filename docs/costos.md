# Costos del MVP desplegado

Precios on-demand de la lista oficial de AWS para **us-east-2 (Ohio)**, consultados
por API el 03/12/2026. No incluyen descuentos, creditos ni free tier, salvo donde
se indica. Son costos de paridad, no una promesa de ahorro.

## Costo mensual estimado (730 horas)

| Servicio | Configuracion | Precio unitario | Mensual |
| --- | --- | --- | --- |
| RDS MySQL | `db.t4g.micro`, single-AZ | USD 0.016 / hora | USD 11.68 |
| RDS storage | 20 GB gp3 | USD 0.115 / GB-mes | USD 2.30 |
| Secrets Manager | 1 secreto (password de RDS) | USD 0.40 / secreto | USD 0.40 |
| Lambda | 256 MB, 3 funciones | USD 0.20 / millon de requests + free tier 400.000 GB-s | ~USD 0.00 |
| API Gateway HTTP | 3 rutas | USD 1.00 / millon de requests | ~USD 0.00 |
| S3 | menos de 1 GB | free tier 5 GB / 12 meses | USD 0.00 |
| CloudFront | menos de 1 GB de salida | free tier 1 TB/mes | USD 0.00 |
| **Total** | | | **USD 14.38 / mes** |

Para una demo o una semana de pruebas el consumo variable es despreciable: el
costo esta concentrado en RDS —instancia encendida mas almacenamiento—, que
representa el 97 % del total.

## Comparacion con el escenario del parcial

El documento de la entrega compara la operacion actual (servidores propios, sin
elasticidad) contra el diseno objetivo en AWS. Este MVP no reproduce esa
comparacion completa: solo demuestra que el corte vertical funciona. Cualquier
cifra de ahorro del escenario objetivo sigue saliendo del analisis del parcial,
no de este despliegue.

## Control de gasto

- Detener RDS cuando no se use: ahorra USD 11.68/mes; el storage se sigue
  facturando.
- El plan FREE de la cuenta tiene USD 100 de creditos con vencimiento
  2027-06-03, suficientes para meses de demo.
- CloudFront `PriceClass_100` limita la salida a las ubicaciones de menor costo.
- Sin NAT Gateway, sin Multi-AZ, sin WAF y sin backups: cada uno de esos
  componentes agregaria entre USD 0.40 y USD 35 por mes.

## Fuente de los precios

Consultados con la API `pricing:GetProducts` (ServiceCode `AmazonRDS`,
`AWSLambda`, `AmazonApiGateway`, `AmazonS3`, `AWSSecretsManager`), filtrados por
`location = US East (Ohio)` y por la configuracion desplegada.
