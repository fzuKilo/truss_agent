# 完整端到端测试指南

## 📋 测试概述

本测试将验证整个Truss Agent系统的完整功能，包括：
- ✅ Phase 1-3: 基础流程 + 自然语言理解 + 双向优化
- ✅ Phase 4: MCP服务集成
- ✅ DeepSeek/通义千问 LLM调用
- ✅ 详细错误日志记录

---

## 🚀 快速开始

### 步骤1：准备环境

确保以下环境已配置：

1. **Python依赖**
   ```bash
   cd C:\Users\Lin\Desktop\test\truss_agent
   pip install -r requirements.txt
   ```

2. **API密钥配置**

   编辑 `.env` 文件，配置DeepSeek或通义千问API密钥：
   ```
   # DeepSeek
   DEEPSEEK_API_KEY=your_api_key_here
   LLM_PROVIDER=deepseek

   # 或使用通义千问
   # DASHSCOPE_API_KEY=your_api_key_here
   # LLM_PROVIDER=qianwen
   ```

3. **外部工具**
   - AnsysTool: 位于 `../AnsysTool`
   - CADTool: 位于 `../CADTool`
   - AutoCAD已安装（用于CAD生成）

### 步骤2：启用MCP服务器（可选但推荐）

运行以下命令启用MCP服务器：

```bash
python enable_mcp_for_test.py
```

这将启用：
- `test_server` - MCP基础功能测试
- `material_db` - 材料数据库服务
- `code_validator` - 规范验证服务
- `load_cases` - 工况管理服务

> **注意**: 如果不启用MCP，测试仍会运行，但会跳过MCP部分

### 步骤3：运行完整测试

```bash
python test_complete_e2e.py
```

---

## 🎯 测试模式

测试脚本提供3种模式：

### 模式1：快速测试（推荐首次运行）
- 运行时间：约5-10分钟
- 测试用例：1个标准场景
- 适用场景：验证系统基本功能

### 模式2：完整测试
- 运行时间：约15-20分钟
- 测试用例：2个场景（标准 + 保守设计）
- 适用场景：全面验证系统功能

### 模式3：自定义输入
- 运行时间：取决于输入
- 测试用例：用户自定义
- 适用场景：测试特定需求

---

## 📊 测试内容详解

### 第一部分：MCP服务测试

如果MCP服务器已启用，测试将：

1. **连接测试**
   - 测试每个MCP服务器的连接
   - 验证stdio通信是否正常

2. **工具发现**
   - 列出每个服务器提供的工具
   - 验证工具数量和名称

3. **工具调用测试**
   - `material_db`: 测试材料属性查询和列表
   - `code_validator`: 测试应力验证（合格和超限）
   - `load_cases`: 测试荷载查询（恒载、风载）
   - `test_server`: 测试基础回显功能

### 第二部分：工作流测试

测试完整的工作流程：

```
用户自然语言输入
  ↓
[NLU节点] 自然语言理解（调用DeepSeek/通义千问）
  ↓
[Ansys节点] 结构分析
  ↓
[诊断节点] 结果诊断（四级严重性分级）
  ↓
[优化节点] 双向优化（增材/减材）
  ↓
[CAD节点] 生成图纸
```

**测试验证点**：
- ✅ LLM是否正确解析自然语言
- ✅ 参数验证和默认值填充
- ✅ Ansys分析是否成功
- ✅ 诊断是否准确（应力、挠度、过度设计）
- ✅ 优化策略是否合理
- ✅ 是否达到最优设计
- ✅ CAD图纸是否生成

---

## 📁 测试输出

测试完成后，将生成以下文件：

### 日志目录结构
```
output/test_logs/complete_e2e_YYYYMMDD_HHMMSS/
├── test_main.log           # 主日志（所有信息）
├── test_errors.log         # 错误日志（仅错误和堆栈）
├── test_mcp.log           # MCP相关日志
├── test_workflow.log      # 工作流执行日志
└── test_result.json       # 测试结果JSON（结构化数据）
```

### test_result.json 包含：
- 测试名称和时间戳
- MCP测试结果（连接状态、工具列表、调用结果）
- 工作流测试结果（每个用例的通过/失败状态）
- 所有测试步骤记录
- 错误列表（类型、消息、堆栈跟踪）
- 警告列表
- 日志文件路径索引

---

## 🔍 分析测试结果

### 1. 查看测试总结

测试结束时会在控制台打印总结：
- MCP测试：服务器连接率、工具调用成功率
- 工作流测试：测试通过率
- 问题统计：错误数、警告数、主要错误列表

### 2. 查看详细日志

**快速查看错误**：
```bash
type output\test_logs\complete_e2e_*\test_errors.log
```

**查看完整执行过程**：
```bash
type output\test_logs\complete_e2e_*\test_main.log
```

**查看MCP调用详情**：
```bash
type output\test_logs\complete_e2e_*\test_mcp.log
```

**查看工作流优化过程**：
```bash
type output\test_logs\complete_e2e_*\test_workflow.log
```

### 3. 分析JSON结果

使用JSON查看器或Python脚本分析 `test_result.json`：

```python
import json

with open('test_result.json', 'r', encoding='utf-8') as f:
    result = json.load(f)

# 查看错误
for error in result['errors']:
    print(f"{error['type']}: {error['message']}")

# 查看测试步骤
for step in result['test_steps']:
    print(f"[{step['status']}] {step['step']}")
```

---

## ⚠️ 常见问题

### Q1: MCP服务器连接失败
**原因**: MCP依赖未安装或版本不兼容
**解决**:
```bash
pip install mcp>=1.0.0 langchain-mcp-adapters>=0.1.0
```

### Q2: DeepSeek API调用失败
**原因**: API密钥未配置或无效
**解决**:
1. 检查 `.env` 文件中的 `DEEPSEEK_API_KEY`
2. 确认API密钥有效且有余额
3. 查看 `test_errors.log` 中的详细错误信息

### Q3: Ansys分析失败
**原因**: AnsysTool路径错误或模块导入失败
**解决**:
1. 确认 `../AnsysTool` 目录存在
2. 检查 `test_workflow.log` 中的详细错误
3. 验证AnsysTool模块是否正常工作

### Q4: CAD生成失败
**原因**: AutoCAD未安装或COM接口不可用
**解决**:
1. 确认AutoCAD已安装
2. 这不影响前面的测试步骤
3. CAD生成可单独测试

### Q5: 测试用例全部失败
**解决步骤**:
1. 查看 `test_errors.log` 找到首个错误
2. 检查环境配置（API密钥、依赖包）
3. 查看 `test_main.log` 了解执行流程
4. 如果是特定节点失败，查看对应的日志文件

---

## 🎯 预期测试结果

### 成功的测试应该显示：

**MCP测试**（如果启用）：
```
[MCP测试]
  测试服务器: 4
  连接成功: 4
  总工具数: 8-10 个
  成功调用: 6-8 次
  失败调用: 0
  连接率: 100%
```

**工作流测试**：
```
[工作流测试]
  总测试数: 1-2
  通过: 1-2
  失败: 0
  通过率: 100%
```

**问题统计**：
```
[问题统计]
  错误数: 0
  警告数: 0-2 （警告是正常的，如"MCP未启用"等）
```

---

## 🔄 测试后清理

### 恢复原始配置

如果启用了MCP进行测试，运行以下命令恢复原配置：

```bash
python restore_config.py
```

### 清理测试输出（可选）

测试日志会占用一定空间，可定期清理：

```bash
# 删除所有测试日志
rmdir /s output\test_logs

# 删除测试结果JSON（保留最新的）
del output\test_result_*.json
```

---

## 📝 测试检查清单

在运行测试前，请确认：

- [ ] Python环境已配置（3.7+）
- [ ] 所有依赖已安装（`pip install -r requirements.txt`）
- [ ] API密钥已配置（`.env` 文件）
- [ ] AnsysTool和CADTool可访问
- [ ] 如需测试MCP，已运行 `enable_mcp_for_test.py`
- [ ] 有足够的磁盘空间保存日志（约10-50MB）

测试过程中：

- [ ] 观察控制台输出，确认各步骤正常执行
- [ ] 注意任何 `[ERROR]` 或 `[FAIL]` 标记
- [ ] MCP连接测试应该成功（如果启用）
- [ ] 自然语言理解应该成功解析输入
- [ ] 优化循环应该收敛（2-3次迭代内）

测试完成后：

- [ ] 检查测试总结，确认通过率
- [ ] 查看错误日志，分析失败原因
- [ ] 如有错误，保存日志文件用于调试
- [ ] 运行 `restore_config.py` 恢复配置
- [ ] 记录测试结果和发现的问题

---

## 📞 获取帮助

如果遇到问题：

1. **查看日志文件** - 大多数问题可以从日志中找到原因
2. **查看文档** - 参考 `docs/` 目录中的相关文档
3. **查看测试代码** - 理解测试逻辑可能有助于定位问题

---

**祝测试顺利！** 🎉
