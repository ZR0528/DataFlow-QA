# DataFlow QA

DataFlow QA 是一个面向数据测试、数据库测试和自动化测试学习的 Python 项目。它模拟电商订单从业务库 `src_db` 同步到分析库 `dw_db`，通过六项数据质量规则发现同步和数据缺陷。

当前版本为 **v0.1.1 工程质量与可复现性更新**。它沿用 v0.1 的命令行工具和数据质量规则，补充 GitHub Actions CI、集成测试隔离保护和完整演示流程；没有前端或 Web 服务。

## 能做什么

- 用固定随机种子生成 1,000 位合成客户和 10,000 笔订单。
- 源库以整数“分”存金额；ETL 使用 `Decimal` 换算为目标库的“元”，不经二进制浮点数。
- 每次同步都在目标库事务内完整替换数据，可重复执行。
- 检查行数、非空、订单号唯一、金额/日期/状态、客户引用、逐日订单数和金额对账。
- 独立注入重复订单、空值、负金额、孤儿订单或同步丢失；重复注入同一类缺陷不会不断增加异常，`reset` 可从源库恢复目标数据。
- 检查失败时显示异常数量、最多 5 条示例和定位 SQL。
- 单元测试不依赖数据库；集成测试直接操作 MySQL 8，并覆盖六项规则、五类缺陷、重复注入和恢复。
- GitHub Actions 使用 Python 3.12、启动隔离的 MySQL 8.0.23 服务、运行完整测试并保存 HTML 测试报告 artifact。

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
- 使用 Compose 时，需要 Docker Desktop 和 Docker Compose v2。

## 安装与首次运行

在项目根目录的 PowerShell 执行。先确认 `python --version` 为 Python 3.8 或更高版本：

```powershell
Copy-Item .env.example .env
```

编辑 `.env`：将 `DB_PASSWORD` 设置为本机 MySQL 可用的密码；使用 Docker Compose 时，也将 `MYSQL_ROOT_PASSWORD` 设置为本机练习用的长随机密码，并让两个值一致。模板故意留空密码，Compose 遇到空密码会停止启动。不要把真实 `.env` 提交到 Git。默认数据库端口为 `3307`，只绑定到本机回环地址。

创建 Python 虚拟环境并安装项目和测试依赖：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -e .
```

使用 Docker Compose 启动 MySQL 8：

```powershell
docker compose up -d mysql
```

运行 `docker compose ps`，等 `mysql` 状态显示 `healthy`。

容器健康后，初始化数据库、生成数据、同步并检查：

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

Compose 配置只把 MySQL 端口发布到本机回环地址。默认配置使用 `root` 账号，只适合隔离的本机练习环境。连接已有 MySQL 时，修改 `.env` 中主机、端口和账号，并确认该账号有创建两个数据库、建表及读写数据的权限。应用默认拒绝连接远程数据库；只有专用的非生产数据库才可以显式设置 `DATAFLOW_QA_ALLOW_REMOTE_DATABASE=true`。不要把该选项用于生产数据库。

## 初学者演示：同步、注入、检查、恢复

按上面的步骤启动 MySQL 并完成首次初始化后，逐步观察正常同步、异常检出和恢复：

```powershell
$PY = '.\.venv\Scripts\python.exe'

# 1. 正常全量同步；重复运行不会叠加数据。
& $PY -m dataflow_qa.cli sync
& $PY -m dataflow_qa.cli check

# 2. 在目标库注入一笔负金额。
& $PY -m dataflow_qa.cli inject negative

# 3. 预期检查失败、退出码为 1；输出包含异常示例和定位 SQL。
& $PY -m dataflow_qa.cli check
$LASTEXITCODE

# 4. 从源库恢复目标库，再检查应全部通过。
& $PY -m dataflow_qa.cli reset
& $PY -m dataflow_qa.cli check
```

负金额预期被“金额、日期、订单状态有效性”和逐日汇总对账规则发现。也可以把类型换成 `duplicate`、`null`、`orphan` 或 `missing`；每次演示前先运行 `reset`，保证只观察一种缺陷。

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

第一次注入后，预期“金额、日期、订单状态有效性”和逐日金额对账失败；重置后六项规则应全部通过。其他缺陷可用同样流程逐一演示，每次注入前先执行 `reset`。

## 自动化测试与 HTML 报告

确保本机 MySQL 正在运行，并已在 `.env` 配好连接密码。先创建集成测试覆盖文件：

```powershell
Copy-Item .env.test.example .env.test
```

`.env.test` 会把测试库名设为 `src_db_test` 和 `dw_db_test`，并显式开启 `DATAFLOW_QA_TEST_MODE=1`；数据库地址和密码从 `.env` 读取。集成测试只允许连接本机回环地址，并且会在每个测试前重建测试目标数据。缺少测试标记、连接远程主机或使用不以 `_test` 结尾的数据库名时，测试会在连接数据库前停止。

运行全部单元测试和 MySQL 集成测试，并生成独立 HTML 报告：

```powershell
.\.venv\Scripts\python.exe -m pytest --html=outputs/pytest-report.html --self-contained-html
```

报告路径为 `outputs/pytest-report.html`。单独运行不需要 MySQL 的单元测试：

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit
```

GitHub Actions 在每次 push、pull request 和手动触发时使用 Python 3.12、启动临时 MySQL 8.0.23 服务，运行完整测试，并把 `pytest-html-report` 作为 workflow artifact 保存 14 天。CI 使用的固定密码只服务于一次性、隔离的 CI MySQL，不可用于本机或生产环境。

## 目录结构

```text
src/dataflow_qa/       配置、数据库连接、schema、造数、ETL、校验、缺陷和 CLI
tests/unit/            确定性造数、金额精度等单元测试
tests/integration/     使用 MySQL 8 的质量规则与恢复测试
docs/                  架构、学习路线、面试题、练习任务、进度
compose.yaml           本地 MySQL 8 服务
.env.example           无真实凭据的本地配置模板
.env.test.example      集成测试专用数据库名与测试模式模板
```

## 当前验证边界

本地已验证范围、CI 是否有远程运行记录、未验证的 Docker 启动路径和其他限制，见[开发进度](docs/PROGRESS.md)。工作流文件存在不代表 GitHub Actions 已经实际运行。
