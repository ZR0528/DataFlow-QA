"""集成测试使用开发者配置的 MySQL 8，并在每个测试前恢复干净目标库。"""

import pytest

from dataflow_qa.config import Settings
from dataflow_qa.data_generation import seed_source_data
from dataflow_qa.etl import full_sync
from dataflow_qa.schema import initialize_databases


@pytest.fixture(scope="session")
def database_settings():
    settings = Settings.from_env()
    initialize_databases(settings)
    seed_source_data(settings, force=False)
    return settings


@pytest.fixture()
def clean_target(database_settings):
    full_sync(database_settings)
    return database_settings
