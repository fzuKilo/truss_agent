# API 密钥配置说明

## 概述

Truss Agent 使用 LLM API（DeepSeek 或通义千问）来实现自然语言理解、智能诊断等功能。本文档说明如何配置 API 密钥。

**重要提示：代码中已移除所有硬编码的 API 密钥，改为需要用户自行配置。**

---

## 配置方法

### 方法 1：使用配置脚本（推荐）

这是最简单的方法，脚本会引导您完成整个配置过程。

```bash
# 进入项目目录
cd "C:\Users\86177\Desktop\Truss Agent\truss_agent"

# 运行配置脚本
python setup_api_key.py
```

脚本会：
- 引导您选择 LLM 提供商（DeepSeek 或通义千问）
- 提示输入 API 密钥
- 自动保存到 .env 文件
- 可选验证 API 密钥是否有效

---

### 方法 2：手动创建 .env 文件

1. **复制示例文件**
   ```bash
   # 在 truss_agent 目录下
   copy .env.example .env
   ```

2. **编辑 .env 文件**

   使用文本编辑器打开 `.env` 文件，填入您的 API 密钥：

   **DeepSeek (推荐):**
   ```
   DEEPSEEK_API_KEY=你的DeepSeek密钥
   DEEPSEEK_BASE_URL=https://api.deepseek.com
   DEEPSEEK_MODEL=deepseek-chat
   ```

   **通义千问:**
   ```
   DASHSCOPE_API_KEY=你的通义千问密钥
   QWEN_BASE_URL=https://dashscope.aliyuncs.com/api/v1
   QWEN_MODEL=qwen-plus
   ```

3. **保存文件**

---

### 方法 3：设置系统环境变量

**Windows:**
```cmd
set DEEPSEEK_API_KEY=你的DeepSeek密钥
```

**Linux/Mac:**
```bash
export DEEPSEEK_API_KEY=你的DeepSeek密钥
```

注意：这种方法只在当前会话有效，重启后需要重新设置。

---

### 方法 4：程序运行时输入

如果您未配置 API 密钥，程序在启动时会自动提示您输入：

```
======================================================================
  [WARNING] 未检测到 LLM API 密钥
======================================================================

本系统需要 LLM API 才能运行以下功能:
  - 自然语言理解 (NLU)
  - 智能诊断
  - 混合优化

请选择 LLM 提供商:
  1. DeepSeek (推荐)
  2. 通义千问

请输入选项 (1-2):
```

按提示输入即可，密钥会保存到当前会话（临时有效）。

---

## 获取 API 密钥

### DeepSeek (推荐)

1. 访问：https://platform.deepseek.com/
2. 注册账号并登录
3. 进入 API Keys 页面
4. 创建新的 API 密钥
5. 复制密钥（格式类似：`sk-xxxxxxxxxxxxxxxx`）

**优势：**
- 性能优秀
- 价格实惠
- 响应速度快

---

### 通义千问

1. 访问：https://dashscope.aliyun.com/
2. 使用阿里云账号登录
3. 开通 DashScope 服务
4. 创建 API Key
5. 复制密钥

---

## 验证配置

### 方法 1：使用配置脚本验证

配置脚本会自动提示您验证 API 密钥。

### 方法 2：手动测试

```bash
cd "C:\Users\86177\Desktop\Truss Agent\truss_agent"
python -c "from utils.llm_client import LLMClient; client = LLMClient(); print('配置成功!' if client.test_connection() else '配置失败')"
```

### 方法 3：运行测试程序

```bash
python utils/llm_client.py
```

如果看到类似以下输出，说明配置成功：

```
======================================================================
LLM Client 测试
======================================================================

[OK] LLM客户端初始化成功
  模型: deepseek-chat
  温度: 0.2
  最大tokens: 2000

测试1: 简单对话
[OK] 回复: 测试成功
使用tokens: 15
```

---

## 常见问题

### Q1: 为什么代码中没有 API 密钥了？

**A:** 为了安全性，我们已将所有硬编码的 API 密钥移除。这样做的好处：
- 防止密钥泄露
- 每个用户使用自己的密钥
- 符合安全最佳实践

---

### Q2: 我不想每次都输入 API 密钥怎么办？

**A:** 使用 `.env` 文件保存配置（方法 1 或方法 2）。配置一次后，以后运行程序会自动加载。

---

### Q3: .env 文件应该放在哪里？

**A:** 放在 `truss_agent` 目录下（与 `config.py` 同级）：

```
Truss Agent/
  └── truss_agent/
      ├── .env          ← 这里
      ├── .env.example
      ├── config.py
      └── ...
```

---

### Q4: 配置后提示 "API Key未配置" 怎么办？

**A:** 检查以下几点：
1. `.env` 文件位置是否正确
2. 文件中的配置格式是否正确（`DEEPSEEK_API_KEY=你的密钥`，等号两边没有空格）
3. 是否有多余的引号（不需要引号）
4. 密钥是否有效（未过期、未删除）

---

### Q5: 可以同时配置 DeepSeek 和通义千问吗？

**A:** 可以。在 `.env` 文件中同时添加两者的配置，程序会优先使用 DeepSeek（可在 `config.py` 中修改 `LLM_PROVIDER` 来切换）。

---

### Q6: API 密钥会被上传到 Git 吗？

**A:** 不会。`.env` 文件已添加到 `.gitignore` 中，不会被提交到版本控制系统。

---

## 安全建议

1. **不要分享 API 密钥**：您的 API 密钥是私密信息，不要分享给他人
2. **不要提交到 Git**：确保 `.env` 在 `.gitignore` 中
3. **定期更换密钥**：建议定期在 API 平台上重新生成密钥
4. **使用环境变量**：在生产环境中，推荐使用系统环境变量而不是 .env 文件
5. **限制密钥权限**：在 API 平台上设置适当的使用限额和权限

---

## 配置文件示例

完整的 `.env` 文件示例：

```env
# ============================================================================
# LLM API 配置 - DeepSeek (推荐)
# ============================================================================
DEEPSEEK_API_KEY=你的DeepSeek密钥
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# ============================================================================
# LLM 参数配置
# ============================================================================
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=30
LLM_MAX_RETRIES=3
LLM_RETRY_DELAY=2.0

# ============================================================================
# Agent 配置
# ============================================================================
MAX_ITERATIONS=3
TIMEOUT=600
```

---

## 技术支持

如有问题，请：
1. 查看本文档的常见问题部分
2. 查看 `docs/guides/API配置指南.md`
3. 运行 `python setup_api_key.py` 重新配置
4. 检查控制台输出的错误信息

---

**最后更新：** 2026-01-02
**版本：** 1.0.0
