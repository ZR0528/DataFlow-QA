import pytest

from dataflow_qa.config import Settings, validate_test_environment


def _settings(
    db_host="127.0.0.1",
    src_db_name="src_db_test",
    dw_db_name="dw_db_test",
    allow_remote_database=False,
    db_password="test-only-password",
):
    return Settings(
        db_host=db_host,
        db_port=3307,
        db_user="qa_test_user",
        db_password=db_password,
        src_db_name=src_db_name,
        dw_db_name=dw_db_name,
        data_seed=1,
        customers_count=1,
        orders_count=1,
        allow_remote_database=allow_remote_database,
    )


def test_remote_database_is_blocked_by_default():
    with pytest.raises(ValueError, match="默认禁止连接远程数据库"):
        _settings(db_host="mysql.example.com").validate()


def test_remote_database_requires_explicit_nonproduction_opt_in():
    settings = _settings(
        db_host="mysql.example.com", allow_remote_database=True
    )

    settings.validate()


def test_integration_tests_require_explicit_test_mode():
    with pytest.raises(RuntimeError, match="DATAFLOW_QA_TEST_MODE=1"):
        validate_test_environment(_settings(), test_mode=None)


def test_integration_tests_reject_remote_or_non_test_databases():
    with pytest.raises(RuntimeError, match="只允许连接本机 MySQL"):
        validate_test_environment(
            _settings(db_host="mysql.example.com", allow_remote_database=True),
            test_mode="1",
        )

    with pytest.raises(RuntimeError, match="必须以 _test 结尾"):
        validate_test_environment(
            _settings(src_db_name="src_db", dw_db_name="dw_db"),
            test_mode="1",
        )


def test_test_database_requires_a_password():
    with pytest.raises(ValueError, match="DB_PASSWORD 必须设置"):
        _settings(db_password="").validate()
