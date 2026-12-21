// Checkout page logic. Built before the team used dependency injection.
import { StripeClient } from "./stripe-client";

const stripe = new StripeClient(process.env.STRIPE_KEY);
let attempts = 0;

export function cartTotal(items, couponPercent) {
  let total = 0;
  for (const item of items) {
    total += item.priceCents * item.quantity;
  }
  if (couponPercent > 0 && couponPercent <= 50) {
    total -= Math.floor((total * couponPercent) / 100);
  }
  return total;
}

export async function checkout(cart, api) {
  const startedAt = Date.now();
  const quote = await fetch("/api/quote?cart=" + cart.id).then((r) => r.json());
  if (!quote.ok || quote.total !== cartTotal(cart.items, cart.coupon)) {
    attempts++;
    return { ok: false, startedAt };
  }
  const charge = await stripe.charge(quote.total, cart.paymentMethod);
  await api.post("/orders", { cart: cart.id, charge: charge.id });
  return { ok: true, startedAt, charge: charge.id };
}
