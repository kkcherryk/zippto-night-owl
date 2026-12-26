// Same margin formula as sql/03_marts/01_fct_order_margin.sql, for one store-night.
// Defaults are Zippto's own averages. tests/test_web.py checks them against outputs/metrics.json.
export const ZIPPTO = {
  orders: 33,
  orderValue: 475,
  discounts: 24,
  fee: 25,
  marginPct: 22,
  rider: 58,
  packaging: 7,
  storeCost: 2300,
};

export function nightResult(s) {
  const perOrder = (s.marginPct / 100) * (s.orderValue - s.discounts) + s.fee - s.rider - s.packaging;
  const profit = perOrder * s.orders - s.storeCost;
  // null means no number of orders can cover the store cost
  const breakEven = perOrder > 0 ? Math.ceil(s.storeCost / perOrder) : null;
  return { perOrder, profit, breakEven };
}

export function rupees(x) {
  const n = Math.round(Math.abs(x)).toLocaleString("en-IN");
  return x < 0 && n !== "0" ? `−₹${n}` : `₹${n}`;
}
