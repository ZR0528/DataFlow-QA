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
    allow_remote_database: bool = False
    connect_timeout: int = 5

    @classmethod
    def from_env(cls, env_file: Optional[str] = None) -> "Settings":
        """加载项目根目录 .env；密码必须显式配置，其余值使用本地演示默认值。"""
        path = Path(env_file) if env_file else Path.cwd() / ".env"
        load_dotenv(dotenv_path=path, override=False)

        settings = cls(
            db_host=os.getenv("DB_HOST", "127.0.0.1"),
            db_port=int(os.getenv("DB_PORT", "3307")),
            db_user=os.getenv("DB_USER", "root"),
            db_password=os.getenv("DB_PASSWORD", ""),
            src_db_name=os.getenv("SRC_DB_NAME", "src_db"),
            dw_db_name=os.getenv("DW_DB_NAME", "dw_db"),
            data_seed=int(os.getenv("DATA_SEED", "20261217")),
            customers_count=int(os.getenv("CUSTOMERS_COUNT", "1000")),
            orders_count=int(os.getenv("ORDERS_COUNT", "10000")),
            allow_remote_database=os.getenv(
                "DATAFLOW_QA_ALLOW_REMOTE_DATABASE", ""
            ).strip().lower()
            in {"1", "true", "yes"},
            connect_timeout=int(os.getenv("DB_CONNECT_TIMEOUT", "5")),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if not self.db_password:
            raise ValueError("DB_PASSWORD 必须设置为目标 MySQL 可用的密码")
        if self.db_port < 1 or self.db_port > 65535:
            raise ValueError("DB_PORT 必须在 1 到 65535 之间")
        if self.connect_timeout < 1:
            raise ValueError("DB_CONNECT_TIMEOUT 必须大于 0")
        if self.customers_count < 1 or self.orders_count < 1:
            raise ValueError("CUSTOMERS_COUNT 和 ORDERS_COUNT 必须大于 0")
        if self.src_db_name == self.dw_db_name:
            raise ValueError("SRC_DB_NAME 和 DW_DB_NAME 必须是不同的逻辑库")
        host = self.db_host.strip().lower().strip("[]")
        local_hosts = {"localhost", "127.0.0.1", "::1"}
        if host not in local_hosts and not self.allow_remote_database:
            raise ValueError(
                "默认禁止连接远程数据库；仅对专用非生产环境设置 "
                "DATAFLOW_QA_ALLOW_REMOTE_DATABASE=true 后重试"
            )
        for name in (self.src_db_name, self.dw_db_name):
            if not name.replace("_", "").isalnum():
                raise ValueError("数据库名只能包含字母、数字和下划线")


def validate_test_environment(settings: Settings, test_mode: Optional[str]) -> None:
    """在集成测试任何建库或写入前，阻止访问远程库和非测试库。"""
    if test_mode != "1":
        raise RuntimeError(
            "运行数据库集成测试前，必须显式设置 DATAFLOW_QA_TEST_MODE=1"
        )

    host = settings.db_host.strip().lower().strip("[]")
    if host not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("集成测试只允许连接本机 MySQL；远程数据库已拒绝")

    unsafe_names = [
        name
        for name in (settings.src_db_name, settings.dw_db_name)
        if not name.lower().endswith("_test")
    ]
    if unsafe_names:
        raise RuntimeError(
            "集成测试数据库名必须以 _test 结尾；拒绝访问：{}".format(
                ", ".join(unsafe_names)
            )
        )
