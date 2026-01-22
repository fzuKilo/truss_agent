# 快速开始指南 - Truss Agent

## 🚀 5分钟上手

### 步骤1: 安装依赖

```bash
cd C:\Users\Lin\Desktop\test\truss_agent
pip install -r requirements.txt
```

**核心依赖：**
- langgraph
- langchain
- pydantic
- python-dotenv

---

### 步骤2: 测试工作流（推荐先测试）

**测试模式1：仅测试Ansys分析（不需要AutoCAD）**

```bash
python test_workflow.py
```

选择选项 `1` - 测试完整工作流（不含CAD）

**预期输出：**
- ✓ Ansys模块加载成功
- ✓ APDL脚本生成成功
- ✓ APDL验证通过
- ✓ 分析完成（模拟结果）
- ✓ 验证完成

**测试模式2：仅测试AnsysTool**

```bash
python test_workflow.py
```

选择选项 `2` - 仅测试AnsysTool

---

### 步骤3: 运行完整流程（需要AutoCAD）

```bash
python main.py
```

**交互流程：**

1. **输入参数**
   ```
   是否使用默认参数? (y/n) [y]: y
   ```

2. **查看工作流结构**（可选）
   ```
   是否显示工作流结构? (y/n) [n]: n
   ```

3. **自动执行**
   - Ansys分析
   - 结果验证
   - CAD图纸生成

4. **查看结果**
   - 控制台显示执行摘要
   - 结果保存到 `output/result_simple.json`
   - CAD图纸保存到桌面

---

## 📋 默认参数说明

```python
{
    "truss_type": "simple",      # 简单三角形桁架
    "span": 6000,                # 跨度 6m
    "height": 1500,              # 高度 1.5m
    "segments": 4,               # 4个节间
    "width": 1000,               # 宽度 1m
    "material": {
        "elastic_modulus": 206000,   # 弹性模量 206 GPa (钢材)
        "density": 7.85e-9,          # 密度 7850 kg/m³
        "poisson_ratio": 0.3         # 泊松比 0.3
    },
    "section": {
        "area": 2000,                # 截面积 2000 mm²
        "outer_diameter": 60,        # 外径 60 mm
        "thickness": 5               # 壁厚 5 mm
    },
    "loads": {
        "vertical_load": -5000       # 竖向荷载 -5000 N (向下)
    }
}
```

---

## 🎯 自定义参数

运行 `python main.py` 后：

```
是否使用默认参数? (y/n) [y]: n

请输入自定义参数:
  桁架类型 [simple]: plane
  跨度(mm) [6000]: 12000
  高度(mm) [1500]: 2000
  节间数 [4]: 6
  宽度(mm) [1000]: 1000
  竖向荷载(N) [-5000]: -10000
```

**支持的桁架类型：**
- `simple` - 简单三角形桁架
- `plane` - 平面桁架
- `bridge` - 桥式桁架（Warren）
- `roof` - 屋顶桁架

---

## 📂 输出文件位置

### 1. Ansys分析结果
```
truss_agent/output/ansys/
├── truss_simple.txt         # APDL脚本
└── ...                      # 其他分析文件（后续）
```

### 2. CAD图纸（生成到桌面）
```
Desktop/国标桁架图纸_20251104_123456/
├── 桁架设计_simple_总平面图_A3.dwg
├── 桁架设计_simple_正面图_A3.dwg
└── 桁架设计_simple_立面图_A3.dwg
```

### 3. JSON结果
```
truss_agent/output/
└── result_simple.json       # 完整执行结果
```

---

## 🧪 测试检查清单

### Phase 1.3 功能验证

- [ ] **环境检查**
  ```bash
  python -c "import langgraph; print('LangGraph OK')"
  ```

- [ ] **AnsysTool独立测试**
  ```bash
  python tools/ansys_tool.py
  ```
  预期：生成APDL脚本，验证通过，返回分析结果

- [ ] **工作流测试（不含CAD）**
  ```bash
  python test_workflow.py
  # 选择 1
  ```
  预期：Ansys分析 → 验证 → 显示结果

- [ ] **CADTool独立测试**（需要AutoCAD）
  ```bash
  python tools/cad_tool.py
  ```
  预期：连接AutoCAD，生成3张图纸

- [ ] **完整流程测试**（需要AutoCAD）
  ```bash
  python main.py
  # 使用默认参数
  ```
  预期：完整执行，生成图纸和JSON结果

---

## ⚠️ 常见问题

### 1. 找不到模块
```
ModuleNotFoundError: No module named 'langgraph'
```
**解决：**
```bash
pip install -r requirements.txt
```

### 2. AnsysTool加载失败
```
✗ Ansys模块加载失败
```
**检查：**
- AnsysTool文件夹是否在 `../AnsysTool`
- Python文件是否完整

### 3. CAD连接失败
```
✗ 无法连接AutoCAD
```
**检查：**
- AutoCAD是否已安装
- 是否有COM访问权限
- 尝试先手动打开AutoCAD

### 4. 路径错误
```
FileNotFoundError: ...
```
**确保：**
- 当前目录在 `C:\Users\Lin\Desktop\test\truss_agent`
- 使用 `cd` 命令切换到正确目录

---

## 📊 工作流说明

```
用户输入参数
    ↓
[Ansys分析节点]
  • 生成APDL脚本
  • 验证脚本
  • 执行分析（Phase 1为模拟）
    ↓
[结果验证节点]
  • 检查应力是否超限
  • 检查位移是否过大
  • 给出改进建议
    ↓
[CAD生成节点]
  • 连接AutoCAD
  • 生成国标图纸
  • 保存DWG文件
    ↓
完成
```

---

## 🔧 Phase 1限制

1. **Ansys分析为模拟结果**
   - 使用简化公式估算
   - 真实Ansys调用需在后续集成

2. **CAD仅生成3张主要图纸**
   - 总平面图
   - 正面图
   - 立面图
   - 完整版10张图纸在Phase 4

3. **验证失败仍继续**
   - Phase 1即使不合格也会生成CAD
   - Phase 3将增加优化循环

---

## 📚 下一步

完成Phase 1.3后，可以继续：

- **Phase 2:** AI自然语言理解（输入"设计24米跨度桁架"）
- **Phase 3:** 优化循环（自动调整参数直到合格）
- **Phase 4:** 完整集成与优化

---

## 💡 提示

1. **首次使用建议先运行测试：**
   ```bash
   python test_workflow.py
   ```

2. **测试完成后再运行完整流程：**
   ```bash
   python main.py
   ```

3. **遇到问题查看日志：**
   - 控制台输出
   - `output/result_*.json`

---

**准备好了吗？开始你的第一次桁架设计吧！** 🚀

```bash
cd C:\Users\Lin\Desktop\test\truss_agent
python test_workflow.py
```
