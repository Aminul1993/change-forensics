export function StockBadge({ item }: { item: { sku: string; stock_level?: number } }) {
  // item comes straight from GET /inventory/{sku}
  return item.stock_level ? <span>In stock</span> : <span>Out of stock</span>;
}
