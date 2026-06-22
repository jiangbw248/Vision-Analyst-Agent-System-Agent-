# Vision Agent — 多模态视觉分析多Agent系统

一个分四代迭代的多模态视觉分析系统，从单模型 VQA 演进到多专家协作 + 验证闭环 + 向量记忆。

## 项目结构

```
vision_agent/
├── README.md                  # 本文件
├── .gitignore                 # Git 忽略规则
├── start_v1.bat               # 启动 v1 服务
├── start_v2.bat               # 启动 v2 服务
├── start_v4.bat               # 启动 v4 服务 (推荐)
├── stop_all.bat               # 停止所有服务
│
├── v1_blip_vqa/               # 一代: 本地 BLIP VQA 服务
│   ├── app.py                 # FastAPI 入口 (端口 8006)
│   ├── api.py                 # VQA / VQA_Batch / VQA_Chat 端点
│   ├── vqa.py                 # 命令行 VQA
│   ├── hf_tmp_blip_vqa/       # 离线模型文件
│   └── requirements.txt
│
├── v2_agent/                  # 二代: Agent 层 (规划 + 记忆 + 多轮)
│   ├── api.py                 # FastAPI 入口 (端口 8007)
│   ├── agent_sdk.py           # Agent SDK
│   ├── tools_client.py        # 调用 v1 的工具客户端
│   ├── schemas.py             # Pydantic 数据模型
│   └── requirements.txt
│
├── v3_analyst/                # 三代: 目标驱动的视觉分析 Agent
│   ├── app/
│   │   ├── analyst_api.py     # FastAPI 入口 (端口 8010)
│   │   ├── agent_core.py      # Goal-aware 计划和执行器
│   │   └── report_builder.py  # 报告构建器
│   └── requirements.txt
│
└── v4_upgrade/                # 四代: 多专家系统 + 验证闭环 + 记忆 (推荐)
    ├── main.py                # FastAPI 入口 (端口 8010)
    ├── state.py               # AgentState 全局状态
    ├── settings.py            # 配置加载器
    ├── config.yaml            # 配置文件
    ├── orchestrator/          # LangGraph 编排 (Planner + Dispatcher)
    ├── experts/               # 可插拔专家系统 (4个专家)
    ├── fusion/                # 信息融合 + 验证闭环
    ├── memory/                # ChromaDB 短期/长期记忆
    ├── report/                # 结构化报告生成 + 图表工具
    ├── tools/                 # 动态工具调用
    ├── ui/                    # HTML UI
    └── requirements.txt
```

## 版本演进

| 版本 | 名称 | 端口 | 核心能力 |
|---|---|---|---|
| v1 | BLIP VQA | 8006 | 本地离线视觉问答 |
| v2 | Agent | 8007 | 任务规划 + 多轮对话 + 记忆 |
| v3 | Analyst | 8010 | Goal-aware 目标驱动分析 |
| v4 | Upgrade | 8010 | 多专家协作 + 验证闭环 + 向量记忆 ★ |

## 环境要求

- Windows 10/11
- Python 3.10+
- **v1 (BLIP VQA)**: 需要 GPU（CUDA）或 CPU，离线模型文件在 `v1_blip_vqa/hf_tmp_blip_vqa/`
- **v4 (Upgrade)**: 需要 OpenAI-compatible API key（或 DashScope）

## 快速启动

### 方式一：仅启动 v4（推荐，无需 v1/v2）

```bash
cd vision_agent\v4_upgrade
pip install -r requirements.txt

# 配置 API key
echo "llm:" > config.local.yaml
echo "  api_key: your-api-key-here" >> config.local.yaml

# 启动
python main.py
# 访问 http://127.0.0.1:8010/ui
```

### 方式二：启动 v1 + v2 + v3 链

```bash
# 终端 1: 启动 v1 BLIP VQA
cd vision_agent\v1_blip_vqa
pip install -r requirements.txt
python app.py
# → http://127.0.0.1:8006

# 终端 2: 启动 v2 Agent
cd vision_agent\v2_agent
pip install -r requirements.txt
uvicorn api:app --host 127.0.0.1 --port 8007
# → http://127.0.0.1:8007

# 终端 3: 启动 v3 Analyst
cd vision_agent\v3_analyst
pip install -r requirements.txt
uvicorn app.analyst_api:app --host 127.0.0.1 --port 8010
# → http://127.0.0.1:8010/ui.html
```

### 一键启动

双击对应的 `.bat` 文件即可。

## v4 API 说明

```
POST /analyze
Content-Type: multipart/form-data

参数:
  image:   图片文件 (必填)
  goal:    分析目标 (必填, e.g. "描述这张图片")
  session_id: 会话ID (可选)

响应:
{
  "ok": true,
  "trace_id": "trace_...",
  "plan": [{"expert": "v_scene", "prompt": "..."}],
  "expert_outputs": {...},
  "fused_facts": [...],
  "verification": {"pass": true, "issues": []},
  "final_report": "# Report\n..."
}
```

## v4 核心特性

1. **可插拔专家系统** — `@register_expert(name, keywords, desc)` 装饰器，一行注册新专家
2. **跨模态验证闭环** — 融合→验证→矛盾检测→重新分析，最多2轮
3. **结构化报告生成** — 摘要→详细分析→证据展示→结论，含置信度
4. **向量记忆系统** — ChromaDB 短期(会话)+长期(跨会话)记忆
5. **LangGraph 编排** — 状态图驱动，节点纯函数，易于扩展

## License

MIT
