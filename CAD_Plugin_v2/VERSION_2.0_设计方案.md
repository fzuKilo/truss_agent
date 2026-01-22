# CAD Plugin v2.0 - 设计方案

**版本**: 2.0
**创建时间**: 2025-11-20
**目标**: 在v1.0基础上增加自动绘图功能

---

## 🎯 v2.0 新增功能

### 主要增强

1. **自动绘制到AutoCAD** ⭐ 核心新功能
   - LISP插件直接绘制桁架结构
   - 无需外部Python工具
   - 从test_logs读取CAD脚本文件
   - 完整的节点和杆件绘制

2. **增强的命令**
   - `TRUSSDESIGN2` - 设计+自动绘制
   - `TRUSSDRAW` - 从日志文件绘制
   - `TRUSSCHECK2` - 增强的连接检查
   - `TRUSSHELP2` - v2.0帮助

3. **后端API增强**
   - 返回LISP绘图脚本
   - 保存到test_logs/api_design_xxx/目录
   - 生成标准CAD脚本文件

---

## 🏗️ 技术方案

### 方案选择：读取CAD脚本文件

**原理**:
1. 后端在test_logs中生成标准CAD脚本（.scr）
2. LISP读取脚本文件路径
3. LISP执行AutoCAD SCRIPT命令加载脚本
4. 自动完成绘制

**优点**:
- ✅ 避免LISP解析复杂JSON
- ✅ 利用AutoCAD原生SCRIPT功能
- ✅ 稳定可靠
- ✅ 易于调试

**实现流程**:
```
用户: TRUSSDESIGN2 设计12米跨度桁架
  ↓
LISP: 调用后端API
  ↓
后端: 执行设计工作流
  ↓
后端: 生成CAD脚本到test_logs/api_design_xxx/truss.scr
  ↓
后端: 返回JSON包含脚本路径
  ↓
LISP: 解析路径
  ↓
LISP: 执行 (command "SCRIPT" script-path)
  ↓
AutoCAD: 自动绘制桁架
```

---

## 📁 文件结构

### CAD_Plugin_v2/ 目录

```
CAD_Plugin_v2/
├── truss_design_v2.lsp          - 主插件（增强版）
├── acaddoc_v2.lsp               - 自动加载配置
├── VERSION_2.0_设计方案.md      - 本文件
├── 使用说明_v2.0.txt            - 使用文档
└── 安装插件_v2.bat              - 安装脚本
```

### 后端增强（在原truss_agent中）

```
truss_agent/cad_plugin_server/
├── main.py                      - 修改API返回
└── services/
    └── cad_script_generator.py  - 新增：CAD脚本生成器
```

---

## 🔧 核心实现

### 1. LISP增强 (truss_design_v2.lsp)

**新增函数**:

```lisp
;;; 执行CAD脚本文件
(defun truss-execute-script (script-path)
  "执行AutoCAD脚本文件进行绘制"
  (if (findfile script-path)
    (progn
      (command "SCRIPT" script-path)
      (truss-ok (strcat "正在绘制: " script-path))
    )
    (truss-error "脚本文件不存在")
  )
)

;;; 从日志目录查找最新脚本
(defun truss-find-latest-script (log-dir)
  "从test_logs目录查找最新的CAD脚本"
  ;; 查找api_design_*目录
  ;; 返回最新的truss.scr路径
)

;;; TRUSSDESIGN2命令（设计+绘制）
(defun c:TRUSSDESIGN2 ()
  "桁架智能设计v2.0 - 自动绘制版本"
  ;; 1. 检查后端
  ;; 2. 获取用户输入
  ;; 3. 调用设计API
  ;; 4. 解析返回的脚本路径
  ;; 5. 执行脚本绘制
)

;;; TRUSSDRAW命令（单独绘制）
(defun c:TRUSSDRAW ()
  "从最新日志文件绘制桁架"
  ;; 1. 查找最新test_logs
  ;; 2. 读取脚本文件
  ;; 3. 执行绘制
)
```

### 2. 后端增强 (cad_script_generator.py)

**新增服务**:

```python
def generate_cad_script(geometry: Dict, output_dir: Path) -> str:
    """
    生成AutoCAD脚本文件

    Args:
        geometry: 几何数据（节点、杆件）
        output_dir: 输出目录（test_logs/api_design_xxx/）

    Returns:
        脚本文件完整路径
    """
    script_lines = []

    # 绘制节点
    for node in geometry['nodes']:
        x, y, z = node['x'], node['y'], node['z']
        script_lines.append(f"CIRCLE {x},{y},{z} 50")

    # 绘制杆件
    for member in geometry['members']:
        start = geometry['nodes'][member['start_node']]
        end = geometry['nodes'][member['end_node']]
        script_lines.append(f"LINE {start['x']},{start['y']},{start['z']} {end['x']},{end['y']},{end['z']} ")

    # 保存脚本
    script_path = output_dir / "truss_draw.scr"
    script_path.write_text('\n'.join(script_lines))

    return str(script_path)
```

### 3. API响应增强

**main.py 修改**:

```python
@app.post("/api/design/run", response_model=DesignResponse)
async def run_design(request: DesignRequest):
    # ... 现有逻辑 ...

    # 生成CAD脚本（新增）
    from cad_plugin_server.services.cad_script_generator import generate_cad_script

    script_path = generate_cad_script(geometry, log_dir)

    # 返回响应（包含脚本路径）
    return DesignResponse(
        status="success",
        truss_params=final_state.get("truss_params", {}),
        geometry=geometry,
        summary=summary,
        script_path=script_path  # 新增字段
    )
```

---

## 📋 v1.0 vs v2.0 对比

| 特性 | v1.0 | v2.0 |
|------|------|------|
| 命令行调用 | ✅ | ✅ |
| 后端通信 | ✅ | ✅ |
| 设计功能 | ✅ | ✅ |
| 日志生成 | ✅ | ✅ |
| **自动绘图** | ❌ | ✅ ⭐ |
| 脚本路径返回 | ❌ | ✅ |
| 单独绘制命令 | ❌ | ✅ |

---

## 🚀 使用场景

### v1.0 使用场景
```
Command: TRUSSDESIGN
请输入桁架设计需求: 设计12米跨度桁架
[OK] 设计完成
[提示: 使用Python工具绘制]
```

### v2.0 使用场景
```
Command: TRUSSDESIGN2
请输入桁架设计需求: 设计12米跨度桁架
[正在设计...]
[OK] 设计完成
[正在绘制...]
[OK] 绘制完成！桁架已自动绘制到图纸
```

---

## ⚠️ 兼容性

### 完全向后兼容

- v1.0 继续可用（CAD_Plugin/）
- v2.0 独立文件夹（CAD_Plugin_v2/）
- 用户可以选择使用哪个版本
- 共享同一个后端服务

### 切换方式

```
使用v1.0:
  APPLOAD → CAD_Plugin/truss_design.lsp
  命令: TRUSSDESIGN, TRUSSCHECK, TRUSSHELP

使用v2.0:
  APPLOAD → CAD_Plugin_v2/truss_design_v2.lsp
  命令: TRUSSDESIGN2, TRUSSDRAW, TRUSSCHECK2, TRUSSHELP2
```

---

## 📊 开发计划

### Phase 1: 后端增强
- [x] 设计CAD脚本生成器
- [ ] 实现generate_cad_script()
- [ ] 修改main.py API响应
- [ ] 测试脚本生成

### Phase 2: LISP插件开发
- [ ] 复制v1.0代码到v2
- [ ] 添加脚本执行功能
- [ ] 实现TRUSSDESIGN2命令
- [ ] 实现TRUSSDRAW命令
- [ ] 更新命令名称

### Phase 3: 测试验证
- [ ] 后端API测试
- [ ] LISP绘制测试
- [ ] 完整流程测试
- [ ] 文档编写

---

## 🎯 成功标准

✅ **功能标准**:
1. TRUSSDESIGN2命令能完整执行设计+绘制
2. 绘制的桁架结构正确
3. 从test_logs读取脚本成功
4. v1.0功能不受影响

✅ **性能标准**:
1. 绘制速度<5秒
2. 脚本文件<100KB
3. 无内存泄漏

✅ **用户体验标准**:
1. 一个命令完成全流程
2. 清晰的进度提示
3. 错误信息友好

---

## 📝 下一步行动

立即开始:
1. 创建cad_script_generator.py
2. 修改main.py添加脚本生成
3. 创建truss_design_v2.lsp
4. 测试完整流程

预计开发时间: 1-2小时

---

**版本**: 2.0
**状态**: 设计完成，开始开发
**作者**: Claude Code
**日期**: 2025-11-20
