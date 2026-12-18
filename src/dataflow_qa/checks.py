"""六项数据质量规则：返回异常数、示例记录和可定位 SQL。"""

from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any, Dict, List

from dataflow_qa.config import Settings
from dataflow_qa.db import connect


VALID_STATUSES = ("pending", "paid", "shipped", "cancelled", "refunded")
SAMPLE_LIMIT = 5


@dataclass
class CheckResult:
    code: str
    name: str
    passed: bool
    violation_count: int
    examples: List[Dict[str, Any]]
    locator_sql: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _query(
    settings: Settings, database: str, sql: str, params=None
) -> List[Dict[str, Any]]:
    with connect(settings, database) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()


def _one(settings: Settings, database: str, sql: str) -> Dict[str, Any]:
    with connect(settings, database) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchone()


def _result(
    code: str,
    name: str,
    count: int,
    examples: List[Dict[str, Any]],
    sql: str,
) -> CheckResult:
    return CheckResult(
        code=code,
        name=name,
        passed=(count == 0),
        violation_count=int(count),
        examples=list(examples),
        locator_sql=sql.strip(),
    )


def check_row_counts(settings: Settings) -> CheckResult:
    """分别核对 customers 和 orders 行数；异常数为总行数差额。"""
    examples = []
    total_difference = 0
    for table in ("customers", "orders"):
        source = _one(
            settings, settings.src_db_name, "SELECT COUNT(*) AS total FROM `{}`".format(table)
        )["total"]
        target = _one(
            settings, settings.dw_db_name, "SELECT COUNT(*) AS total FROM `{}`".format(table)
        )["total"]
        difference = abs(source - target)
        total_difference += difference
        if difference:
            examples.append(
                {
                    "table": table,
                    "source_count": source,
                    "target_count": target,
                    "absolute_difference": difference,
                }
            )
    sql = """-- 在 src_db 与 dw_db 分别执行并比较结果
SELECT 'customers' AS table_name, COUNT(*) AS total FROM customers;
SELECT 'orders' AS table_name, COUNT(*) AS total FROM orders;"""
    return _result("row_count", "源库与目标库行数一致性", total_difference, examples, sql)


def check_required_fields(settings: Settings) -> CheckResult:
    customer_sql = """SELECT 'customers' AS table_name, customer_id AS record_id,
        customer_name, email, created_at
        FROM customers
        WHERE customer_name IS NULL OR email IS NULL OR created_at IS NULL"""
    order_sql = """SELECT 'orders' AS table_name, order_id AS record_id,
        order_no, customer_id, amount_yuan, order_date, status
        FROM orders
        WHERE order_no IS NULL OR customer_id IS NULL OR amount_yuan IS NULL
           OR order_date IS NULL OR status IS NULL"""
    customer_count = _one(
        settings,
        settings.dw_db_name,
        "SELECT COUNT(*) AS total FROM customers "
        "WHERE customer_name IS NULL OR email IS NULL OR created_at IS NULL",
    )["total"]
    order_count = _one(
        settings,
        settings.dw_db_name,
        "SELECT COUNT(*) AS total FROM orders "
        "WHERE order_no IS NULL OR customer_id IS NULL OR amount_yuan IS NULL "
        "OR order_date IS NULL OR status IS NULL",
    )["total"]
    customer_examples = _query(
        settings,
        settings.dw_db_name,
        "{} LIMIT {}".format(customer_sql, SAMPLE_LIMIT),
    )
    order_examples = _query(
        settings,
        settings.dw_db_name,
        "{} LIMIT {}".format(order_sql, SAMPLE_LIMIT),
    )
    examples = (list(customer_examples) + list(order_examples))[:SAMPLE_LIMIT]
    locator = "{} LIMIT {};\n{} LIMIT {};".format(
        customer_sql, SAMPLE_LIMIT, order_sql, SAMPLE_LIMIT
    )
    return _result(
        "required_fields",
        "关键字段非空",
        customer_count + order_count,
        examples,
        locator,
    )


def check_unique_order_numbers(settings: Settings) -> CheckResult:
    grouped_sql = """SELECT order_no, COUNT(*) AS duplicate_count
        FROM orders GROUP BY order_no HAVING COUNT(*) > 1"""
    count = _one(
        settings,
        settings.dw_db_name,
        "SELECT COALESCE(SUM(duplicate_count - 1), 0) AS total FROM ({}) AS d".format(
            grouped_sql
        ),
    )["total"]
    examples = _query(
        settings,
        settings.dw_db_name,
        "{} ORDER BY duplicate_count DESC, order_no LIMIT {}".format(
            grouped_sql, SAMPLE_LIMIT
        ),
    )
    return _result(
        "unique_order_no",
        "订单号唯一性",
        count,
        examples,
        "{} ORDER BY duplicate_count DESC, order_no LIMIT {};".format(
            grouped_sql, SAMPLE_LIMIT
        ),
    )


def check_valid_values(settings: Settings) -> CheckResult:
    invalid_predicate = """amount_yuan < 0
        OR order_date < '2000-01-01 00:00:00'
        OR order_date >= '2101-01-01 00:00:00'
        OR (status IS NOT NULL AND status NOT IN
            ('pending', 'paid', 'shipped', 'cancelled', 'refunded'))"""
    count = _one(
        settings,
        settings.dw_db_name,
        "SELECT COUNT(*) AS total FROM orders WHERE {}".format(invalid_predicate),
    )["total"]
    examples = _query(
        settings,
        settings.dw_db_name,
        "SELECT order_id, order_no, amount_yuan, order_date, status "
        "FROM orders WHERE {} ORDER BY order_id LIMIT {}".format(
            invalid_predicate, SAMPLE_LIMIT
        ),
    )
    return _result(
        "valid_values",
        "金额、日期、订单状态有效性",
        count,
        examples,
        "SELECT order_id, order_no, amount_yuan, order_date, status "
        "FROM orders WHERE {} ORDER BY order_id LIMIT {};".format(
            invalid_predicate, SAMPLE_LIMIT
        ),
    )


def check_references(settings: Settings) -> CheckResult:
    sql = """SELECT o.order_id, o.order_no, o.customer_id
        FROM orders AS o
        LEFT JOIN customers AS c ON c.customer_id = o.customer_id
        WHERE c.customer_id IS NULL"""
    count = _one(
        settings,
        settings.dw_db_name,
        "SELECT COUNT(*) AS total FROM orders AS o "
        "LEFT JOIN customers AS c ON c.customer_id = o.customer_id "
        "WHERE c.customer_id IS NULL",
    )["total"]
    examples = _query(
        settings,
        settings.dw_db_name,
        "{} ORDER BY o.order_id LIMIT {}".format(sql, SAMPLE_LIMIT),
    )
    return _result(
        "referential_integrity",
        "客户与订单引用完整性",
        count,
        examples,
        "{} ORDER BY o.order_id LIMIT {};".format(sql, SAMPLE_LIMIT),
    )


def _daily_totals(settings: Settings, database: str, time_column: str, amount_column: str):
    sql = """SELECT DATE({}) AS order_day, COUNT(*) AS order_count,
        SUM({}) AS total_amount
        FROM orders GROUP BY DATE({})""".format(
        time_column, amount_column, time_column
    )
    rows = _query(settings, database, sql)
    return {row["order_day"]: row for row in rows}


def check_daily_reconciliation(settings: Settings) -> CheckResult:
    """比较逐日笔数与金额；源库金额分先换算成元再以 Decimal 比较。"""
    source = _daily_totals(
        settings, settings.src_db_name, "order_time", "amount_fen"
    )
    target = _daily_totals(
        settings, settings.dw_db_name, "order_date", "amount_yuan"
    )
    mismatches = []
    for day in sorted(set(source) | set(target), key=lambda value: str(value)):
        source_row = source.get(day)
        target_row = target.get(day)
        source_count = source_row["order_count"] if source_row else 0
        target_count = target_row["order_count"] if target_row else 0
        source_amount = (
            Decimal(source_row["total_amount"]) / Decimal("100")
            if source_row and source_row["total_amount"] is not None
            else Decimal("0.00")
        )
        target_amount = (
            Decimal(target_row["total_amount"])
            if target_row and target_row["total_amount"] is not None
            else Decimal("0.00")
        )
        if source_count != target_count or source_amount != target_amount:
            mismatches.append(
                {
                    "order_date": day,
                    "source_order_count": source_count,
                    "target_order_count": target_count,
                    "source_total_yuan": source_amount,
                    "target_total_yuan": target_amount,
                }
            )
    source_sql = """SELECT DATE(order_time) AS order_day, COUNT(*) AS order_count,
        SUM(amount_fen) / 100 AS total_yuan FROM orders
        GROUP BY DATE(order_time) ORDER BY order_day"""
    target_sql = """SELECT DATE(order_date) AS order_day, COUNT(*) AS order_count,
        SUM(amount_yuan) AS total_yuan FROM orders
        GROUP BY DATE(order_date) ORDER BY order_day"""
    return _result(
        "daily_reconciliation",
        "跨库按日期汇总订单数量和金额对账",
        len(mismatches),
        mismatches[:SAMPLE_LIMIT],
        "-- 分别在 src_db 与 dw_db 执行并比较日期、笔数和金额\n{};\n{};".format(
            source_sql, target_sql
        ),
    )


def run_all_checks(settings: Settings) -> List[CheckResult]:
    """顺序执行六项规则；连接异常会向上传递，避免伪装成测试失败。"""
    checks = (
        check_row_counts,
        check_required_fields,
        check_unique_order_numbers,
        check_valid_values,
        check_references,
        check_daily_reconciliation,
    )
    return [check(settings) for check in checks]
