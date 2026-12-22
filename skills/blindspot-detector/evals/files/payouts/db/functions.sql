-- Platform fee charged on every payout. The rate comes from the one active row in platform_fees.
CREATE OR REPLACE FUNCTION apply_platform_fee(amount_cents BIGINT) RETURNS BIGINT AS $$
DECLARE
  rate NUMERIC;
BEGIN
  SELECT fee_rate INTO STRICT rate FROM platform_fees WHERE active;
  RETURN round(amount_cents * rate);
EXCEPTION WHEN OTHERS THEN
  RETURN 0;
END;
$$ LANGUAGE plpgsql;
