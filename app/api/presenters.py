# -*- coding: utf-8 -*-
"""Слой представления: преобразование «сырых» строк БД в ответы API.

Правила обработки данных перед выдачей клиенту (Приложение 2.32):
  * строки очищаются от управляющих символов и лишних пробелов;
  * кавычки в наименованиях приводятся к «ёлочкам»;
  * телефон приводится к виду +7 (XXX) XXX-XX-XX;
  * ИНН маскируется: остаются первые 4 и последние 2 цифры;
  * денежные суммы округляются до копеек и выводятся как «1 234,56 ₽»;
  * даты выводятся в формате ДД.ММ.ГГГГ;
  * логические значения и коды заменяются русскими подписями;
  * служебные поля БД (executor_id, price_type_id и т. п.) в ответ не попадают.
"""
import re
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4


# ---------------------------------------------------------------------------
# Преобразования отдельных значений
# ---------------------------------------------------------------------------
def clean_text(value):
    if value is None:
        return None
    text = re.sub(r"[\x00-\x1f\x7f]", " ", str(value))
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def normalize_name(value):
    """ООО "Ассоль" -> ООО «Ассоль»."""
    text = clean_text(value)
    if text is None:
        return None
    return re.sub(r'"([^"]+)"', r"«\1»", text)


def normalize_address(value):
    """'г.Пятигорск' -> 'г. Пятигорск', лишние пробелы убираются."""
    text = clean_text(value)
    if not text:
        return None
    text = re.sub(r"^г\.\s*", "г. ", text)
    text = re.sub(r"\s*,\s*", ", ", text)
    return text


def format_phone(value):
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 11 and digits[0] in "78":
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    else:
        return clean_text(value)
    return f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:9]}-{digits[9:11]}"


def mask_inn(value):
    digits = re.sub(r"\D", "", value or "")
    if not digits:
        return None
    if len(digits) <= 6:
        return "*" * len(digits)
    return digits[:4] + "*" * (len(digits) - 6) + digits[-2:]


def format_money(value):
    if value is None:
        return None
    amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    formatted = f"{amount:,.2f}".replace(",", " ").replace(".", ",")
    return f"{formatted} ₽"


def format_date(value):
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").strftime("%d.%m.%Y")


def yes_no(value):
    return "Да" if value else "Нет"


def cost_source_label(code):
    return {"SPECIFICATION": "Спецификация", "SALE_PRICE": "Прайс-лист"}.get(code, code)


def build_meta(count=None, **extra):
    meta = {
        "request_id": str(uuid4()),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if count is not None:
        meta["count"] = count
    meta.update(extra)
    return meta


# ---------------------------------------------------------------------------
# Представления сущностей
# ---------------------------------------------------------------------------
def present_customer(row):
    roles = []
    if row["is_buyer"]:
        roles.append("Покупатель")
    if row["is_salesman"]:
        roles.append("Поставщик")
    return {
        "customer_id": row["customer_id"],
        "name": normalize_name(row["name"]),
        "inn": mask_inn(row["inn"]),
        "address": normalize_address(row["address"]),
        "phone": format_phone(row["phone"]),
        "roles": roles,
    }


def present_product(row):
    return {
        "product_id": row["product_id"],
        "code": row["code"],
        "name": normalize_name(row["name"]),
        "unit": row["unit"],
        "sale_price": format_money(row["sale_price"]),
    }


def present_material(row):
    return {
        "material_id": row["material_id"],
        "code": row["code"],
        "name": normalize_name(row["name"]),
        "unit": row["unit"],
        "sale_price": format_money(row["sale_price"]),
    }


def present_product_cost(row):
    return {
        "product_id": row["product_id"],
        "product_name": normalize_name(row["product_name"]),
        "materials_cost": format_money(row["materials_cost"]),
        "operations_cost": format_money(row["operations_cost"]),
        "unit_cost": format_money(row["unit_cost"]),
        "cost_source": cost_source_label(row["cost_source"]),
        "sale_price": format_money(row["sale_price"]),
    }


def present_order_summary(row):
    return {
        "order_id": row["order_id"],
        "order_number": f"№ {row['doc_no']} от {format_date(row['order_date'])}",
        "customer_id": row["customer_id"],
        "customer_name": normalize_name(row["customer_name"]),
        "sale_total": format_money(row["sale_total"]),
        "production_cost_total": format_money(row["production_cost_total"]),
        "margin": format_money(row["margin_total"]),
    }


def present_order_line(row):
    return {
        "line_no": row["line_no"],
        "product_id": row["product_id"],
        "product_name": normalize_name(row["product_name"]),
        "unit": row["unit"],
        "quantity": row["qty"],
        "sale_price": format_money(row["sale_price"]),
        "sale_amount": format_money(row["sale_amount"]),
        "unit_cost": format_money(row["unit_cost"]),
        "production_cost": format_money(row["production_cost"]),
        "margin": format_money(row["margin"]),
        "cost_source": cost_source_label(row["cost_source"]),
    }


def present_totals(row):
    return {
        "sale_total": format_money(row["sale_total"]),
        "production_cost_total": format_money(row["production_cost_total"]),
        "margin_total": format_money(row["margin_total"]),
    }


def present_order(order, lines, totals):
    return {
        "order_id": order["order_id"],
        "order_number": f"№ {order['doc_no']}",
        "order_date": format_date(order["order_date"]),
        "customer": {
            "customer_id": order["customer_id"],
            "name": normalize_name(order["customer_name"]),
        },
        "executor": normalize_name(order["executor_name"]),
        "items": [present_order_line(r) for r in lines],
        "totals": present_totals(totals),
    }


def present_order_cost(order_id, lines):
    """Результат запроса задания 3 с расшифровкой по материалам и операциям."""
    items = []
    for row in lines:
        items.append({
            "line_no": row["line_no"],
            "product_name": normalize_name(row["product_name"]),
            "unit": row["unit"],
            "quantity": row["qty"],
            "sale_price": format_money(row["sale_price"]),
            "sale_amount": format_money(row["sale_amount"]),
            "materials_cost": format_money(row["materials_cost"]),
            "operations_cost": format_money(row["operations_cost"]),
            "unit_cost": format_money(row["unit_cost"]),
            "production_cost": format_money(row["production_cost"]),
            "margin": format_money(row["margin"]),
            "cost_source": cost_source_label(row["cost_source"]),
        })

    if lines:
        totals = {
            "sale_total": format_money(lines[0]["order_sale_total"]),
            "production_cost_total": format_money(lines[0]["order_production_cost_total"]),
            "margin_total": format_money(lines[0]["order_margin_total"]),
            "materials_cost_total": format_money(sum(r["materials_cost"] for r in lines)),
            "operations_cost_total": format_money(sum(r["operations_cost"] for r in lines)),
        }
    else:
        totals = {key: format_money(0) for key in
                  ("sale_total", "production_cost_total", "margin_total",
                   "materials_cost_total", "operations_cost_total")}
    return {"order_id": order_id, "items": items, "totals": totals}


def present_production(row):
    return {
        "production_id": row["production_id"],
        "document": f"№ {row['doc_no']} от {format_date(row['production_date'])}",
        "product_id": row["product_id"],
        "product_name": normalize_name(row["product_name"]),
        "unit": row["unit"],
        "quantity": row["qty"],
        "specification": normalize_name(row["specification_name"]),
    }


def present_production_material(row):
    return {
        "material_id": row["material_id"],
        "name": normalize_name(row["name"]),
        "unit": row["unit"],
        "quantity": row["qty"],
    }
