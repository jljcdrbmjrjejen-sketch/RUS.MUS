# -*- coding: utf-8 -*-
"""
Инициализация БД «Молочный комбинат» и импорт исходных документов.

Что делает скрипт:
  1. пересоздаёт файл db/milk_factory.db;
  2. выполняет db/schema.sql и db/views.sql;
  3. импортирует заказчиков из «Заказчики.json»;
  4. загружает справочники продукции/материалов и цены из «Цены.xlsx»;
  5. загружает спецификацию из «Спецификация.xlsx»;
  6. загружает производство из «Производство.xlsx»;
  7. загружает заказ покупателя из «Заказ покупателя.xlsx»;
  8. загружает себестоимость материалов из «Расчет стоимости продукции.xlsx».

Запуск:  python scripts/init_db.py
"""

import json
import re
import sqlite3
from datetime import date
from pathlib import Path

import openpyxl

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DB_DIR = BASE_DIR / "db"
DB_PATH = DB_DIR / "milk_factory.db"
SCHEMA_PATH = DB_DIR / "schema.sql"
VIEWS_PATH = DB_DIR / "views.sql"

MONTHS = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4, "мая": 5, "июня": 6,
    "июля": 7, "августа": 8, "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12,
}


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def clean(value):
    """Строка без лишних пробелов (None остаётся None)."""
    if value is None:
        return None
    return re.sub(r"\s+", " ", str(value).replace("\xa0", " ")).strip()


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def parse_ru_date(text):
    """'6 июня 2025 г.' -> '2025-06-06'."""
    m = re.search(r"(\d{1,2})\s+([а-яё]+)\s+(\d{4})", clean(text).lower())
    if not m:
        raise ValueError(f"Не удалось разобрать дату: {text!r}")
    day, month_name, year = m.groups()
    return date(int(year), MONTHS[month_name], int(day)).isoformat()


def sheet_rows(filename):
    """Все непустые строки первого листа Excel-документа."""
    wb = openpyxl.load_workbook(DATA_DIR / filename, data_only=True)
    ws = wb.worksheets[0]
    rows = []
    for row in ws.iter_rows(values_only=True):
        if any(v is not None for v in row):
            rows.append(list(row))
    return rows


def numbers(row, start=1):
    return [v for v in row[start:] if is_number(v)]


# ---------------------------------------------------------------------------
# Разбор документов
# ---------------------------------------------------------------------------
def parse_customers():
    with open(DATA_DIR / "Заказчики.json", encoding="utf-8-sig") as f:
        raw = json.load(f)
    result = []
    for item in raw:
        result.append({
            "customer_id": clean(item.get("id")),
            "name": clean(item.get("name")),
            "inn": clean(item.get("inn")) or None,
            "address": clean(item.get("addres")),   # в исходнике поле называется addres
            "phone": clean(item.get("phone")),
            "is_salesman": 1 if item.get("salesman") else 0,
            "is_buyer": 1 if item.get("buyer") else 0,
        })
    return result


def parse_specification():
    rows = sheet_rows("Спецификация.xlsx")
    product_name = None
    product_qty, product_unit = None, "шт"
    materials = []
    in_materials = False
    for row in rows:
        cells = [clean(v) for v in row]
        label = cells[1] if len(cells) > 1 else None
        if label == "Материалы":
            in_materials = True
            continue
        if label and label.startswith("Продукция:"):
            product_name = cells[3]
        elif label and label.startswith("Количество:"):
            m = re.search(r"(\d+[.,]?\d*)", cells[3] or "")
            if m:
                product_qty = float(m.group(1).replace(",", "."))
            if cells[3] and "шт" in cells[3]:
                product_unit = "шт"
        elif in_materials and label:
            unit = next((c for c in cells if c in ("кг", "шт", "л", "г")), None)
            qty = numbers(row)
            if qty:
                materials.append({"name": label, "unit": unit or "кг", "qty": qty[0]})
    if not product_name or not materials:
        raise ValueError("Спецификация: не найдены продукция или материалы")
    return {
        "name": "Основная Сметана 15%",
        "product_name": product_name,
        "product_qty": product_qty or 1,
        "product_unit": product_unit,
        "materials": materials,
    }


def parse_production():
    rows = sheet_rows("Производство.xlsx")
    title = None
    product = None
    materials = []
    in_materials = False
    for row in rows:
        cells = [clean(v) for v in row]
        if cells[1] and str(cells[1]).startswith("Производство №"):
            title = cells[1]
        if cells[1] == "Материалы":
            in_materials = True
            continue
        if cells[1] and cells[1].isdigit() and cells[3]:
            name = cells[3]
            code = next((c for c in cells if c and c.startswith("НФ-")), None)
            unit = next((c for c in cells if c in ("кг", "шт", "л", "г")), None)
            qty = numbers(row)
            item = {"name": name, "code": code, "unit": unit, "qty": qty[0] if qty else None}
            if not in_materials:
                product = item
            else:
                materials.append(item)
    if not title or not product or not materials:
        raise ValueError("Производство: не удалось разобрать документ")
    m = re.search(r"№\s*(\d+)\s+от\s+(.+)", title)
    return {
        "doc_no": m.group(1),
        "production_date": parse_ru_date(m.group(2)),
        "product": product,
        "materials": materials,
    }


def parse_prices():
    rows = sheet_rows("Цены.xlsx")
    prices = []
    for row in rows[1:]:
        name, price = clean(row[0]), row[1]
        if name and is_number(price):
            prices.append({"name": name, "price": float(price)})
    return prices


def parse_calculation():
    """«Расчет стоимости продукции.xlsx» -> себестоимость материалов и продукции."""
    rows = sheet_rows("Расчет стоимости продукции.xlsx")
    material_costs = {}
    product_costs = {}
    for row in rows:
        if len(row) < 5:
            continue
        name, unit, qty, price, total = clean(row[0]), clean(row[1]), row[2], row[3], row[4]
        if not name or name in ("Тип", "Продукция", "Материалы", "Итого"):
            continue
        if is_number(price) and is_number(qty):
            material_costs[name] = float(price)
        elif is_number(total) and unit in ("шт", "кг", "л"):
            product_costs[name] = float(total)
    return {"material_costs": material_costs, "product_costs": product_costs}


def parse_customer_order():
    rows = sheet_rows("Заказ покупателя.xlsx")
    title = executor = customer = None
    items = []
    for row in rows:
        cells = [clean(v) for v in row]
        if cells[1] and str(cells[1]).startswith("Заказ покупателя №"):
            title = cells[1]
        if cells[1] == "Исполнитель:":
            executor = next((c for c in cells[2:] if c), None)
        elif cells[1] == "Заказчик:":
            customer = next((c for c in cells[2:] if c), None)
        elif cells[1] and cells[1].isdigit() and cells[3]:
            nums = numbers(row)
            unit = next((c for c in cells if c in ("шт", "кг", "л", "г")), "шт")
            if len(nums) >= 2:
                items.append({
                    "line_no": int(cells[1]),
                    "name": cells[3],
                    "unit": unit,
                    "qty": nums[0],
                    "price": nums[1],
                })
    if not title or not customer or not items:
        raise ValueError("Заказ покупателя: не удалось разобрать документ")
    m = re.search(r"№\s*(\d+)\s+от\s+(.+)", title)
    return {
        "doc_no": m.group(1),
        "order_date": parse_ru_date(m.group(2)),
        "executor": executor,
        "customer": customer,
        "items": items,
    }


# ---------------------------------------------------------------------------
# Заполнение БД
# ---------------------------------------------------------------------------
def init_db():
    if DB_PATH.exists():
        DB_PATH.unlink()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.executescript(VIEWS_PATH.read_text(encoding="utf-8"))

    customers = parse_customers()
    specification = parse_specification()
    production = parse_production()
    prices = parse_prices()
    calculation = parse_calculation()
    order = parse_customer_order()

    cur = conn.cursor()

    # --- виды цен -----------------------------------------------------------
    cur.executemany(
        "INSERT INTO price_type(code, name) VALUES (?, ?)",
        [("SALE", "Продажная цена"), ("COST", "Себестоимость")],
    )
    price_type = {r["code"]: r["price_type_id"] for r in conn.execute("SELECT * FROM price_type")}

    # --- заказчики (импорт из JSON) -----------------------------------------
    cur.executemany(
        """INSERT INTO customer(customer_id, name, inn, address, phone, is_salesman, is_buyer)
           VALUES (:customer_id, :name, :inn, :address, :phone, :is_salesman, :is_buyer)""",
        customers,
    )

    # --- организация-исполнитель -------------------------------------------
    cur.execute("INSERT INTO organization(name, address) VALUES (?, ?)",
                (order["executor"], "г. Пятигорск"))
    org_id = cur.lastrowid

    # --- материалы и продукция ---------------------------------------------
    material_names = {m["name"] for m in specification["materials"]}
    material_names |= {m["name"] for m in production["materials"]}
    material_names |= set(calculation["material_costs"])

    product_names = {specification["product_name"], production["product"]["name"]}
    product_names |= {i["name"] for i in order["items"]}
    product_names |= {p["name"] for p in prices if p["name"] not in material_names}

    material_units = {m["name"]: m["unit"] for m in specification["materials"] + production["materials"]}
    material_codes = {m["name"]: m["code"] for m in production["materials"] if m.get("code")}
    product_codes = {production["product"]["name"]: production["product"]["code"]}

    material_ids = {}
    for name in sorted(material_names):
        cur.execute("INSERT INTO material(code, name, unit) VALUES (?, ?, ?)",
                    (material_codes.get(name), name, material_units.get(name, "кг")))
        material_ids[name] = cur.lastrowid

    product_ids = {}
    for name in sorted(product_names):
        cur.execute("INSERT INTO product(code, name, unit) VALUES (?, ?, ?)",
                    (product_codes.get(name), name, "шт"))
        product_ids[name] = cur.lastrowid

    # --- цены ---------------------------------------------------------------
    price_date = "2025-01-01"
    for item in prices:
        if item["name"] in material_ids:
            cur.execute("""INSERT INTO material_price(material_id, price_type_id, valid_from, price)
                           VALUES (?, ?, ?, ?)""",
                        (material_ids[item["name"]], price_type["SALE"], price_date, item["price"]))
        elif item["name"] in product_ids:
            cur.execute("""INSERT INTO product_price(product_id, price_type_id, valid_from, price)
                           VALUES (?, ?, ?, ?)""",
                        (product_ids[item["name"]], price_type["SALE"], price_date, item["price"]))

    cost_date = "2025-06-01"
    for name, price in calculation["material_costs"].items():
        cur.execute("""INSERT INTO material_price(material_id, price_type_id, valid_from, price)
                       VALUES (?, ?, ?, ?)""",
                    (material_ids[name], price_type["COST"], cost_date, price))

    # --- спецификация -------------------------------------------------------
    cur.execute("""INSERT INTO specification(product_id, name, product_qty, valid_from)
                   VALUES (?, ?, ?, ?)""",
                (product_ids[specification["product_name"]], specification["name"],
                 specification["product_qty"], cost_date))
    spec_id = cur.lastrowid
    for m in specification["materials"]:
        cur.execute("""INSERT INTO specification_material(specification_id, material_id, norm_qty)
                       VALUES (?, ?, ?)""", (spec_id, material_ids[m["name"]], m["qty"]))

    # --- производство -------------------------------------------------------
    cur.execute("""INSERT INTO production_order(doc_no, production_date, product_id, qty, specification_id)
                   VALUES (?, ?, ?, ?, ?)""",
                (production["doc_no"], production["production_date"],
                 product_ids[production["product"]["name"]], production["product"]["qty"], spec_id))
    production_id = cur.lastrowid
    for m in production["materials"]:
        cur.execute("INSERT INTO production_material(production_id, material_id, qty) VALUES (?, ?, ?)",
                    (production_id, material_ids[m["name"]], m["qty"]))

    # --- заказ покупателя ---------------------------------------------------
    customer_id = next(c["customer_id"] for c in customers if c["name"] == order["customer"])
    cur.execute("""INSERT INTO customer_order(doc_no, order_date, customer_id, executor_id)
                   VALUES (?, ?, ?, ?)""",
                (order["doc_no"], order["order_date"], customer_id, org_id))
    order_id = cur.lastrowid
    for item in order["items"]:
        cur.execute("""INSERT INTO customer_order_item(order_id, line_no, product_id, qty, sale_price)
                       VALUES (?, ?, ?, ?, ?)""",
                    (order_id, item["line_no"], product_ids[item["name"]], item["qty"], item["price"]))

    conn.commit()

    # --- контрольная сводка -------------------------------------------------
    print(f"БД создана: {DB_PATH}")
    for table in ("customer", "product", "material", "product_price", "material_price",
                  "specification", "specification_material", "production_order",
                  "production_material", "customer_order", "customer_order_item"):
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:24} {count:>3} записей")
    print("\nСебестоимость продукции (по спецификации):")
    for r in conn.execute("SELECT product_name, materials_cost, operations_cost, unit_cost, cost_source "
                          "FROM v_product_cost ORDER BY product_name"):
        print(f"  {r['product_name']}: материалы={r['materials_cost']}, операции={r['operations_cost']}, "
              f"итого={r['unit_cost']} ({r['cost_source']})")
    print("\nИтоги заказа покупателя:")
    for r in conn.execute("SELECT doc_no, order_date, customer_name, sale_total, production_cost_total, margin_total "
                          "FROM v_order_cost"):
        print(f"  № {r['doc_no']} от {r['order_date']} ({r['customer_name']}): "
              f"сумма={r['sale_total']}, себестоимость={r['production_cost_total']}, маржа={r['margin_total']}")
    conn.close()


if __name__ == "__main__":
    init_db()
