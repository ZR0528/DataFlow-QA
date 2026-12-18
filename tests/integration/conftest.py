"""集成测试仅操作明确标记的本机测试库。"""

import os
from pathlib import Path

import pytest
from dotenv import load_dotenv

from dataflow_qa.config import Settings, validate_test_environment
from dataflow_qa.data_generation import seed_source_data
from dataflow_qa.etl import full_sync
from dataflow_qa.schema import initialize_databases


@pytest.fixture(scope="session")
def database_settings():
    project_root = Path(__file__).resolve().parents[2]
    test_env_file = project_root / ".env.test"
    if test_env_file.is_file():
        # .env.test 只覆盖测试模式和测试库名；数据库密码仍来自本机 .env。
        load_dotenv(dotenv_path=test_env_file, override=False)

    settings = Settings.from_env(env_file=str(project_root / ".env"))
    validate_test_environment(settings, os.getenv("DATAFLOW_QA_TEST_MODE"))
    initialize_databases(settings)
    seed_source_data(settings, force=False)
    return settings


@pytest.fixture()
def clean_target(database_settings):
    full_sync(database_settings)
    return database_settings
