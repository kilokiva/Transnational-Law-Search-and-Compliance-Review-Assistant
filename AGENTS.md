# Transnational Law Search and Compliance Review Assistant

## 项目概述
跨国法律检索与合规审查助手，基于 LangGraph 构建的 AI 法律助理系统，提供流式响应的 HTTP 服务。

## 技术栈
- **核心框架**：LangGraph + LangChain
- **Web 框架**：FastAPI + Uvicorn
- **数据库**：PostgreSQL + SQLAlchemy + Alembic
- **存储**：S3 对象存储
- **Python 版本**：3.12
- **包管理器**：uv

## 目录结构
```
Transnational-Law-Search-and-Compliance-Review-Assistant-main/
├── src/
│   ├── main.py              # HTTP 服务入口
│   ├── agents/              # AI Agent 实现
│   ├── graphs/              # LangGraph 工作流图
│   ├── storage/             # 数据存储层（DB/S3/Memory）
│   ├── tools/               # 业务工具（法律检索、文档分析等）
│   └── utils/               # 工具函数
├── scripts/                 # 运行脚本
│   ├── setup.sh             # 环境初始化
│   ├── http_run.sh          # HTTP 服务启动
│   ├── local_run.sh         # 本地运行（flow/node）
│   └── pack.sh              # 打包脚本
├── config/                  # 配置目录
├── pyproject.toml           # 依赖配置
└── .coze                    # Coze 项目配置
```

## 关键入口
- **HTTP 服务入口**：`src/main.py`（FastAPI 应用，端口 5000）
- **Agent 实例化**：`src/agents/agent.py`
- **Graph 定义**：`src/graphs/graph.py`（或通过 `graph_helper` 动态加载）

## 运行方式
```bash
# 初始化环境
bash scripts/setup.sh

# 启动 HTTP 服务（默认端口 5000）
bash scripts/http_run.sh -m http -p 5000

# 本地流式运行 flow
bash scripts/local_run.sh -m flow

# 运行指定节点
bash scripts/local_run.sh -m node -n node_name
```

## Coze 部署配置
- **build**：执行 `scripts/setup.sh` 安装依赖
- **run**：执行 `scripts/http_run.sh` 启动服务
- **入口**：`src/main.py`
- **端口**：5000

## 注意事项
1. 后端服务项目，不支持浏览器预览
2. 需要配置数据库连接（PostgreSQL）
3. 需要配置 S3 存储（用于文档存储）
4. LLM 调用依赖外部 API 配置
