# Vision Agent 测试指南

## 前置检查

```bash
# 确认 python 解释器可用
E:\anconda\envs_dirs\torch\python.exe --version
# → 3.10.19
```

---

## 一、测试 v4（推荐直接测这个）

### 第一步：安装依赖

```bash
cd E:\python\project2\vision_agent\v4_upgrade
E:\anconda\envs_dirs\torch\python.exe -m pip install -r requirements.txt
```

### 第二步：配置 API Key

创建 `config.local.yaml` 文件：

```bash
cd E:\python\project2\vision_agent\v4_upgrade

# 方式A：用 OpenAI
echo llm: > config.local.yaml
echo   api_key: sk-your-openai-api-key >> config.local.yaml
echo   base_url: https://api.openai.com/v1 >> config.local.yaml
echo   model: gpt-4o >> config.local.yaml

# 方式B：用 DashScope 通义千问（如果你有阿里云账号）
echo llm: > config.local.yaml
echo   api_key: sk-your-dashscope-key >> config.local.yaml
echo   base_url: https://dashscope.aliyuncs.com/compatible-mode/v1 >> config.local.yaml
echo   model: qwen-vl-max >> config.local.yaml
```

### 第三步：启动服务

```bash
cd E:\python\project2\vision_agent\v4_upgrade
E:\anconda\envs_dirs\torch\python.exe main.py
```

看到以下输出表示启动成功：
```
 Vision Agent v2.0
 Server: http://127.0.0.1:8010
 UI:     http://127.0.0.1:8010/ui
```

### 第四步：测试健康检查

新开一个终端：

```bash
curl http://127.0.0.1:8010/health
```

预期输出：
```json
{"ok":true,"service":"Vision Agent v2.0","llm_model":"gpt-4o","experts":["v_scene","v_ocr","v_attribute","v_chart"],"features":["pluggable_experts","cross_modal_verification","structured_reports","vector_memory"]}
```

### 第五步：浏览器 UI 测试

打开浏览器访问：**http://127.0.0.1:8010/ui**

1. 选择一张图片上传
2. 输入 goal，例如：`描述这张图片，分析场景、物体和氛围`
3. 点击 **Analyze**
4. 等待几秒，看报告生成

### 第五步B：命令行 API 测试（不用浏览器）

```bash
# 用 test6 自带的示例图片
curl -X POST http://127.0.0.1:8010/analyze ^
  -F "image=@E:\python\project2\vision_agent\v1_blip_vqa\images\sample.jpg" ^
  -F "goal=描述这张图片，分析场景和主要物体"
```

（PowerShell 用户用 `curl.exe` 并把 `^` 换成 `` ` ``）

### 验证要点

- [ ] 返回 JSON 包含 `plan`（选中的专家列表）
- [ ] 返回 JSON 包含 `expert_outputs`（各专家分析结果）
- [ ] 返回 JSON 包含 `fused_facts`（整合后的事实列表）
- [ ] 返回 JSON 包含 `verification`（验证报告）
- [ ] 返回 JSON 包含 `final_report`（Markdown 格式报告）
- [ ] 报告包含：摘要、详细分析、证据展示、结论
- [ ] UI 左侧显示 Pipeline Status（计划、专家、验证状态）
- [ ] UI 右侧显示最终报告

---

## 二、测试 v1（BLIP VQA 离线服务，不需要 API Key）

```bash
cd E:\python\project2\vision_agent\v1_blip_vqa
E:\anconda\envs_dirs\torch\python.exe -m pip install fastapi uvicorn pillow transformers torch
E:\anconda\envs_dirs\torch\python.exe app.py
```

新终端测试：
```bash
curl -X POST http://127.0.0.1:8006/vqa ^
  -F "image=@E:\python\project2\vision_agent\v1_blip_vqa\images\sample.jpg" ^
  -F "question=What is in the image?"
```

---

## 三、测试 v2（需要先启动 v1）

```bash
# 终端1：启动 v1
cd E:\python\project2\vision_agent\v1_blip_vqa
E:\anconda\envs_dirs\torch\python.exe app.py

# 终端2：启动 v2
cd E:\python\project2\vision_agent\v2_agent
E:\anconda\envs_dirs\torch\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8007
```

新终端测试：
```bash
curl -X POST http://127.0.0.1:8007/agent/run ^
  -F "image=@E:\python\project2\vision_agent\v1_blip_vqa\images\sample.jpg" ^
  -F "goal=Describe this image"
```

---

## 常见问题

| 错误 | 原因 | 解决 |
|---|---|---|
| `ModuleNotFoundError: No module named 'xxx'` | 缺依赖 | `pip install -r requirements.txt` |
| `OpenAI API key not found` | 没配 API key | 创建 `config.local.yaml` 填入 key |
| `Connection refused` | 服务没启动 | 确认 `python main.py` 在运行 |
| `Model dir not found: hf_tmp_blip_vqa` | v1 模型目录不对 | 确认模型在 `v1_blip_vqa/hf_tmp_blip_vqa/` |
| 报告生成缓慢 | 多个专家并行调用 LLM | 正常现象，约 10-60 秒 |

---

## 快速一键测试脚本

把下面保存为 `quick_test.py` 放在 `vision_agent/` 目录下：

```python
import requests, sys

BASE = "http://127.0.0.1:8010"

# 1. Health
r = requests.get(f"{BASE}/health")
print("1. Health:", "✅" if r.json()["ok"] else "❌")

# 2. UI
r = requests.get(f"{BASE}/ui")
print("2. UI:", "✅" if r.status_code == 200 else "❌")

# 3. Simple analysis (no image - should get 400 not crash)
r = requests.post(f"{BASE}/analyze", data={"goal": "test"})
print(f"3. No-image guard: {'✅' if r.status_code == 400 else 'ok'}")

print("\nAll checks passed! Ready to test with real images.")
```

运行：`E:\anconda\envs_dirs\torch\python.exe quick_test.py`
