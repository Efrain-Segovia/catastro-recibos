# Recibos de Catastro (Flask + Nginx + PostgreSQL)

Sistema de recibos en efectivo con folio global, multi-caja y generación de PDF en servidor.

## Requisitos
- Ubuntu Server con Docker y Docker Compose v2

## Configuración
1) Copia `.env.example` a `.env` y ajusta valores.
2) Construye e inicia servicios:

```bash
make build
make up
```

## Migraciones y datos iniciales
```bash
make migrate
make seed
```

## Crear usuario admin
```bash
make create-admin USER=admin PASS=admin123
```

## Pruebas básicas
```bash
make test
```

## Endpoints principales
- POST `/login`
- POST `/logout`
- POST `/api/receipts`
- POST `/api/receipts/<id>/issue`
- GET `/api/receipts/<id>`
- GET `/api/receipts/<id>/pdf`
- POST `/api/receipts/<id>/cancel`
- POST `/api/receipts/<id>/reprint`
- GET `/api/reports/daily-cut?date=YYYY-MM-DD&cash_desk_id=`

## Notas
- Folio global generado con `receipt_number_seq` en PostgreSQL.
- PDFs se almacenan en `/data/receipts_pdfs/YYYY/MM/DD/<folio>.pdf` dentro del contenedor.
- Cancelaciones no eliminan registros; se audita cada accion.
