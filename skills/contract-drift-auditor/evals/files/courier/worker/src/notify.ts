import { carrierApiBase, carrierTimeoutMs, maxRetries } from "./config";
import { isEnabled } from "./flags";

export async function pollCarrier(trackingCodes: string[]): Promise<unknown[]> {
  const batches = isEnabled("bulk_labels") ? [trackingCodes] : trackingCodes.map((code) => [code]);
  const results: unknown[] = [];
  for (const batch of batches) {
    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), carrierTimeoutMs);
      try {
        const response = await fetch(`${carrierApiBase}/status?codes=${batch.join(",")}`, { signal: controller.signal });
        results.push(await response.json());
        break;
      } catch (error) {
        if (attempt === maxRetries) throw error;
      } finally {
        clearTimeout(timer);
      }
    }
  }
  return results;
}
