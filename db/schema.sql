-- ============================================================================
--  ИС «Молочный комбинат» — схема реляционной базы данных
--  СУБД: SQLite 3 (встроенная, не требует отдельного сервера).
--  Модель: 3-я нормальная форма (3НФ), ссылочная целостность через FOREIGN KEY.
--
--  Сущности:
--    customer              — заказчики (покупатели/поставщики);
--    organization          — собственные организации (исполнитель/изготовитель);
--    product               — готовая продукция;
--    material              — материалы (сырьё);
--    price_type            — вид цены (продажная, себестоимость);
--    product_price         — цены продукции по видам и датам;
--    material_price        — цены материалов по видам и датам;
--    specification         — спецификация (рецептура) продукции;
--    specification_material— нормы расхода материалов в спецификации;
--    tech_operation        — справочник технологических операций;
--    specification_operation — операции спецификации и их стоимость;
--    customer_order        — заказ покупателя (шапка);
--    customer_order_item   — строки заказа покупателя;
--    production_order      — заказ на производство (шапка);
--    production_material   — материалы, фактически отпущенные в производство.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- Справочники
-- ---------------------------------------------------------------------------

CREATE TABLE customer (
    customer_id   TEXT    PRIMARY KEY,                 -- код из «Заказчики.json» (9 цифр)
    name          TEXT    NOT NULL,
    inn           TEXT,                                -- ИНН (может отсутствовать)
    address       TEXT,
    phone         TEXT,
    is_salesman   INTEGER NOT NULL DEFAULT 0 CHECK (is_salesman IN (0, 1)),
    is_buyer      INTEGER NOT NULL DEFAULT 0 CHECK (is_buyer    IN (0, 1)),
    CHECK (length(customer_id) = 9 AND customer_id NOT GLOB '*[^0-9]*'),
    CHECK (inn IS NULL OR inn NOT GLOB '*[^0-9]*')
);

CREATE TABLE organization (
    organization_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL UNIQUE,
    inn             TEXT,
    address         TEXT
);

CREATE TABLE product (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    code       TEXT    UNIQUE,                         -- код номенклатуры (например, НФ-00000006)
    name       TEXT    NOT NULL UNIQUE,
    unit       TEXT    NOT NULL
);

CREATE TABLE material (
    material_id INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT    UNIQUE,
    name        TEXT    NOT NULL UNIQUE,
    unit        TEXT    NOT NULL
);

CREATE TABLE price_type (
    price_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
    code          TEXT    NOT NULL UNIQUE,              -- SALE | COST
    name          TEXT    NOT NULL UNIQUE
);

CREATE TABLE tech_operation (
    operation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    code         TEXT    UNIQUE,
    name         TEXT    NOT NULL UNIQUE,
    unit         TEXT
);

-- ---------------------------------------------------------------------------
-- Цены (историчность: цена действует с указанной даты)
-- ---------------------------------------------------------------------------

CREATE TABLE product_price (
    product_id    INTEGER NOT NULL REFERENCES product(product_id)  ON DELETE CASCADE,
    price_type_id INTEGER NOT NULL REFERENCES price_type(price_type_id),
    valid_from    TEXT    NOT NULL,
    price         NUMERIC NOT NULL CHECK (price >= 0),
    PRIMARY KEY (product_id, price_type_id, valid_from),
    CHECK (date(valid_from) = valid_from)
);

CREATE TABLE material_price (
    material_id   INTEGER NOT NULL REFERENCES material(material_id) ON DELETE CASCADE,
    price_type_id INTEGER NOT NULL REFERENCES price_type(price_type_id),
    valid_from    TEXT    NOT NULL,
    price         NUMERIC NOT NULL CHECK (price >= 0),
    PRIMARY KEY (material_id, price_type_id, valid_from),
    CHECK (date(valid_from) = valid_from)
);

-- ---------------------------------------------------------------------------
-- Спецификации (рецептуры) и технологические операции
-- ---------------------------------------------------------------------------

CREATE TABLE specification (
    specification_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id       INTEGER NOT NULL UNIQUE REFERENCES product(product_id),
    name             TEXT    NOT NULL,
    product_qty      NUMERIC NOT NULL CHECK (product_qty > 0),  -- на какое кол-во продукции дана спецификация
    valid_from       TEXT    NOT NULL,
    CHECK (date(valid_from) = valid_from)
);

CREATE TABLE specification_material (
    specification_id INTEGER NOT NULL REFERENCES specification(specification_id) ON DELETE CASCADE,
    material_id      INTEGER NOT NULL REFERENCES material(material_id),
    norm_qty         NUMERIC NOT NULL CHECK (norm_qty > 0),       -- норма расхода на product_qty продукции
    PRIMARY KEY (specification_id, material_id)
);

CREATE TABLE specification_operation (
    specification_id INTEGER NOT NULL REFERENCES specification(specification_id) ON DELETE CASCADE,
    operation_id     INTEGER NOT NULL REFERENCES tech_operation(operation_id),
    norm_qty         NUMERIC NOT NULL DEFAULT 1 CHECK (norm_qty > 0),
    cost             NUMERIC NOT NULL CHECK (cost >= 0),          -- стоимость операции
    PRIMARY KEY (specification_id, operation_id)
);

-- ---------------------------------------------------------------------------
-- Документы
-- ---------------------------------------------------------------------------

CREATE TABLE customer_order (
    order_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_no      TEXT    NOT NULL,
    order_date  TEXT    NOT NULL,
    customer_id TEXT    NOT NULL REFERENCES customer(customer_id),
    executor_id INTEGER NOT NULL REFERENCES organization(organization_id),
    UNIQUE (doc_no, order_date),
    CHECK (date(order_date) = order_date)
);

CREATE TABLE customer_order_item (
    order_id   INTEGER NOT NULL REFERENCES customer_order(order_id) ON DELETE CASCADE,
    line_no    INTEGER NOT NULL,
    product_id INTEGER NOT NULL REFERENCES product(product_id),
    qty        NUMERIC NOT NULL CHECK (qty > 0),
    sale_price NUMERIC NOT NULL CHECK (sale_price >= 0),
    PRIMARY KEY (order_id, line_no)
);

CREATE TABLE production_order (
    production_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_no          TEXT    NOT NULL,
    production_date TEXT    NOT NULL,
    product_id      INTEGER NOT NULL REFERENCES product(product_id),
    qty             NUMERIC NOT NULL CHECK (qty > 0),
    specification_id INTEGER REFERENCES specification(specification_id),
    UNIQUE (doc_no, production_date),
    CHECK (date(production_date) = production_date)
);

CREATE TABLE production_material (
    production_id INTEGER NOT NULL REFERENCES production_order(production_id) ON DELETE CASCADE,
    material_id   INTEGER NOT NULL REFERENCES material(material_id),
    qty           NUMERIC NOT NULL CHECK (qty > 0),
    PRIMARY KEY (production_id, material_id)
);

-- ---------------------------------------------------------------------------
-- Индексы для внешних ключей и поиска
-- ---------------------------------------------------------------------------
CREATE INDEX idx_customer_name        ON customer(name);
CREATE INDEX idx_order_customer       ON customer_order(customer_id);
CREATE INDEX idx_order_date           ON customer_order(order_date);
CREATE INDEX idx_order_item_product   ON customer_order_item(product_id);
CREATE INDEX idx_production_product   ON production_order(product_id);
CREATE INDEX idx_spec_material        ON specification_material(material_id);
CREATE INDEX idx_product_price_type   ON product_price(price_type_id);
CREATE INDEX idx_material_price_type  ON material_price(price_type_id);
