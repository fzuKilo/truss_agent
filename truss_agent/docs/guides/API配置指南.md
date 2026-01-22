# API 配置指南

## 📋 概述

本文档说明如何配置 LLM API 以使用 Truss Agent 的自然语言理解功能。

---

## 🔑 支持的 LLM 服务

### 1. DeepSeek（推荐）
- **官网**: https://platform.deepseek.com/
- **优势**: 性价比高，中文支持好
- **费用**: 按token计费

### 2. 通义千问（备选）
- **官网**: https://dashscope.aliyun.com/
- **优势**: 阿里云生态，国内访问快
- **费用**: 按token计费

---

## 🚀 快速配置步骤

### 步骤 1: 获取 API Key

#### DeepSeek API Key 获取：

1. 访问 https://platform.deepseek.com/
2. 注册/登录账号
3. 进入 **"API Keys"** 页面
4. 点击 **"创建新的 API Key"**
5. 复制生成的 API Key

#### 通义千问 API Key 获取：

1. 访问 https://dashscope.aliyun.com/
2. 注册/登录阿里云账号
3. 开通 **DashScope** 服务
4. 创建 API Key
5. 复制生成的 API Key

---

### 步骤 2: 配置 .env 文件

`.env` 文件已经创建好，位于项目根目录。

#### 使用 DeepSeek（推荐）：

```bash
# 编辑 .env 文件
# 找到这一行：
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# 替换为你的实际 API Key：
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxx
```

#### 使用通义千问（备选）：

```bash
# 编辑 .env 文件
# 取消注释并填入 API Key：
QWEN_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxx
QWEN_BASE_URL=https://dashscope.aliyuncs.com/api/v1
QWEN_MODEL=qwen-plus

# 同时注释掉 DeepSeek 配置（在行首添加 #）
```

---

### 步骤 3: 验证配置

完成配置后，可以运行测试脚本验证：

```bash
cd C:\Users\Lin\Desktop\test\truss_agent

# Task 2.2 会创建测试脚本
python test_llm_connection.py
```

---

## 📄 .env 文件完整示例

### 使用 DeepSeek：

```ini
# DeepSeek API 配置
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# LLM 参数
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=30

# Agent 配置
MAX_ITERATIONS=3
TIMEOUT=600

# 路径配置
ANSYS_TOOL_PATH=../AnsysTool
CAD_TOOL_PATH=../CADTool
OUTPUT_PATH=./output

# 日志配置
LOG_LEVEL=INFO
VERBOSE=false
```

### 使用通义千问：

```ini
# 通义千问 API 配置
QWEN_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxx
QWEN_BASE_URL=https://dashscope.aliyuncs.com/api/v1
QWEN_MODEL=qwen-plus

# LLM 参数
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=30

# Agent 配置
MAX_ITERATIONS=3
TIMEOUT=600

# 路径配置
ANSYS_TOOL_PATH=../AnsysTool
CAD_TOOL_PATH=../CADTool
OUTPUT_PATH=./output

# 日志配置
LOG_LEVEL=INFO
VERBOSE=false
```

---

## ⚙️ 参数说明

### LLM 参数

| 参数 | 说明 | 推荐值 | 范围 |
|------|------|--------|------|
| LLM_TEMPERATURE | 控制输出随机性 | 0.2 | 0-2 |
| LLM_MAX_TOKENS | 最大输出token数 | 2000 | 100-4000 |
| LLM_TIMEOUT | API调用超时时间（秒） | 30 | 10-60 |

**温度参数说明**：
- **0-0.3**: 更确定、更一致（推荐用于参数解析）
- **0.3-0.7**: 平衡创造性和一致性
- **0.7-2.0**: 更随机、更有创意

### Agent 参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| MAX_ITERATIONS | 最大优化迭代次数 | 3 |
| TIMEOUT | 工具超时时间（秒） | 600 |

---

## 🔒 安全提醒

### ⚠️ 重要安全规则：

1. **不要提交 .env 文件到 Git**
   - `.env` 已在 `.gitignore` 中
   - 只提交 `.env.example`

2. **不要在代码中硬编码 API Key**
   ```python
   # ❌ 错误做法
   api_key = "sk-xxxxxxxxxxxxx"

   # ✅ 正确做法
   import os
   from dotenv import load_dotenv
   load_dotenv()
   api_key = os.getenv('DEEPSEEK_API_KEY')
   ```

3. **定期轮换 API Key**
   - 如果怀疑泄露，立即在平台上删除旧Key
   - 创建新的Key并更新 `.env` 文件

4. **限制 API Key 权限**
   - 如果平台支持，设置IP白名单
   - 设置使用配额限制

---

## 🧪 测试 API 连接

创建简单的测试脚本（Task 2.2 会自动创建）：

```python
# test_llm_connection.py
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv('DEEPSEEK_API_KEY')

if api_key and api_key != 'your_deepseek_api_key_here':
    print("[OK] API Key 已配置")
    print(f"API Key 前缀: {api_key[:10]}...")
else:
    print("[ERROR] API Key 未配置，请编辑 .env 文件")
```

---

## ❓ 常见问题

### Q1: 如何切换 LLM 服务？

**A**: 在 `.env` 文件中注释掉当前配置，取消注释另一个服务的配置。

### Q2: API Key 放哪里最安全？

**A**: `.env` 文件是最佳实践。确保它在 `.gitignore` 中。

### Q3: 如何查看 API 使用量？

**A**:
- DeepSeek: https://platform.deepseek.com/usage
- 通义千问: https://dashscope.console.aliyun.com/

### Q4: API 调用失败怎么办？

**A**: 检查：
1. API Key 是否正确
2. 网络连接是否正常
3. 余额是否充足
4. 查看详细错误信息

### Q5: 可以同时配置两个 LLM 吗？

**A**: 可以，但程序会优先使用 DeepSeek（如果配置了）。

---

## 💰 费用参考

### DeepSeek 价格（参考）
- 输入: ¥1 / 1M tokens
- 输出: ¥2 / 1M tokens

### 通义千问 价格（参考）
- 根据模型不同，价格有所差异
- 查看最新价格: https://help.aliyun.com/zh/dashscope/developer-reference/tongyi-qianwen-pricing

### 估算用量
一次典型的桁架参数解析：
- 输入: ~1000 tokens（包含Few-shot示例）
- 输出: ~500 tokens
- 费用: 约 ¥0.003（DeepSeek）

---

## 📞 获取帮助

如果遇到配置问题：

1. 查看本文档的常见问题部分
2. 查看 LLM 服务商的官方文档
3. 检查 `.env` 文件格式是否正确

---

**配置完成后，就可以开始 Task 2.2 的开发了！** 🚀

---

最后更新: 2025-11-05
