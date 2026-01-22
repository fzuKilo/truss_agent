# Truss Agent 文档索引

本文档提供 Truss Agent 项目所有文档的索引和导航。

**最后更新**: 2025-11-18
**文档总数**: 43个（已分类整理）
**组织方式**: 按功能分类到6个子文件夹

---

## 📂 文档目录结构

```
docs/
├── README.md                    # 文档说明
├── README_文档索引.md           # 本文档（文档导航）
│
├── 📁 guides/                   # 使用指南（10个）
├── 📁 phase_summaries/          # Phase完成总结（18个）
├── 📁 bug_fixes/                # Bug修复记录（7个）
├── 📁 mcp/                      # MCP相关文档（2个）
├── 📁 testing/                  # 测试相关文档（2个）
└── 📁 archives/                 # 归档/杂项（4个）
```

---

## 📚 1. 使用指南 (guides/)

### 快速开始类 (2个)
- [`QUICKSTART.md`](guides/QUICKSTART.md) - 项目快速开始指南
- [`QUICKSTART_PHASE2.md`](guides/QUICKSTART_PHASE2.md) - Phase 2快速开始

### 配置类 (1个)
- [`API配置指南.md`](guides/API配置指南.md) - DeepSeek API配置说明

### 功能指南类 (3个)
- [`hybrid_optimization_guide.md`](guides/hybrid_optimization_guide.md) - AI混合优化使用指南 ⭐
- [`完整工作流测试指南.md`](guides/完整工作流测试指南.md) - 端到端测试指南
- [`TEST_GUIDE.md`](guides/TEST_GUIDE.md) - 测试指南

### 开发类 (1个)
- [`开发经验总结.md`](guides/开发经验总结.md) - 开发最佳实践总结 ⭐

### 3D桁架类 (3个) ⭐ NEW
- [`USER_MANUAL_3D.md`](guides/USER_MANUAL_3D.md) - 立体桁架用户手册 ⭐
- [`DEVELOPMENT_GUIDE_3D.md`](guides/DEVELOPMENT_GUIDE_3D.md) - 3D几何算法与荷载分配原理 ⭐
- [`API_REFERENCE.md`](guides/API_REFERENCE.md) - API参考文档（性能监控、健康检查等） ⭐

### 推荐阅读顺序
1. **新用户**: QUICKSTART.md → API配置指南.md → USER_MANUAL_3D.md
2. **开发者**: 开发经验总结.md → DEVELOPMENT_GUIDE_3D.md → API_REFERENCE.md
3. **测试**: TEST_GUIDE.md → 完整工作流测试指南.md

---

## 📊 2. Phase完成总结 (phase_summaries/)

### Phase 1 - 基础流程打通 ([phase1/](phase_summaries/phase1/))
- `PHASE1_COMPLETE.md` - Phase 1完成报告
- `PHASE1_SUMMARY.md` - Phase 1摘要
- `PHASE1_完成总结.txt` - Phase 1详细总结

### Phase 2 - AI自然语言理解 ([phase2/](phase_summaries/phase2/))
- `PHASE2_TASK2.1_完成总结.txt` - Task 2.1: 提示词模板
- `PHASE2_TASK2.2_完成总结.txt` - Task 2.2: NLU节点实现
- `PHASE2_TASK2.3_完成总结.txt` - Task 2.3: 工作流集成

### Phase 3 - 智能优化循环 ([phase3/](phase_summaries/phase3/))
- `PHASE3_TASK3.1_完成总结.txt` - Task 3.1: 结果诊断
- `PHASE3_TASK3.2_完成总结.txt` - Task 3.2: 参数优化
- `PHASE3_TASK3.3_完成总结.txt` - Task 3.3: 双向优化

### Phase 4 - MCP集成与系统完善 ([phase4/](phase_summaries/phase4/))

**MCP架构** (5个):
- `PHASE4_MCP集成方案.md` - MCP整体方案
- `PHASE4_TASK4A.1_完成总结.txt` - Task 4A.1: MCP基础设施
- `PHASE4_TASK4A.2_完成总结.txt` - Task 4A.2: 材料数据库
- `PHASE4_TASK4A.3_完成总结.txt` - Task 4A.3: 规范验证
- `PHASE4_TASK4A.4_完成总结.txt` - Task 4A.4: 工况管理

**系统完善** (3个):
- `PHASE4_TASK4B.1_完成总结.txt` - Task 4B.1: 用户体验
- `PHASE4B1_测试指南.md` - Phase 4B.1测试指南
- [`PHASE4B2_完成总结.md`](phase_summaries/phase4/PHASE4B2_完成总结.md) - Phase 4B.2: 错误处理体系 ⭐

---

## 🐛 3. Bug修复记录 (bug_fixes/)

### 综合修复报告 (2个)
- [`bug_fix_20251109.md`](bug_fixes/bug_fix_20251109.md) - 2025-11-09 Bug修复总结 ⭐
- `验证与修复总结_20251107.txt` - 2025-11-07 修复总结

### 具体问题修复 (5个)
- `ISSUE_FIX_truss_type_default.txt` - 问题1: 桁架类型默认值
- `ISSUE_FIX_cad_output_dir.txt` - 问题2: CAD输出目录
- `ISSUE_FIX_design_summary_format.txt` - 问题3: 结果摘要格式
- `ISSUE_FIX_result_summary.txt` - 问题4: 结果摘要生成
- `ISSUE_FIX_iteration_convergence.txt` - 问题5: 迭代收敛

---

## 🔧 4. MCP相关文档 (mcp/)

- [`MCP_ISSUE.md`](mcp/MCP_ISSUE.md) - MCP技术问题与决策分析
- `MCP_HEIGHT_SPAN_RATIO_VALIDATION.md` - 高跨比验证实现

**注意**: MCP功能已暂停开发，使用本地模式替代。详见 `MCP_ISSUE.md`

---

## 🧪 5. 测试相关文档 (testing/)

- [`AB_TEST_README.md`](testing/AB_TEST_README.md) - A/B测试说明（传统 vs 混合优化）
- `test_output.txt` - 测试输出示例

---

## 📦 6. 归档文档 (archives/)

### 技术说明 (1个)
- `LLM重试机制说明.txt` - LLM自动重试机制

### 快速参考 (1个)
- `开发注意事项_快速参考.txt` - 开发注意事项速查

### 项目管理 (2个)
- `文件整理说明.md` - 项目文件整理记录
- `项目整理与文档创建总结.txt` - 项目整理总结

---

## 🎯 文档快速查找

### 按功能查找

**新手入门**:
→ [`guides/QUICKSTART.md`](guides/QUICKSTART.md)
→ [`guides/API配置指南.md`](guides/API配置指南.md)

**功能使用**:
→ [`guides/hybrid_optimization_guide.md`](guides/hybrid_optimization_guide.md) (AI混合优化)
→ [`guides/完整工作流测试指南.md`](guides/完整工作流测试指南.md) (端到端测试)

**开发参考**:
→ [`guides/开发经验总结.md`](guides/开发经验总结.md) (最佳实践)
→ [`bug_fixes/bug_fix_20251109.md`](bug_fixes/bug_fix_20251109.md) (问题修复)

**Phase进度**:
→ [`phase_summaries/phase1/`](phase_summaries/phase1/) (基础流程)
→ [`phase_summaries/phase2/`](phase_summaries/phase2/) (NLU)
→ [`phase_summaries/phase3/`](phase_summaries/phase3/) (优化)
→ [`phase_summaries/phase4/`](phase_summaries/phase4/) (系统完善)

**问题排查**:
→ [`bug_fixes/`](bug_fixes/) (所有问题修复记录)
→ [`mcp/MCP_ISSUE.md`](mcp/MCP_ISSUE.md) (MCP问题分析)

---

## 📝 按时间查找

### 2025-11-10
- [`phase_summaries/phase4/PHASE4B2_完成总结.md`](phase_summaries/phase4/PHASE4B2_完成总结.md) (Phase 4B.2完成)

### 2025-11-09
- [`bug_fixes/bug_fix_20251109.md`](bug_fixes/bug_fix_20251109.md) (Bug修复总结)

### 2025-11-08
- `phase_summaries/phase4/PHASE4_TASK4A.*` (MCP实现)

### 2025-11-07
- `bug_fixes/验证与修复总结_20251107.txt` (早期修复)

### 2025-11-05 至 2025-11-06
- Phase 1-3 相关文档

---

## ⭐ 重要文档（必读）

1. **[guides/QUICKSTART.md](guides/QUICKSTART.md)** - 快速开始
2. **[guides/开发经验总结.md](guides/开发经验总结.md)** - 开发最佳实践
3. **[guides/hybrid_optimization_guide.md](guides/hybrid_optimization_guide.md)** - AI混合优化指南
4. **[phase_summaries/phase4/PHASE4B2_完成总结.md](phase_summaries/phase4/PHASE4B2_完成总结.md)** - 错误处理体系
5. **[bug_fixes/bug_fix_20251109.md](bug_fixes/bug_fix_20251109.md)** - 最新Bug修复

---

## 📊 文档统计

| 分类 | 文件数 | 说明 |
|------|--------|------|
| 使用指南 | 10个 | 快速开始、配置、功能指南、3D桁架 |
| Phase总结 | 18个 | 各阶段完成报告 |
| Bug修复 | 7个 | 问题修复记录 |
| MCP文档 | 2个 | MCP相关（已暂停） |
| 测试文档 | 2个 | A/B测试等 |
| 归档文档 | 4个 | 历史文档 |
| **总计** | **43个** | **完整项目文档** |

---

## 🔄 文档维护

### 命名规范

**Phase总结**:
- 格式: `PHASE{N}_TASK{N.M}_完成总结.txt`
- 示例: `PHASE2_TASK2.1_完成总结.txt`

**Bug修复**:
- 格式: `ISSUE_FIX_{问题描述}.txt` 或 `bug_fix_{日期}.md`
- 示例: `ISSUE_FIX_truss_type_default.txt`

**指南文档**:
- 格式: `{功能名称}_guide.md` 或 `{功能描述}.md`
- 示例: `hybrid_optimization_guide.md`

### 更新记录

**2025-11-18** (Phase 4B.3-4完成):
- 新增3个3D桁架文档:
  - `USER_MANUAL_3D.md` - 立体桁架用户手册
  - `DEVELOPMENT_GUIDE_3D.md` - 3D几何算法开发文档
  - `API_REFERENCE.md` - API参考文档
- 文档总数: 40 → 43个
- 使用指南: 7 → 10个

**2025-11-10 晚上**:
- 重新整理docs文件夹，创建6个分类子文件夹
- 所有40个文档按功能分类归档
- 更新本文档索引，添加完整的分类导航

**2025-11-09**:
- 创建初始文档索引

---

## 📞 相关链接

- **测试文档**: [`../tests/README.md`](../tests/README.md)
- **项目主文档**: [`../README.md`](../README.md)
- **代码文档**: 见各模块代码注释

---

**文档组织者**: Project Team
**维护周期**: 每个Phase完成后更新
**文档格式**: Markdown (.md) 为主，部分历史文档为 .txt
