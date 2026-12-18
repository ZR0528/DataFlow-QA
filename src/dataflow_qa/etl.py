"""源库到分析库的全量 ETL，同步过程可重复执行且金额不经过浮点数。"""

from decimal import Decimal
from typing import Any, Dict, List

from dataflow_qa.config import Settings
from dataflow_qa.db import connect


def convert_fen_to_yuan(amount_fen: int) -> Decimal:
    """将整数分换算成人民币元，使用 Decimal 保证两位小数精度。"""
    return (Decimal(amount_fen) / Decimal("100")).quantize(Decimal("0.01"))


def _read_all(settings: Settings, sql: str, database: str) -> List[Dict[str, Any]]:
    with connect(settings, database) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()


def full_sync(settings: Settings) -> Dict[str, int]:
    """完整替换目标库客户和订单；目标写入使用单一事务。"""
    customers = _read_all(
        settings,
        "SELECT customer_id, customer_name, email, created_at "
        "FROM customers ORDER BY customer_id",
        settings.src_db_name,
    )
    source_orders = _read_all(
        settings,
        "SELECT order_id, order_no, customer_id, amount_fen, order_time, status "
        "FROM orders ORDER BY order_id",
        settings.src_db_name,
    )
    orders = [
        (
            row["order_id"],
            row["order_no"],
            row["customer_id"],
            convert_fen_to_yuan(row["amount_fen"]),
            row["order_time"],
            row["status"],
        )
        for row in source_orders
    ]
    customer_values = [
        (row["customer_id"], row["customer_name"], row["email"], row["created_at"])
        for row in customers
    ]

    with connect(settings, settings.dw_db_name) as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM orders")
            cursor.execute("DELETE FROM customers")
            cursor.executemany(
                """INSERT INTO customers
                   (customer_id, customer_name, email, created_at)
                   VALUES (%s, %s, %s, %s)""",
                customer_values,
            )
            cursor.executemany(
                """INSERT INTO orders
                   (order_id, order_no, customer_id, amount_yuan, order_date, status)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                orders,
            )

    return {"customers": len(customer_values), "orders": len(orders)}
