-- ============================================================================
--  ИС «Молочный комбинат» — представления (views)
--  Все расчёты выполняются на стороне БД, API лишь передаёт результат.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- Текущие (последние) цены на дату
-- ---------------------------------------------------------------------------
CREATE VIEW v_current_product_price AS
SELECT pp.product_id, pp.price_type_id, pp.price, pp.valid_from
FROM product_price pp
JOIN (
    SELECT product_id, price_type_id, MAX(valid_from) AS max_valid_from
    FROM product_price
    GROUP BY product_id, price_type_id
) latest
  ON latest.product_id    = pp.product_id
 AND latest.price_type_id = pp.price_type_id
 AND latest.max_valid_from = pp.valid_from;

CREATE VIEW v_current_material_price AS
SELECT mp.material_id, mp.price_type_id, mp.price, mp.valid_from
FROM material_price mp
JOIN (
    SELECT material_id, price_type_id, MAX(valid_from) AS max_valid_from
    FROM material_price
    GROUP BY material_id, price_type_id
) latest
  ON latest.material_id    = mp.material_id
 AND latest.price_type_id  = mp.price_type_id
 AND latest.max_valid_from = mp.valid_from;

-- ---------------------------------------------------------------------------
-- Себестоимость единицы продукции по спецификации:
--   материалы  = SUM(норма расхода * цена материала) / количество продукции;
--   операции    = SUM(норма * стоимость операции)     / количество продукции.
-- Для материалов используется цена вида COST (производственная себестоимость).
-- ---------------------------------------------------------------------------
CREATE VIEW v_specification_cost AS
SELECT s.specification_id,
       s.product_id,
       s.product_qty,
       ROUND(COALESCE((
           SELECT SUM(sm.norm_qty * mp.price)
           FROM specification_material sm
           JOIN v_current_material_price mp ON mp.material_id = sm.material_id
           WHERE sm.specification_id = s.specification_id
             AND mp.price_type_id = (SELECT price_type_id FROM price_type WHERE code = 'COST')
       ), 0) / s.product_qty, 2) AS materials_cost,
       ROUND(COALESCE((
           SELECT SUM(so.norm_qty * so.cost)
           FROM specification_operation so
           WHERE so.specification_id = s.specification_id
       ), 0) / s.product_qty, 2) AS operations_cost
FROM specification s;

-- ---------------------------------------------------------------------------
-- Себестоимость продукции.
-- Если спецификация есть — считается по материалам и операциям,
-- иначе используется продажная цена (источник помечается SALE_PRICE).
-- ---------------------------------------------------------------------------
CREATE VIEW v_product_cost AS
SELECT p.product_id,
       p.name AS product_name,
       COALESCE(sc.materials_cost, 0) AS materials_cost,
       COALESCE(sc.operations_cost, 0) AS operations_cost,
       CASE WHEN sc.specification_id IS NOT NULL
            THEN ROUND(sc.materials_cost + sc.operations_cost, 2)
            ELSE COALESCE(sale.price, 0)
       END AS unit_cost,
       CASE WHEN sc.specification_id IS NOT NULL THEN 'SPECIFICATION' ELSE 'SALE_PRICE' END AS cost_source,
       sale.price AS sale_price
FROM product p
LEFT JOIN v_specification_cost sc ON sc.product_id = p.product_id
LEFT JOIN v_current_product_price sale
       ON sale.product_id = p.product_id
      AND sale.price_type_id = (SELECT price_type_id FROM price_type WHERE code = 'SALE');

-- ---------------------------------------------------------------------------
-- Стоимость строк заказа покупателя
-- ---------------------------------------------------------------------------
CREATE VIEW v_order_line_cost AS
SELECT o.order_id,
       o.doc_no,
       o.order_date,
       o.customer_id,
       c.name AS customer_name,
       oi.line_no,
       oi.product_id,
       p.name AS product_name,
       p.unit,
       oi.qty,
       oi.sale_price,
       ROUND(oi.qty * oi.sale_price, 2) AS sale_amount,
       pc.cost_source,
       pc.materials_cost  AS unit_materials_cost,
       pc.operations_cost AS unit_operations_cost,
       pc.unit_cost,
       ROUND(oi.qty * pc.unit_cost, 2) AS production_cost,
       ROUND(oi.qty * oi.sale_price - oi.qty * pc.unit_cost, 2) AS margin
FROM customer_order o
JOIN customer c            ON c.customer_id = o.customer_id
JOIN customer_order_item oi ON oi.order_id   = o.order_id
JOIN product p             ON p.product_id   = oi.product_id
JOIN v_product_cost pc     ON pc.product_id  = oi.product_id;

-- ---------------------------------------------------------------------------
-- Итоги по заказу покупателя
-- ---------------------------------------------------------------------------
CREATE VIEW v_order_cost AS
SELECT order_id,
       doc_no,
       order_date,
       customer_id,
       customer_name,
       ROUND(SUM(sale_amount), 2)     AS sale_total,
       ROUND(SUM(production_cost), 2) AS production_cost_total,
       ROUND(SUM(margin), 2)          AS margin_total
FROM v_order_line_cost
GROUP BY order_id, doc_no, order_date, customer_id, customer_name;
