CREATE TRIGGER trg_orders_lifetime_value AFTER INSERT ON orders
FOR EACH ROW
  UPDATE customers
  SET lifetime_value = lifetime_value + NEW.total_amount
  WHERE id = NEW.customer_id;
