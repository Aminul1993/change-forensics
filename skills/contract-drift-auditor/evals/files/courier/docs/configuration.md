# Configuration

All settings come from environment variables. Production values are in `deploy/k8s/`.

| Variable | Default | Meaning |
| :-- | :-- | :-- |
| `DATABASE_URL` | (required) | Postgres connection string |
| `LOG_FORMAT` | `json` | `json` or `text` |
| `REQUEST_TIMEOUT_SECONDS` | `30` | Timeout for outgoing carrier API calls |
| `COURIER_RATE_LIMIT_PER_MIN` | `60` | Requests per minute per API key |
| `WEBHOOK_SIGNING_SECRET` | (empty) | HMAC secret for carrier webhooks. Leave empty only in local development. |
| `SHIPMENT_CACHE_TTL` | `300` | Seconds to cache shipment lookups |

## Worker

| Variable | Default | Meaning |
| :-- | :-- | :-- |
| `CARRIER_API_BASE` | `https://api.carrier.example` | Carrier status API |
| `MAX_RETRIES` | `5` | Attempts per carrier call |

Feature flags are `FEATURE_<NAME>` variables set to `true` or `false`.

## API behaviour

`GET /shipments` returns 20 shipments by default and at most 100, newest first.
