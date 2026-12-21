// Settings for the tracking worker, read once at start-up.

export const carrierApiBase = process.env.CARRIER_API_BASE ?? "https://api.carrier.example";
export const carrierTimeoutMs = Number(process.env.CARRIER_API_TIMEOUT_MS ?? "2000");
export const maxRetries = Number(process.env.MAX_RETRIES ?? 5);
export const logFormat = process.env.LOG_FORMAT ?? "json";
