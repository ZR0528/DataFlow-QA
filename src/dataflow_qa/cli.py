"""命令行入口：初始化、造数、同步、检查、注入缺陷和恢复。"""

import argparse
import json
import sys
from typing import Optional, Sequence

import pymysql

from dataflow_qa.checks import run_all_checks
from dataflow_qa.config import Settings
from dataflow_qa.data_generation import seed_source_data
from dataflow_qa.defects import DEFECTS, inject_defect
from dataflow_qa.etl import full_sync
from dataflow_qa.schema import initialize_databases


def _print_checks(settings: Settings) -> bool:
    results = run_all_checks(settings)
    for result in results:
        status = "通过" if result.passed else "失败"
        print(
            "[{}] {}：异常数据 {} 条".format(
                status, result.name, result.violation_count
            )
        )
        if not result.passed:
            print("  示例记录：{}".format(json.dumps(result.examples, ensure_ascii=False, default=str)))
            print("  定位 SQL：\n{}".format(result.locator_sql))
    passed = all(result.passed for result in results)
    print("质量检查总结果：{}".format("全部通过" if passed else "存在失败项"))
    return passed


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dataflow-qa",
        description="DataFlow QA v0.1：电商订单数据质量测试模块",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init-db", help="创建 src_db、dw_db 及表结构")
    seed_parser = subparsers.add_parser("seed-data", help="生成可复现的源库演示数据")
    seed_parser.add_argument(
        "--force", action="store_true", help="清空并重新生成源库数据"
    )
    subparsers.add_parser("sync", help="将源库全量同步到目标库")
    subparsers.add_parser("check", help="执行六项数据质量检查")
    inject_parser = subparsers.add_parser("inject", help="向目标库注入一种数据缺陷")
    inject_parser.add_argument("defect", choices=DEFECTS)
    subparsers.add_parser("reset", help="从源库重新全量同步以恢复干净目标数据")
    subparsers.add_parser("demo", help="依次初始化、造数、同步并执行检查")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        settings = Settings.from_env()
        if args.command == "init-db":
            initialize_databases(settings)
            print("已创建数据库 {}、{} 及 v0.1 表结构。".format(settings.src_db_name, settings.dw_db_name))
            return 0
        if args.command == "seed-data":
            loaded = seed_source_data(settings, force=args.force)
            print(
                "源库数据已重新生成。" if loaded else "源库已有完整数据，本次未重复插入。"
            )
            return 0
        if args.command == "sync":
            counts = full_sync(settings)
            print("全量同步完成：客户 {} 条，订单 {} 条。".format(counts["customers"], counts["orders"]))
            return 0
        if args.command == "check":
            return 0 if _print_checks(settings) else 1
        if args.command == "inject":
            result = inject_defect(settings, args.defect)
            print(
                "缺陷 {}：{}；订单号 {}；本次{}。".format(
                    result["defect"],
                    result["description"],
                    result["order_no"],
                    "已注入" if result["changed"] else "数据已处于该状态，无需重复注入",
                )
            )
            return 0
        if args.command == "reset":
            counts = full_sync(settings)
            print("目标库已从源库恢复：客户 {} 条，订单 {} 条。".format(counts["customers"], counts["orders"]))
            return 0
        if args.command == "demo":
            initialize_databases(settings)
            loaded = seed_source_data(settings, force=False)
            if loaded:
                print("已生成 {} 位客户和 {} 笔订单。".format(settings.customers_count, settings.orders_count))
            counts = full_sync(settings)
            print("全量同步完成：客户 {} 条，订单 {} 条。".format(counts["customers"], counts["orders"]))
            return 0 if _print_checks(settings) else 1
    except pymysql.MySQLError as exc:
        print(
            "MySQL 操作失败（{}）：{}。请确认 MySQL 正在运行、.env 连接配置正确，"
            "且当前账号有建库和读写权限。".format(type(exc).__name__, exc),
            file=sys.stderr,
        )
        return 2
    except (OSError, RuntimeError, ValueError) as exc:
        print("DataFlow QA 操作失败：{}".format(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
