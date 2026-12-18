# 开发进度

最后更新：2026-12-17

## 当前状态

v0.1 数据质量测试模块已实现并完成本机 MySQL 集成验证。项目在 Python 3.8.8、MySQL 8.0.23 上实际运行；下表区分通过的内容和未覆盖环境。

## 已完成

- [x] 配置、`.env.example`、`.gitignore`、依赖锁定和 MySQL 8 Compose 配置。
- [x] `src_db` / `dw_db` 表结构、1,000 位客户与 10,000 笔固定 seed 合成订单。
- [x] 幂等全量同步；源金额整数分转目标金额 Decimal 元。
- [x] 六项质量规则返回异常数、最多 5 条示例和定位 SQL。
- [x] 五类独立缺陷注入，重复注入幂等；全量同步恢复干净目标数据。
- [x] CLI、单元和数据库集成测试、pytest-html 报告。
- [x] README、架构、学习指南、33 道面试题、10 项未实现练习任务。

## 实际执行的验证

执行环境为 Windows、Python 3.8.8。机器已有 MySQL 服务但账号不可用，因此在 `work/` 下创建独立临时 MySQL 8.0.23 数据目录，并绑定本机 3307 端口；未使用或修改机器原有 MySQL 数据目录。

| 命令/操作 | 结果 |
|---|---|
| `python -m compileall -q src tests` | 通过 |
| `python -m pytest tests/unit -q` | 3 passed |
| `python -m dataflow_qa.cli demo` | 实际生成 1,000 客户、10,000 订单；全量同步完成；六项干净数据检查全部通过 |
| `python -m pytest --html=outputs/pytest-report.html --self-contained-html -q` | 10 passed；HTML 报告实际生成于 `outputs/pytest-report.html` |
| CLI 逐类注入 `duplicate`、`null`、`negative`、`orphan`、`missing` 后运行 `check` | 每类均由预期规则检出；退出码为 1；失败输出含示例记录和定位 SQL |
| 五类缺陷各自执行 `reset` 后检查 | 六项规则全部通过 |
| `.venv/Scripts/dataflow-qa.exe --help` | 命令行入口可启动并列出子命令 |
| `python -m pip check` | No broken requirements found |
| 从 `.env.example` 读取配置 | 字段转换和默认 1,000/10,000 造数规模校验通过；未创建真实 `.env` |

完整测试曾首次出现一次 9 通过、1 失败：空值规则合并 PyMySQL tuple 与 list 时类型不匹配。已修正为显式 list 转换，随后完整测试 10 项全部通过；报告文件对应通过后的运行。

## 已知问题与未验证范围

- 本机没有 Docker / Docker Compose 命令，因此 `docker compose up -d mysql`、Compose 健康检查和容器卷持久化尚未实际运行验证。需要 Docker Desktop（含 Compose v2）才能验证该启动路径；目前使用现有本机 MySQL 8 代替，完成了数据库功能验证。
- 集成验证使用 MySQL 8.0.23；未在 Docker 镜像的当前 MySQL 8.0 小版本上复测。
- 两个逻辑库运行在同一个 MySQL 实例；连接到两个独立实例的网络配置、超时及跨实例对账尚未实现或验证。
- 全量 ETL 当前把源结果集读入内存，验证数据规模为约 11,000 行；更大数据量需实现分批读写。
- 本机 pip 默认镜像无法提供依赖，直接 pip 下载也出现过代理错误和一次 Faker 哈希不一致。安装时改用 PyPI 官方文件并逐个核对 JSON 元数据 SHA-256 后离线安装；README 的普通联网安装流程尚未在一条稳定的官方 PyPI pip 通道上从空环境完整复跑。
- 临时 MySQL 服务已停止。其独立数据目录、已校验依赖 wheel 和下载脚本仍在被 Git 忽略的 `work/` 下，约 276 MB；执行策略拒绝递归清理该临时目录，因此当前保留，不影响项目代码或报告。

## 待办

1. 在可用 Docker Desktop 的环境按 README 运行 Compose 启动和健康检查。
2. 在无网络依赖缓存的新 Python 3.8 环境验证 README 的依赖安装命令。
3. 若将测试用于非本机数据库，创建独立低权限测试账号和专用测试库，避免使用 root 或共享数据库。

本进度不把计划、未执行步骤或扩展练习描述为已完成能力。
