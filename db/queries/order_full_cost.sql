-- ============================================================================
--  Задание 3. Полная стоимость заказа покупателя.
--
--  Учитывается:
--    * количество продукции в заказе (customer_order_item.qty);
--    * стоимость всех материалов, использованных для производства продукции,
--      с учётом нормы расхода (specification_material.norm_qty * material_price);
--    * стоимость технологических операций (specification_operation.norm_qty * cost).
--
--  Параметр (именованный): :order_id
--  Запрос выполняется, например, так:
--      sqlite3 db/milk_factory.db < db/queries/order_full_cost.sql
--  или из Python:
--      conn.execute(sql, {"order_id": 1})
-- ============================================================================
WITH lines AS (
    SELECT l.order_id,
           l.doc_no,
           l.order_date,
           l.customer_name,
           l.line_no,
           l.product_name,
           l.unit,
           l.qty,
           l.sale_price,
           l.sale_amount,
           l.unit_materials_cost,
           l.unit_operations_cost,
           l.unit_cost,
           l.production_cost,
           l.margin,
           l.cost_source
    FROM v_order_line_cost l
    WHERE l.order_id = :order_id
)
SELECT line_no,
       product_name,
       unit,
       qty,
       sale_price,
       sale_amount,
       ROUND(qty * unit_materials_cost, 2)  AS materials_cost,
       ROUND(qty * unit_operations_cost, 2) AS operations_cost,
       unit_cost,
       production_cost,
       margin,
       cost_source,
       SUM(sale_amount)     OVER (PARTITION BY order_id) AS order_sale_total,
       SUM(production_cost) OVER (PARTITION BY order_id) AS order_production_cost_total,
       SUM(margin)          OVER (PARTITION BY order_id) AS order_margin_total
FROM lines
ORDER BY line_no;
