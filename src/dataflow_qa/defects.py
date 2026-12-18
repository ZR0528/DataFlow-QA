"""在分析库中独立注入演示缺陷；full_sync 可将其恢复为干净数据。"""

from decimal import Decimal
from typing import Any, Dict

from dataflow_qa.config import Settings
from dataflow_qa.db import connect


DEFECTS = ("duplicate", "null", "negative", "orphan", "missing")
TARGET_COLUMNS = "order_id, order_no, customer_id, amount_yuan, order_date, status"


def _canonical_order_no(settings: Settings) -> str:
    with connect(settings, settings.src_db_name) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT order_no FROM orders ORDER BY order_id LIMIT 1")
            row = cursor.fetchone()
    if row is None:
        raise RuntimeError("源库没有订单；请先执行 seed-data")
    return row["order_no"]


def inject_defect(settings: Settings, defect: str) -> Dict[str, Any]:
    """注入一种缺陷；再次注入同一类型不会继续增加异常行数。"""
    if defect not in DEFECTS:
        raise ValueError("缺陷类型必须是：{}".format(", ".join(DEFECTS)))
    order_no = _canonical_order_no(settings)
    description = {
        "duplicate": "复制一行订单但保留相同订单号",
        "null": "将目标订单状态设为空值",
        "negative": "将目标订单金额设为 -1.00 元",
        "orphan": "将目标订单 customer_id 改成不存在的 ID",
        "missing": "从目标库删除一行订单模拟同步丢失",
    }[defect]

    changed = False
    with connect(settings, settings.dw_db_name) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT {} FROM orders WHERE order_no = %s ORDER BY order_id LIMIT 1".format(
                    TARGET_COLUMNS
                ),
                (order_no,),
            )
            row = cursor.fetchone()
            if defect == "missing":
                if row is not None:
                    cursor.execute(
                        "DELETE FROM orders WHERE order_no = %s LIMIT 1", (order_no,)
                    )
                    changed = cursor.rowcount > 0
            elif row is None:
                raise RuntimeError(
                    "目标库找不到可注入的订单；请先执行 sync 或 reset"
                )
            elif defect == "duplicate":
                cursor.execute(
                    "SELECT COUNT(*) AS total FROM orders WHERE order_no = %s",
                    (order_no,),
                )
                if cursor.fetchone()["total"] < 2:
                    cursor.execute("SELECT COALESCE(MAX(order_id), 0) + 1 AS next_id FROM orders")
                    next_id = cursor.fetchone()["next_id"]
                    cursor.execute(
                        """INSERT INTO orders
                           (order_id, order_no, customer_id, amount_yuan, order_date, status)
                           VALUES (%s, %s, %s, %s, %s, %s)""",
                        (
                            next_id,
                            row["order_no"],
                            row["customer_id"],
                            row["amount_yuan"],
                            row["order_date"],
                            row["status"],
                        ),
                    )
                    changed = True
            elif defect == "null":
                if row["status"] is not None:
                    cursor.execute(
                        "UPDATE orders SET status = NULL WHERE order_no = %s",
                        (order_no,),
                    )
                    changed = cursor.rowcount > 0
            elif defect == "negative":
                if row["amount_yuan"] is None or row["amount_yuan"] >= Decimal("0.00"):
                    cursor.execute(
                        "UPDATE orders SET amount_yuan = -1.00 WHERE order_no = %s",
                        (order_no,),
                    )
                    changed = cursor.rowcount > 0
            elif defect == "orphan":
                cursor.execute("SELECT COALESCE(MAX(customer_id), 0) + 100000 AS orphan_id FROM customers")
                orphan_id = cursor.fetchone()["orphan_id"]
                if row["customer_id"] != orphan_id:
                    cursor.execute(
                        "UPDATE orders SET customer_id = %s WHERE order_no = %s",
                        (orphan_id, order_no),
                    )
                    changed = cursor.rowcount > 0

    return {
        "defect": defect,
        "order_no": order_no,
        "changed": changed,
        "description": description,
    }
