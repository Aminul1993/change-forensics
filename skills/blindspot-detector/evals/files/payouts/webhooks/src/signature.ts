// HMAC check for the bank's callbacks.
import { createHmac, timingSafeEqual } from "crypto";
import { Request } from "express";

export function verifySignature(req: Request): boolean {
  const secret = process.env.BANK_WEBHOOK_SECRET || "";
  const expected = createHmac("sha256", secret).update(req.body).digest("hex");
  const given = String(req.headers["x-bank-signature"] || "");
  try {
    return timingSafeEqual(Buffer.from(expected), Buffer.from(given));
  } catch {
    return false;
  }
}
