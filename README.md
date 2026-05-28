# MCP 学习项目

一个用于学习和实践 Model Context Protocol (MCP) 的 Python 项目。

## 项目简介

本项目演示了 MCP 协议的核心概念，包括：
- **MCP Host**：客户端管理器，负责连接多个 MCP Server 并与其通信
- **MCP Server**：服务提供者，通过工具扩展 LLM 的能力
- **LLM 集成**：与阿里云百炼 API 集成，实现智能对话

## 项目结构

```
not_mcp_learning/
├── host/                    # MCP Host（客户端）实现
│   ├── host.py              # 主程序 - MCP客户端管理器
│   ├── mcp_config.json     # MCP Server配置
│   └── sys_prompt.md       # 系统提示词
├── llm/                     # LLM调用模块
│   └── run_llm.py          # 阿里云百炼API调用
├── mcp/                     # MCP Server实现
│   ├── weather.py          # 天气工具（美国天气）
│   └── weather_server.py   # 天气工具（中国气象局）
├── mcp_logger.py            # MCP I/O日志工具
├── pyproject.toml           # 项目配置
└── README.md                # 项目说明
```

## 快速开始

### 1. 环境配置

```bash
# 安装依赖
uv sync
```

### 2. 配置 MCP Server

编辑 `host/mcp_config.json` 配置要连接的 MCP Server：

```json
{
  "mcpServers": {
    "weather-cn": {
      "disabled": false,
      "timeout": 60,
      "command": "python",
      "args": [
        "mcp_logger.py",
        "uv",
        "--directory",
        "mcp",
        "run",
        "weather_server.py"
      ],
      "transportType": "stdio"
    }
  }
}
```

### 3. 运行

```bash
uv run host/host.py 
```

## 核心组件

### MCP Host (`host/host.py`)

MCP 客户端管理器，负责：
- 读取配置文件连接多个 MCP Server
- 解析 LLM 输出的 XML 格式工具调用
- 与 LLM 进行对话循环

关键类：`MCPClientManager`

### MCP Server (`mcp/weather_server.py`)

使用 FastMCP 框架实现的天气服务：

- `get_weather_now(city)` - 获取城市实时天气
- `get_weather_forecast(city, days)` - 获取天气预报

数据来源：中国气象局 API（`http://weather.cma.cn/api`，使用 HTTP 而非 HTTPS，因为 CMA 的 SSL 证书已过期）

> ⚠️ **已知问题**：CMA 官网 SSL 证书已过期，且返回的中文编码格式不符标准。
> 代码中的两个解决方案：
> 1. 改用 HTTP 协议避免 SSL 验证失败
> 2. 强制指定 `encoding='gbk'` 解决中文乱码

### LLM 调用 (`llm/run_llm.py`)

阿里云百炼 API 集成：
- 模型：qwen3.5-flash
- 支持流式/非流式输出

### 日志工具 (`mcp_logger.py`)

MCP I/O 日志工具，用于：
- 转发 STDIN/STDOUT
- 记录 MCP 通信日志

## 工具使用格式

LLM 调用工具时使用 XML 风格标签：

```xml
<get_weather_now>
<city>北京</city>
</get_weather_now>
```

或扁平格式：

```xml
<tool_name>get_weather_now</tool_name>
<city>北京</city>
```

## 环境变量

```bash
# 阿里云百炼 API Key
export DASHSCOPE_API_KEY="your-api-key"
```

## 依赖

- Python 3.10+
- `mcp` - MCP 协议库
- `httpx` - 异步 HTTP 客户端
- `openai` - OpenAI 兼容 API 客户端

## 文档

- [MCP 协议规范](https://modelcontextprotocol.io/)
- [FastMCP 文档](https://github.com/jlowin/fastmcp)

## git推送

- git add .
- git commit -m "新的修改说明"
- git push
