# 开发进度

最后更新：2026-12-18

## 当前状态

v0.1.1 工程质量与可复现性更新已在本机及 GitHub Actions 完成验证。本次没有增加业务规则或扩展服务。

## 本次完成

- [x] GitHub Actions 工作流：push、pull request 和手动触发；Python 3.12 与 MySQL 8.0.23 服务；执行完整 pytest 套件。
- [x] pytest-html 自包含报告，并作为 `pytest-html-report` workflow artifact 保存 14 天。
- [x] 修正 MySQL 8 默认 `caching_sha2_password` 认证依赖：锁定 `PyMySQL[rsa]`、Python 3.8 可用的 `cryptography==46.0.7`；按 Python 3.8、3.9、3.10+ 区间锁定兼容的 `cffi`，并锁定 `pycparser`。
- [x] 集成测试必须显式启用 `DATAFLOW_QA_TEST_MODE=1`，只允许本机回环地址，且源库、目标库名称必须以 `_test` 结尾；保护校验发生在数据库初始化和写入之前。
- [x] `.env.example` 不含密码默认值；Compose 要求用户显式设置练习用密码；`.env.test` 被 Git 忽略。
- [x] README 安装、测试、HTML 报告和初学者演示步骤已核对；演示覆盖正常同步、负金额注入、异常检查及恢复。
- [x] 更新版本号到 0.1.1。

## 本机实际验证

环境：Windows、Python 3.8.8、MySQL 8.0.23。数据库测试使用项目 `work/` 内独立初始化的数据目录，实例只监听 `127.0.0.1:3307`；库名为 `src_db_test` 和 `dw_db_test`。未连接或修改机器上其他 MySQL 实例。

| 实际命令或操作 | 结果 |
|---|---|
| 安装锁定依赖：`python -m pip install --no-index --find-links work/wheels -r requirements.txt` | 通过；wheel 从 PyPI 文件元数据选取，下载后逐个核对 SHA-256，再离线安装。 |
| `python -m pip install --no-build-isolation -e .` | 通过；安装为 `dataflow-qa 0.1.1`。 |
| `python -m compileall -q src tests` | 通过。 |
| `python -m pip check` | 通过；未发现依赖冲突。 |
| `python -m pytest --html=outputs/pytest-report.html --self-contained-html -q` | **15 passed**：8 个单元测试、7 个 MySQL 集成测试；HTML 文件实际生成。 |
| `python -m dataflow_qa.cli demo` | 通过；生成并同步 1,000 位客户和 10,000 笔订单，六项规则全通过。 |
| CLI 注入 `negative` 后执行 `check` | 预期失败，退出码为 1；有效性规则和逐日金额对账各检出 1 条，并打印示例记录及定位 SQL。 |
| CLI 执行 `reset` 后再次 `check` | 通过；六项规则全部恢复为通过。 |
| GitHub Actions `DataFlow QA CI`（run 4，Python 3.12.16、MySQL 8.0.23） | **15 passed in 3.57s**；`pytest-html-report` artifact 上传成功，大小 8,835 字节，保留到 2027-01-01。 |

第一次完整测试曾有 8 个单元测试通过、7 个集成测试因缺少 MySQL 8 默认认证所需的 `cryptography` 依赖而报错。依赖纳入锁定清单后，使用最终锁定版本 `cryptography==46.0.7` 重新安装并重跑；15 项全部通过。GitHub Actions 首两次运行因 Ubuntu runner 不提供 Python 3.8.20 而未进入安装步骤；第三次运行确认 Python 3.12 下 `cffi==1.17.1` 与 cryptography 的依赖约束冲突。工作流改用 Python 3.12，并按 Python 版本区间锁定 cffi 后，第四次运行全部通过并上传报告。

## 尚未验证

- 本机没有 Docker / Docker Compose 命令；README 中的 `docker compose up -d mysql`、健康检查和数据卷路径未在本机执行。MySQL 功能使用隔离的本机 MySQL 8.0.23 实例完成验证。
- 本机 pip 网络访问因代理错误，直接执行 README 的在线 PyPI 安装命令未能完成。通过 PyPI 下载文件的官方元数据校验 SHA-256 后，本地离线安装成功；全新无缓存环境中的在线安装仍需在网络可用的机器复测。
- 尚未验证连接远程非生产 MySQL。程序默认拒绝远程主机；远程访问需显式启用配置，集成测试仍无条件拒绝远程地址。
- ETL 验证数据规模为约 11,000 行；更大规模的分批读写和两个独立 MySQL 实例尚未实现或验证。

## 后续待办

1. 在启用 Docker Desktop 的环境验证 Compose 启动、健康状态及卷持久化。
2. 在具有正常 PyPI 网络访问的干净 Python 环境复测 README 安装步骤。

本进度只把实际执行通过的内容标记为已验证；GitHub CI 已实际运行并上传 artifact。
