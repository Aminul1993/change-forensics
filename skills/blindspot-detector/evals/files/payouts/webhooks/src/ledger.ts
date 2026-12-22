// Ledger updates made by the bank webhook.
import { Pool } from "pg";

const pool = new Pool({ connectionString: process.env.PAYOUTS_DATABASE_URL });

export async function markPaid(reference: string): Promise<void> {
  await pool.query("UPDATE payouts SET status = 'paid' WHERE bank_reference = $1", [reference]);
}

export async function markReturned(reference: string, reason: string): Promise<void> {
  await pool.query("UPDATE payouts SET status = 'returned', return_reason = $2 WHERE bank_reference = $1", [
    reference,
    reason,
  ]);
}
