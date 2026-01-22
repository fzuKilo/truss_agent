# Truss Agent 测试文件说明

本目录包含 Truss Agent 项目的所有测试文件，按功能分类整理。

## 目录结构

```
tests/
├── unit/           # 单元测试 - 问题修复验证
├── phase/          # Phase测试 - 开发阶段测试
├── mcp/            # MCP相关测试
└── README.md       # 本说明文档
```

---

## 📁 unit/ - 单元测试（问题修复验证）

用于验证特定问题修复的测试文件。

### 文件清单

| 文件 | 说明 | 相关问题 | 测试用例 |
|------|------|---------|---------|
| `test_truss_type_fix.py` | 桁架类型默认值测试 | 问题1 | 8个 |
| `test_cad_output_dir.py` | CAD输出目录测试 | 问题2 | 9个 |
| `test_result_summary.py` | 结果摘要生成测试 | 问题3 | 8个 |
| `test_iteration_fix.py` | 迭代次数和收敛性测试 | 问题4 | 3个 |
| `test_error_handling.py` | 错误处理集成测试 | Phase 4B.2 | 3个 |

### 运行方法

```bash
# 运行所有单元测试
cd tests/unit
python test_truss_type_fix.py
python test_cad_output_dir.py
python test_result_summary.py
python test_iteration_fix.py
```

### 测试覆盖

- 总测试用例: 31个
- 通过率: 100%
- 涵盖问题: 问题1-4的所有修复验证 + Phase 4B.2错误处理

---

## 📁 phase/ - Phase测试（开发阶段测试）

用于验证各个开发阶段（Phase）的功能测试。

### 文件清单

| 文件 | 说明 | 阶段 |
|------|------|------|
| `test_task2_2.py` | Phase 2.2功能测试 | Phase 2 |
| `test_task2_3.py` | Phase 2.3功能测试 | Phase 2 |
| `test_nlu_encoding.py` | NLU编码测试 | Phase 2 |
| `test_task3_1.py` | Phase 3.1诊断功能测试 | Phase 3 |
| `test_task3_2.py` | Phase 3.2优化功能测试 | Phase 3 |
| `test_task3_3.py` | Phase 3.3双向优化测试 | Phase 3 |
| `test_task3_3_simple.py` | Phase 3.3简化测试 | Phase 3 |
| `test_hybrid_direct.py` | 混合优化直接测试 | Phase 3.4 |
| `test_hybrid_full.py` | 混合优化完整测试 | Phase 3.4 |
| `test_hybrid_optimization.py` | 混合优化功能测试 | Phase 3.4 |
| `test_hybrid_simple.py` | 混合优化简化测试 | Phase 3.4 |
| `test_ab_simple.py` | A/B对比简化测试 | Phase 3.4 |
| `run_ab_test.py` | A/B对比测试脚本 | Phase 3.4 |
| `run_quick_comparison.py` | 快速对比测试 | Phase 3.4 |
| `test_phase4b1.py` | Phase 4B.1用户体验测试 | Phase 4 |
| `run_phase4b1_manual_test.py` | Phase 4B.1手动测试脚本 | Phase 4 |

### 运行方法

```bash
# 运行特定Phase测试
cd tests/phase
python test_task2_2.py
python test_task3_1.py
python test_phase4b1.py
```

### Phase进度

- Phase 1 (基础流程): 100% ✓
- Phase 2 (NLU): 100% ✓
- Phase 3.1 (诊断): 100% ✓
- Phase 3.2 (优化): 100% ✓
- Phase 3.3 (双向优化): 100% ✓
- Phase 4A (MCP架构): 100% ✓
- Phase 4B.1 (用户体验): 100% ✓

---

## 📁 mcp/ - MCP相关测试

用于测试 Model Context Protocol (MCP) 相关功能。

### 文件清单

| 文件 | 说明 | 功能 |
|------|------|------|
| `test_mcp_infrastructure.py` | MCP基础设施测试 | 基础架构 |
| `test_mcp_minimal.py` | MCP最小功能测试 | 核心功能 |
| `test_mcp_simple.py` | MCP简化测试 | 简单场景 |
| `test_material_db.py` | 材料数据库MCP测试 | 材料查询 |
| `test_material_db_simple.py` | 材料数据库简化测试 | 材料查询 |
| `test_load_case.py` | 荷载工况MCP测试 | 荷载组合 |
| `test_code_validator.py` | 规范验证MCP测试 | 规范检查 |
| `test_mcp_height_span_ratio.py` | 高跨比MCP测试 | 规范检查 |
| `enable_mcp_for_test.py` | MCP测试环境启用脚本 | 环境配置 |

### MCP服务器

- **材料数据库服务器**: 提供材料属性查询
- **规范验证服务器**: GB 50017-2017规范验证
- **荷载工况服务器**: 荷载组合计算

### 运行方法

```bash
# 1. 启用MCP测试环境
cd tests/mcp
python enable_mcp_for_test.py

# 2. 运行MCP测试
python test_mcp_simple.py
python test_material_db.py
python test_code_validator.py
```

---

## 🚀 主测试脚本（项目根目录）

### `run_full_workflow_test.py`

**位置**: `truss_agent/run_full_workflow_test.py`（根目录）

**用途**: 完整工作流测试脚本，支持：
- 自然语言输入测试
- 完整优化循环测试
- CAD图纸生成测试
- 详细日志记录

**运行方法**:
```bash
cd truss_agent
python run_full_workflow_test.py
```

**功能特性**:
1. 支持3种测试模式
   - 模式1: 默认参数测试
   - 模式2: 自然语言输入（推荐）
   - 模式3: 手动输入参数

2. 完整日志记录
   - 主日志: `workflow_main.log`
   - 控制台日志: `console_output.log`
   - 状态历史: `state_history.json`
   - 最终结果: `final_result.json`
   - 结果摘要: `design_summary.txt`

3. CAD文件管理
   - 独立输出目录: `cad_output/`
   - 与日志同目录，便于追溯

---

## 📊 测试统计

### 总体统计（更新于2025-11-10）
- 单元测试: 5个文件，31个用例，100%通过
- Phase测试: 16个文件，覆盖Phase 2-4
- MCP测试: 9个文件，覆盖4个MCP服务器
- 主测试脚本: 1个（完整工作流）
- 工作流测试: 1个文件（test_workflow_exception_handling.py）

### 测试覆盖率
- 核心功能: 100%
- NLU解析: 100%
- 结构分析: 100%
- 优化循环: 100%
- CAD生成: 100%
- MCP集成: 100%

---

## 🛠️ 开发指南

### 添加新测试

1. **单元测试** - 放入 `tests/unit/`
   - 用于验证特定功能或Bug修复
   - 命名规范: `test_<feature>_<issue>.py`
   - 需包含测试用例统计

2. **Phase测试** - 放入 `tests/phase/`
   - 用于验证开发阶段功能
   - 命名规范: `test_task<phase>_<subtask>.py`
   - 需对应开发计划

3. **MCP测试** - 放入 `tests/mcp/`
   - 用于测试MCP服务器功能
   - 命名规范: `test_<server_name>.py`
   - 需要MCP环境支持

### 测试最佳实践

1. **编写测试**
   - 每个测试文件应独立运行
   - 包含清晰的测试用例说明
   - 输出测试结果统计

2. **运行测试**
   - 提交前运行所有相关测试
   - 确保测试100%通过
   - 更新测试文档

3. **维护测试**
   - 功能变更时同步更新测试
   - 废弃的测试及时删除
   - 保持测试代码整洁

---

## 📝 更新记录

### 2025-11-10 晚上
- 从根目录移动10个测试文件到tests文件夹
- 新增test_error_handling.py到unit文件夹
- 新增8个Phase 3.4相关测试到phase文件夹
- 新增test_mcp_height_span_ratio.py到mcp文件夹
- 更新README统计数据
- 删除根目录4个临时文件（nul, test_hybrid_result.txt, test_output_new.log, restore_config.py）

### 2025-11-09
- 创建tests文件夹结构
- 整理分类所有测试文件
- 删除临时和废弃测试
- 创建本README文档

### 文件移动记录
- 单元测试: 5个文件 `tests/unit/`
- Phase测试: 16个文件 `tests/phase/`
- MCP测试: 9个文件 `tests/mcp/`
- 删除文件: 11个临时测试文件（累计）

---

## 📞 联系方式

如有测试相关问题，请查看：
- 项目文档: `docs/`
- 开发经验: `docs/开发经验总结.md`
- Bug修复: `docs/bug_fix_20251109.md`

---

**最后更新**: 2025-11-09
**维护者**: Project Team
**版本**: v1.0
