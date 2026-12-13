# ER-модель базы данных «Молочный комбинат»

## 1. Диаграмма «сущность — связь»

```mermaid
erDiagram
    CUSTOMER ||--o{ CUSTOMER_ORDER : "оформляет"
    ORGANIZATION ||--o{ CUSTOMER_ORDER : "исполняет"
    CUSTOMER_ORDER ||--|{ CUSTOMER_ORDER_ITEM : "содержит"
    PRODUCT ||--o{ CUSTOMER_ORDER_ITEM : "входит в"
    PRODUCT ||--o| SPECIFICATION : "имеет"
    SPECIFICATION ||--|{ SPECIFICATION_MATERIAL : "включает"
    MATERIAL ||--o{ SPECIFICATION_MATERIAL : "используется"
    SPECIFICATION ||--o{ SPECIFICATION_OPERATION : "включает"
    TECH_OPERATION ||--o{ SPECIFICATION_OPERATION : "применяется"
    PRODUCT ||--o{ PRODUCTION_ORDER : "производится"
    SPECIFICATION ||--o{ PRODUCTION_ORDER : "по рецептуре"
    PRODUCTION_ORDER ||--|{ PRODUCTION_MATERIAL : "расходует"
    MATERIAL ||--o{ PRODUCTION_MATERIAL : "отпускается"
    PRODUCT ||--o{ PRODUCT_PRICE : "имеет цену"
    PRICE_TYPE ||--o{ PRODUCT_PRICE : "вид цены"
    MATERIAL ||--o{ MATERIAL_PRICE : "имеет цену"
    PRICE_TYPE ||--o{ MATERIAL_PRICE : "вид цены"

    CUSTOMER {
        TEXT customer_id PK
        TEXT name
        TEXT inn
        TEXT address
        TEXT phone
        INTEGER is_salesman
        INTEGER is_buyer
    }
    ORGANIZATION {
        INTEGER organization_id PK
        TEXT name UK
        TEXT inn
        TEXT address
    }
    PRODUCT {
        INTEGER product_id PK
        TEXT code UK
        TEXT name UK
        TEXT unit
    }
    MATERIAL {
        INTEGER material_id PK
        TEXT code UK
        TEXT name UK
        TEXT unit
    }
    PRICE_TYPE {
        INTEGER price_type_id PK
        TEXT code UK
        TEXT name UK
    }
    PRODUCT_PRICE {
        INTEGER product_id PK,FK
        INTEGER price_type_id PK,FK
        TEXT valid_from PK
        NUMERIC price
    }
    MATERIAL_PRICE {
        INTEGER material_id PK,FK
        INTEGER price_type_id PK,FK
        TEXT valid_from PK
        NUMERIC price
    }
    SPECIFICATION {
        INTEGER specification_id PK
        INTEGER product_id FK,UK
        TEXT name
        NUMERIC product_qty
        TEXT valid_from
    }
    SPECIFICATION_MATERIAL {
        INTEGER specification_id PK,FK
        INTEGER material_id PK,FK
        NUMERIC norm_qty
    }
    TECH_OPERATION {
        INTEGER operation_id PK
        TEXT code UK
        TEXT name UK
        TEXT unit
    }
    SPECIFICATION_OPERATION {
        INTEGER specification_id PK,FK
        INTEGER operation_id PK,FK
        NUMERIC norm_qty
        NUMERIC cost
    }
    CUSTOMER_ORDER {
        INTEGER order_id PK
        TEXT doc_no
        TEXT order_date
        TEXT customer_id FK
        INTEGER executor_id FK
    }
    CUSTOMER_ORDER_ITEM {
        INTEGER order_id PK,FK
        INTEGER line_no PK
        INTEGER product_id FK
        NUMERIC qty
        NUMERIC sale_price
    }
    PRODUCTION_ORDER {
        INTEGER production_id PK
        TEXT doc_no
        TEXT production_date
        INTEGER product_id FK
        NUMERIC qty
        INTEGER specification_id FK
    }
    PRODUCTION_MATERIAL {
        INTEGER production_id PK,FK
        INTEGER material_id PK,FK
        NUMERIC qty
    }
```

## 2. Обоснование третьей нормальной формы

**Первая нормальная форма (1НФ).** Все атрибуты атомарны, повторяющихся групп нет.
Строки документа заказа вынесены в отдельную таблицу `customer_order_item`,
материалы спецификации — в `specification_material`, материалы производства —
в `production_material`.

**Вторая нормальная форма (2НФ).** Каждая таблица имеет первичный ключ, и все
неключевые атрибуты зависят от ключа целиком:

* составные ключи `(order_id, line_no)`, `(specification_id, material_id)`,
  `(product_id, price_type_id, valid_from)` не имеют частичных зависимостей;
* в таблицах с суррогатным ключом (`customer`, `product`, `material`) все
  атрибуты зависят от него.

**Третья нормальная форма (3НФ).** Устранены транзитивные зависимости:

* данные заказчика хранятся только в `customer`, а не дублируются в заказах;
* наименование и единица продукции — только в `product`;
* цены вынесены в `product_price` / `material_price` с историчностью по дате;
* сумма строки заказа не хранится: она вычисляется как `qty * sale_price`;
* итоги по заказу не хранятся: они вычисляются представлением `v_order_cost`;
* справочник операций отделён от их применения в спецификации.

**Ссылочная целостность.** Все связи оформлены внешними ключами `FOREIGN KEY`,
для связей «многие ко многим» используются связующие таблицы с составными
первичными ключами. Дополнительно заданы ограничения `NOT NULL`, `UNIQUE`,
`CHECK` (положительное количество, неотрицательная цена, корректный формат даты,
цифровой код заказчика и ИНН).

## 3. Связи

| Связь | Кардинальность | Реализация |
|---|---|---|
| Заказчик — заказ покупателя | 1 : N | `customer_order.customer_id` |
| Организация — заказ покупателя | 1 : N | `customer_order.executor_id` |
| Заказ — строки заказа | 1 : N | `customer_order_item.order_id` |
| Продукция — строки заказа | 1 : N | `customer_order_item.product_id` |
| Продукция — спецификация | 1 : 1 | `specification.product_id UNIQUE` |
| Спецификация — материалы | M : N | `specification_material` |
| Спецификация — операции | M : N | `specification_operation` |
| Продукция — цены | 1 : N | `product_price` |
| Материал — цены | 1 : N | `material_price` |
| Заказ на производство — материалы | M : N | `production_material` |
