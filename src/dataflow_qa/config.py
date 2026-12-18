"""读取本地环境变量，并集中管理数据库连接配置。"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
import os


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_user: str
    db_password: str
    src_db_name: str
    dw_db_name: str
    data_seed: int
    customers_count: int
    orders_count: int
    connect_timeout: int = 5

    @classmethod
    def from_env(cls, env_file: Optional[str] = None) -> "Settings":
        """加载项目根目录 .env；未设置的值采用仅供本地演示的默认值。"""
        path = Path(env_file) if env_file else Path.cwd() / ".env"
        load_dotenv(dotenv_path=path, override=False)

        settings = cls(
            db_host=os.getenv("DB_HOST", "127.0.0.1"),
            db_port=int(os.getenv("DB_PORT", "3307")),
            db_user=os.getenv("DB_USER", "root"),
            db_password=os.getenv(
                "DB_PASSWORD", "replace_me_for_local_development"
            ),
            src_db_name=os.getenv("SRC_DB_NAME", "src_db"),
            dw_db_name=os.getenv("DW_DB_NAME", "dw_db"),
            data_seed=int(os.getenv("DATA_SEED", "20261217")),
            customers_count=int(os.getenv("CUSTOMERS_COUNT", "1000")),
            orders_count=int(os.getenv("ORDERS_COUNT", "10000")),
            connect_timeout=int(os.getenv("DB_CONNECT_TIMEOUT", "5")),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if self.db_port < 1 or self.db_port > 65535:
            raise ValueError("DB_PORT 必须在 1 到 65535 之间")
        if self.connect_timeout < 1:
            raise ValueError("DB_CONNECT_TIMEOUT 必须大于 0")
        if self.customers_count < 1 or self.orders_count < 1:
            raise ValueError("CUSTOMERS_COUNT 和 ORDERS_COUNT 必须大于 0")
        if self.src_db_name == self.dw_db_name:
            raise ValueError("SRC_DB_NAME 和 DW_DB_NAME 必须是不同的逻辑库")
        for name in (self.src_db_name, self.dw_db_name):
            if not name.replace("_", "").isalnum():
                raise ValueError("数据库名只能包含字母、数字和下划线")
