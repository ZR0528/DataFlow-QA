# DataFlow QA

DataFlow QA 是一个面向数据测试、数据库测试和自动化测试学习的 Python 项目。它模拟电商订单从业务库 `src_db` 同步到分析库 `dw_db`，通过六项数据质量规则发现同步和数据缺陷。

当前版本为 **v0.1 数据质量测试模块**，仅包含命令行工具、MySQL 表结构、数据生成、全量 ETL、质量检查、缺陷注入、pytest 测试和 HTML 报告；没有前端或 Web 服务。

## 能做什么

- 用固定随机种子生成 1,000 位合成客户和 10,000 笔订单。
- 源库以整数“分”存金额；ETL 使用 `Decimal` 换算为目标库的“元”，不经二进制浮点数。
- 每次同步都在目标库事务内完整替换数据，可重复执行。
- 检查行数、非空、订单号唯一、金额/日期/状态、客户引用、逐日订单数和金额对账。
- 独立注入重复订单、空值、负金额、孤儿订单或同步丢失；重复注入同一类缺陷不会不断增加异常，`reset` 可从源库恢复目标数据。
- 检查失败时显示异常数量、最多 5 条示例和定位 SQL。
- 单元测试不依赖数据库；集成测试直接操作 MySQL 8，并覆盖六项规则、五类缺陷、重复注入和恢复。

## 架构

```text
Faker + 固定 seed
        │
        ▼
src_db (customers, orders: amount_fen)
        │  Python 全量读取、Decimal 换算、事务写入
        ▼
dw_db (customers, orders: amount_yuan)
        │
        ├── 六项 QA 检查 ── 异常数量 / 示例 / 定位 SQL
        └── 缺陷注入 ────── 重复、空值、负金额、孤儿、丢失
```

两个逻辑库默认运行在同一个 MySQL 服务中，便于本地学习和逐库对账。目标库不对订单号或客户引用添加唯一/外键约束，是为了让 QA 检查能够发现由同步过程产生的脏数据；源库保留必要约束。

模块职责、金额/事务设计和数据流见 [系统架构](docs/ARCHITECTURE.md)。

## 环境要求

- Windows 10/11、PowerShell、Python 3.8 或更高版本。
- MySQL 8.0。可以使用 Docker Compose，也可以连接已有 MySQL 8 实例。
- Git（可选，用于版本管理）。

## 安装与首次运行

在项目根目录的 PowerShell 执行：

```powershell
Copy-Item .env.example .env
```

编辑 `.env`：将 `MYSQL_ROOT_PASSWORD` 和 `DB_PASSWORD` 改为本机 MySQL 可用的凭据；不要把真实 `.env` 提交到 Git。使用 Docker Compose 时，这两个变量应保持一致。默认数据库端口为 `3307`，只绑定到本机回环地址。

创建 Python 虚拟环境并安装项目和测试依赖：

```powershell
py -3.8 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -e .
```

使用 Docker Compose 启动 MySQL 8：

```powershell
docker compose up -d mysql
```

等待容器健康检查通过，再初始化数据库、生成数据、同步并检查：

```powershell
.\.venv\Scripts\python.exe -m dataflow_qa.cli init-db
.\.venv\Scripts\python.exe -m dataflow_qa.cli seed-data
.\.venv\Scripts\python.exe -m dataflow_qa.cli sync
.\.venv\Scripts\python.exe -m dataflow_qa.cli check
```

也可以用一条命令完成演示（不会覆盖已有的完整源数据）：

```powershell
.\.venv\Scripts\python.exe -m dataflow_qa.cli demo
```

默认配置使用 `root` 账号，适合隔离的本机练习环境。连接已有 MySQL 时，修改 `.env` 中主机、端口和账号，并确认该账号有创建两个数据库、建表及读写数据的权限。不要在共享或生产数据库上运行集成测试，因为测试会清空并重建 `dw_db` 中的表数据。

## 日常命令

| 命令 | 作用 |
|---|---|
| `python -m dataflow_qa.cli init-db` | 创建 `src_db`、`dw_db` 和表结构 |
| `python -m dataflow_qa.cli seed-data` | 在空源库中生成可复现数据；数据已完整时不重复插入 |
| `python -m dataflow_qa.cli seed-data --force` | 清空并重新生成源数据 |
| `python -m dataflow_qa.cli sync` | 全量同步源库到目标库 |
| `python -m dataflow_qa.cli check` | 执行六项检查；有失败时返回退出码 1 |
| `python -m dataflow_qa.cli inject negative` | 注入负金额（类型也可为 `duplicate`、`null`、`orphan`、`missing`） |
| `python -m dataflow_qa.cli reset` | 从源库重建目标数据，清除目标库演示缺陷 |
| `python -m dataflow_qa.cli demo` | 初始化、造数、同步并检查 |

以上示例在 Windows 下可将 `python` 替换为 `\.venv\Scripts\python.exe`。例如：

```powershell
.\.venv\Scripts\python.exe -m dataflow_qa.cli inject negative
.\.venv\Scripts\python.exe -m dataflow_qa.cli check
.\.venv\Scripts\python.exe -m dataflow_qa.cli reset
.\.venv\Scripts\python.exe -m dataflow_qa.cli check
```

第一次注入后，预期“金额、日期、订单状态有效性”和逐日金额对账失败；重置后六项规则应全部通过。其他缺陷可用同样流程逐一演示，每次注入前先执行 `reset`。

## 自动化测试与 HTML 报告

确保 MySQL 正在运行，且 `.env` 指向测试数据库。集成测试会初始化 schema、准备源数据、反复重建目标库：

```powershell
.\.venv\Scripts\python.exe -m pytest
```

生成独立可打开的 HTML 报告：

```powershell
.\.venv\Scripts\python.exe -m pytest --html=outputs/pytest-report.html --self-contained-html
```

报告路径为 `outputs/pytest-report.html`。单独运行不需要 MySQL 的快速单元测试：

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit
```

## 目录结构

```text
src/dataflow_qa/       配置、数据库连接、schema、造数、ETL、校验、缺陷和 CLI
tests/unit/            确定性造数、金额精度等单元测试
tests/integration/     使用 MySQL 8 的质量规则与恢复测试
docs/                  架构、学习路线、面试题、练习任务、进度
compose.yaml           本地 MySQL 8 服务
.env.example           无真实凭据的本地配置模板
```

## 当前验证边界

开发过程中会在 [开发进度](docs/PROGRESS.md) 中记录真实执行过的命令、结果及阻塞。只有实际通过的测试才会标为已验证；Docker 启动、MySQL 集成和 HTML 报告是否成功，以该文件的最新记录为准。
