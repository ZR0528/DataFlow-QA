"""创建两个逻辑库及其源表、目标表。"""

from dataflow_qa.config import Settings
from dataflow_qa.db import connect, database_identifier


def initialize_databases(settings: Settings) -> None:
    """以 utf8mb4 创建两个数据库和 v0.1 所需表结构。"""
    src = database_identifier(settings.src_db_name)
    dw = database_identifier(settings.dw_db_name)
    with connect(settings) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "CREATE DATABASE IF NOT EXISTS {} "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci".format(src)
            )
            cursor.execute(
                "CREATE DATABASE IF NOT EXISTS {} "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci".format(dw)
            )

    source_tables = [
        """CREATE TABLE IF NOT EXISTS customers (
            customer_id INT NOT NULL PRIMARY KEY,
            customer_name VARCHAR(100) NOT NULL,
            email VARCHAR(255) NOT NULL UNIQUE,
            created_at DATETIME NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
        """CREATE TABLE IF NOT EXISTS orders (
            order_id BIGINT NOT NULL PRIMARY KEY,
            order_no VARCHAR(32) NOT NULL UNIQUE,
            customer_id INT NOT NULL,
            amount_fen BIGINT NOT NULL,
            order_time DATETIME NOT NULL,
            status VARCHAR(20) NOT NULL,
            INDEX idx_source_orders_customer (customer_id),
            INDEX idx_source_orders_time (order_time),
            CONSTRAINT fk_source_orders_customer
                FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
    ]
    target_tables = [
        """CREATE TABLE IF NOT EXISTS customers (
            customer_id INT NOT NULL PRIMARY KEY,
            customer_name VARCHAR(100) NULL,
            email VARCHAR(255) NULL,
            created_at DATETIME NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
        """CREATE TABLE IF NOT EXISTS orders (
            order_id BIGINT NOT NULL PRIMARY KEY,
            order_no VARCHAR(32) NULL,
            customer_id INT NULL,
            amount_yuan DECIMAL(14, 2) NULL,
            order_date DATETIME NULL,
            status VARCHAR(20) NULL,
            INDEX idx_target_orders_no (order_no),
            INDEX idx_target_orders_customer (customer_id),
            INDEX idx_target_orders_date (order_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
    ]

    for database_name, statements in (
        (settings.src_db_name, source_tables),
        (settings.dw_db_name, target_tables),
    ):
        with connect(settings, database_name) as connection:
            with connection.cursor() as cursor:
                for statement in statements:
                    cursor.execute(statement)
