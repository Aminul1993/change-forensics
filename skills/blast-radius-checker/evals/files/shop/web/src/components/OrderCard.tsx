import { Order } from "../api/orders";

export function OrderCard({ order }: { order: Order }) {
  const total = Number(order.totalAmount ?? 0);
  return <div className="order">Total: £{total.toFixed(2)}</div>;
}
