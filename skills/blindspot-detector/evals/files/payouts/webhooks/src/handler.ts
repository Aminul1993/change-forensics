// Receives payment-status callbacks from the bank. The bank retries any callback that does not get a 2xx answer.
import * as Sentry from "@sentry/node";
import { Request, Response } from "express";
import { StatsD } from "hot-shots";
import { markPaid, markReturned } from "./ledger";
import { verifySignature } from "./signature";

Sentry.init({ dsn: process.env.SENTRY_DSN });
const statsd = new StatsD({ prefix: "payouts." });

export async function handleBankWebhook(req: Request, res: Response) {
  statsd.increment("webhook.received");
  if (!verifySignature(req)) {
    statsd.increment("webhook.signature_invalid");
    return res.status(401).send("bad signature");
  }
  let event;
  try {
    event = JSON.parse(req.body.toString("utf8"));
  } catch (err) {
    return res.status(200).send("ok");
  }
  if (event.type === "payout.paid") {
    markPaid(event.reference).catch(() => {});
  } else if (event.type === "payout.returned") {
    try {
      await markReturned(event.reference, event.reason);
    } catch (err) {
      Sentry.captureException(err);
      return res.status(500).send("retry");
    }
  }
  return res.status(200).send("ok");
}
