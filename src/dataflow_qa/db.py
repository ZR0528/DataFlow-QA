"""PyMySQL 连接入口：所有连接在离开 with 块时提交或回滚并关闭。"""

from contextlib import contextmanager
from typing import Iterator, Optional

import pymysql
from pymysql.cursors import DictCursor

from dataflow_qa.config import Settings


@contextmanager
def connect(
    settings: Settings, database: Optional[str] = None
) -> Iterator[pymysql.connections.Connection]:
    """创建字典游标连接，保证异常时回滚、结束时关闭资源。"""
    kwargs = {
        "host": settings.db_host,
        "port": settings.db_port,
        "user": settings.db_user,
        "password": settings.db_password,
        "connect_timeout": settings.connect_timeout,
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "autocommit": False,
    }
    if database:
        kwargs["database"] = database

    connection = pymysql.connect(**kwargs)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def database_identifier(name: str) -> str:
    """校验后引用配置中的库名，避免将任意文本拼入 SQL。"""
    if not name or not name.replace("_", "").isalnum():
        raise ValueError("数据库名只能包含字母、数字和下划线")
    return "`{}`".format(name)
