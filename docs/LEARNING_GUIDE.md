# 学习路线

建议先让项目跑通，再逐层看数据怎样从源库到检查结果。一次只读一个模块，边读边在 VS Code 中使用断点或临时 `print` 观察变量。

## 阅读顺序

1. **`config.py`**：看 `Settings` 如何把环境变量转成整数和字符串；理解 dataclass、默认值、配置校验、`.env`。
2. **`schema.py`**：从 `CREATE TABLE` 开始理解主键、唯一键、外键、`NOT NULL`、索引和 DECIMAL。
3. **`data_generation.py`**：先看两个纯生成函数，再看如何用 `executemany` 装载；学习函数参数、列表/字典、循环、随机种子和 Faker。
4. **`db.py`**：跟踪连接创建、`yield`、异常、commit/rollback 和 `finally`；理解 context manager 与资源释放。
5. **`etl.py`**：从源查询读出字典行，观察金额转换和目标批量插入；学习 ETL、Decimal、事务和幂等全量覆盖。
6. **`checks.py`**：每次只读一个规则；先看 SQL 的 FROM/WHERE，再看计数、样例和 `CheckResult` 如何统一。
7. **`defects.py`**：先读 `duplicate` 或 `null` 分支，跟踪选中订单号、执行 SQL 和返回值；再比较 DELETE 丢失与孤儿引用。
8. **`cli.py`**：将终端参数对应到函数调用；理解 argparse 子命令、退出码及异常提示。
9. **`tests/unit/`**：看纯 Python 输入输出如何断言可复现和金额精度。
10. **`tests/integration/`**：看 pytest fixture 如何初始化 MySQL、生成干净目标数据，并在每个测试前重新同步。

## SQL 阅读提示

- `COUNT(*)`：计数；`GROUP BY ... HAVING COUNT(*) > 1`：找分组重复值。
- `IS NULL`：检查 SQL 空值。`column = NULL` 不会得到预期结果。
- `LEFT JOIN ... WHERE right.id IS NULL`：找左表中没有匹配右表的行。
- `DATE(datetime)`：把时间戳归到自然日；聚合前需要确认业务时区。
- `SUM(DECIMAL)`：精确十进制汇总；不要用 Python `float` 校验货币。
- 定位 SQL 放在 `CheckResult.locator_sql` 中；失败输出的示例用于缩小范围，不是全量异常导出。

## 推荐动手方式

先运行 `demo` 和单元测试，然后只注入一种缺陷：

```powershell
.\.venv\Scripts\python.exe -m dataflow_qa.cli inject duplicate
.\.venv\Scripts\python.exe -m dataflow_qa.cli check
.\.venv\Scripts\python.exe -m dataflow_qa.cli reset
```

在每一步先预测哪几条规则会失败，再对照输出解释原因。完成后从 [练习任务](TASKS.md) 选一项修改，并补一个能复现需求的测试。不要把模板中已有代码误认为是自己的独立开发经历；求职展示时应能亲自解释和修改每个关键决定。
