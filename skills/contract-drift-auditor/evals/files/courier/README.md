# Courier

SYNTHETIC TEST DATA. A made-up parcel-tracking service used to test contract-drift audits. No real company,
people or credentials.

- `api/`: Flask API (shipments, tracking, carrier webhooks)
- `worker/`: TypeScript worker that polls carrier APIs
- `openapi.yaml`: the public API contract. Client SDKs are generated from it.
- `deploy/k8s/`: production manifests. `docker-compose.yml` is for local development.
- `db/migrations/`: the database schema, applied in order.

## Endpoints

- `GET /shipments`: list shipments
- `POST /shipments`: create a shipment
- `DELETE /shipments/{id}`: cancel a shipment before pickup
- `GET /v1/track/{code}`: public tracking page data

## Configuration

See [docs/configuration.md](docs/configuration.md). The API is rate limited per API key with
`COURIER_RATE_LIMIT_PER_MIN`.

Carrier rates come from the `carrier_rates` table, which the data team loads nightly from the warehouse.
