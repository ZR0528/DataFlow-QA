"""固定随机种子生成完全合成的演示客户和订单数据。"""

import random
from datetime import datetime, timedelta
from typing import Any, Dict, List

from faker import Faker

from dataflow_qa.config import Settings
from dataflow_qa.db import connect


STATUSES = ("pending", "paid", "shipped", "cancelled", "refunded")
DATA_START = datetime(2025, 1, 1, 0, 0, 0)
DATA_DAYS = 365


def generate_customers(count: int, seed: int) -> List[Dict[str, Any]]:
    """生成稳定 ID、唯一 example.test 邮箱和固定日期范围内的客户。"""
    fake = Faker("zh_CN")
    fake.seed_instance(seed)
    rng = random.Random(seed)
    result = []
    for customer_id in range(1, count + 1):
        created_at = datetime(2023, 1, 1) + timedelta(
            days=rng.randint(0, 729), seconds=rng.randint(0, 86399)
        )
        result.append(
            {
                "customer_id": customer_id,
                "customer_name": fake.name(),
                "email": "customer{:04d}@example.test".format(customer_id),
                "created_at": created_at,
            }
        )
    return result


def generate_orders(
    count: int, customer_count: int, seed: int
) -> List[Dict[str, Any]]:
    """生成订单，金额以整数分保存，订单号按 ID 固定。"""
    if customer_count < 1:
        raise ValueError("生成订单至少需要一位客户")
    rng = random.Random(seed + 1)
    result = []
    for order_id in range(1, count + 1):
        order_time = DATA_START + timedelta(
            days=rng.randrange(DATA_DAYS), seconds=rng.randrange(86400)
        )
        result.append(
            {
                "order_id": order_id,
                "order_no": "DF-{}-{:08d}".format(order_time.year, order_id),
                "customer_id": rng.randint(1, customer_count),
                "amount_fen": rng.randint(100, 2500000),
                "order_time": order_time,
                "status": rng.choice(STATUSES),
            }
        )
    return result


def seed_source_data(settings: Settings, force: bool = False) -> bool:
    """装载可复现源数据；已完整装载时不重复插入，--force 会重建源数据。"""
    with connect(settings, settings.src_db_name) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM customers")
            customers_count = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM orders")
            orders_count = cursor.fetchone()["total"]

    if (
        not force
        and customers_count == settings.customers_count
        and orders_count == settings.orders_count
    ):
        return False
    if not force and (customers_count or orders_count):
        raise RuntimeError(
            "源库数据不是空库或预期完整数据；如需重新生成，请使用 seed-data --force"
        )

    customers = generate_customers(settings.customers_count, settings.data_seed)
    orders = generate_orders(
        settings.orders_count, settings.customers_count, settings.data_seed
    )

    with connect(settings, settings.src_db_name) as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM orders")
            cursor.execute("DELETE FROM customers")
            cursor.executemany(
                """INSERT INTO customers
                   (customer_id, customer_name, email, created_at)
                   VALUES (%s, %s, %s, %s)""",
                [
                    (
                        row["customer_id"],
                        row["customer_name"],
                        row["email"],
                        row["created_at"],
                    )
                    for row in customers
                ],
            )
            cursor.executemany(
                """INSERT INTO orders
                   (order_id, order_no, customer_id, amount_fen, order_time, status)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [
                    (
                        row["order_id"],
                        row["order_no"],
                        row["customer_id"],
                        row["amount_fen"],
                        row["order_time"],
                        row["status"],
                    )
                    for row in orders
                ],
            )
    return True
