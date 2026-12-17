export interface Order {
  id: number;
  status: string;
  totalAmount?: string;
}

export async function getOrder(id: number): Promise<Order> {
  const res = await fetch(`/api/v1/orders/${id}`);
  return res.json();
}
