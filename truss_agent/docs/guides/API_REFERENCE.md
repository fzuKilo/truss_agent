# Truss Agent API Reference

Truss Agent 3.0 API参考文档

**版本**: 3.0
**最后更新**: 2025-11-18
**适用范围**: 开发者、系统集成

---

## 目录

1. [性能监控 API](#性能监控-api)
2. [健康检查 API](#健康检查-api)
3. [材料计算 API](#材料计算-api)
4. [3D桁架生成 API](#3d桁架生成-api)
5. [代码验证 API](#代码验证-api)

---

## 性能监控 API

### PerformanceMonitor

性能监控器，用于追踪各阶段耗时和系统资源使用。

#### 初始化

```python
from utils.performance_monitor import PerformanceMonitor

monitor = PerformanceMonitor()
```

#### 方法

##### `start_timer(name: str)`

启动计时器

**参数**:
- `name` (str): 计时器名称，例如 'nlu', 'ansys_analysis', 'optimization'

**示例**:
```python
monitor.start_timer('nlu')
# ... 执行NLU操作
```

##### `stop_timer(name: str) -> float`

停止计时器并记录持续时间

**参数**:
- `name` (str): 计时器名称

**返回**:
- `float`: 持续时间（秒）

**示例**:
```python
duration = monitor.stop_timer('nlu')
print(f"NLU耗时: {duration:.2f}s")
```

##### `record_metric(name: str, value: Any)`

记录自定义性能指标

**参数**:
- `name` (str): 指标名称
- `value` (Any): 指标值

**示例**:
```python
monitor.record_metric('optimization_rounds', 5)
monitor.record_metric('final_stress_ratio', 0.85)
```

##### `get_system_metrics() -> Dict[str, Any]`

获取系统资源指标（CPU/内存/磁盘）

**返回**:
- `Dict`: 系统指标字典

**示例**:
```python
metrics = monitor.get_system_metrics()
print(f"CPU使用率: {metrics['cpu_percent']}%")
print(f"内存使用: {metrics['memory_used_mb']} MB")
```

##### `get_performance_summary() -> Dict[str, Any]`

获取性能摘要

**返回**:
- `Dict`: 性能摘要，包含总耗时、各阶段耗时、系统指标等

**示例**:
```python
summary = monitor.get_performance_summary()
print(f"总耗时: {summary['total_time_seconds']}s")
```

##### `print_summary()`

打印性能摘要到控制台

**示例**:
```python
monitor.print_summary()
```

##### `save_report(output_path: Path)`

保存性能报告到文件（JSON和TXT格式）

**参数**:
- `output_path` (Path): 输出文件路径

**示例**:
```python
from pathlib import Path
monitor.save_report(Path('output/test_results'))
# 生成: output/test_results_performance.json
# 生成: output/test_results_performance.txt
```

---

### WorkflowPerformanceTracker

工作流性能追踪器，专门用于追踪LangGraph节点执行

#### 初始化

```python
from utils.performance_monitor import WorkflowPerformanceTracker

tracker = WorkflowPerformanceTracker()
```

#### 方法

##### `start_node(node_name: str)`

开始追踪节点执行

**参数**:
- `node_name` (str): 节点名称，例如 'nlu', 'ansys_analysis', 'optimization'

**示例**:
```python
tracker.start_node('ansys_analysis')
```

##### `end_node(node_name: str, success: bool = True)`

结束节点执行追踪

**参数**:
- `node_name` (str): 节点名称
- `success` (bool): 是否成功，默认True

**示例**:
```python
tracker.end_node('ansys_analysis', success=True)
```

##### `get_node_statistics() -> Dict[str, Any]`

获取节点执行统计

**返回**:
- `Dict`: 包含总执行次数、成功/失败数、各节点统计等

**示例**:
```python
stats = tracker.get_node_statistics()
print(f"总节点执行: {stats['total_nodes_executed']}")
print(f"成功: {stats['successful_nodes']}")
```

##### `print_statistics()`

打印节点统计信息

**示例**:
```python
tracker.print_statistics()
```

---

### 全局监控器

全局单例模式的性能监控器

```python
from utils.performance_monitor import get_global_monitor, reset_global_monitor

# 获取全局监控器
monitor = get_global_monitor()
monitor.start_timer('my_operation')
# ...
monitor.stop_timer('my_operation')

# 重置全局监控器（新的测试/会话）
reset_global_monitor()
```

---

## 健康检查 API

### HealthChecker

系统健康检查器

#### 初始化

```python
from utils.health_check import HealthChecker

checker = HealthChecker()
```

#### 方法

##### `check_ansys() -> HealthCheckResult`

检查Ansys可用性

**返回**:
- `HealthCheckResult`: 检查结果

**示例**:
```python
result = checker.check_ansys()
print(result)  # [OK] Ansys: Ansys 可用 (版本: 2024 R2)
```

##### `check_autocad() -> HealthCheckResult`

检查AutoCAD可用性

**返回**:
- `HealthCheckResult`: 检查结果

##### `check_llm_api() -> HealthCheckResult`

检查LLM API配置

**返回**:
- `HealthCheckResult`: 检查结果

##### `check_disk_space(min_free_gb: float = 5.0) -> HealthCheckResult`

检查磁盘空间

**参数**:
- `min_free_gb` (float): 最小剩余空间（GB），默认5.0

**返回**:
- `HealthCheckResult`: 检查结果

##### `check_memory(min_available_mb: float = 1024) -> HealthCheckResult`

检查内存资源

**参数**:
- `min_available_mb` (float): 最小可用内存（MB），默认1024

**返回**:
- `HealthCheckResult`: 检查结果

##### `check_dependencies() -> HealthCheckResult`

检查Python依赖库完整性

**返回**:
- `HealthCheckResult`: 检查结果

##### `check_python_version() -> HealthCheckResult`

检查Python版本

**返回**:
- `HealthCheckResult`: 检查结果

##### `run_all_checks() -> List[HealthCheckResult]`

运行所有健康检查

**返回**:
- `List[HealthCheckResult]`: 所有检查结果列表

**示例**:
```python
results = checker.run_all_checks()
for result in results:
    print(result)
```

##### `get_summary() -> Dict[str, Any]`

获取健康检查摘要

**返回**:
- `Dict`: 包含总体状态、各项统计等

**示例**:
```python
summary = checker.get_summary()
print(f"总体状态: {summary['overall_status']}")
print(f"健康: {summary['healthy']}, 警告: {summary['warning']}, 错误: {summary['error']}")
```

##### `print_report()`

打印健康检查报告

**示例**:
```python
checker.print_report()
```

##### `save_report(output_path: Path)`

保存健康检查报告（JSON和TXT格式）

**参数**:
- `output_path` (Path): 输出文件路径

**示例**:
```python
from pathlib import Path
checker.save_report(Path('output/health'))
```

---

### HealthCheckResult

健康检查结果对象

#### 属性

- `component` (str): 组件名称
- `status` (str): 状态 ('healthy', 'warning', 'error')
- `message` (str): 状态消息
- `details` (Dict): 详细信息

#### 方法

##### `is_healthy() -> bool`

是否健康

**返回**:
- `bool`: True表示健康

##### `to_dict() -> Dict[str, Any]`

转换为字典

**返回**:
- `Dict`: 字典表示

---

### 快速健康检查

```python
from utils.health_check import run_quick_health_check

# 快速检查（仅检查关键项）
is_healthy = run_quick_health_check()
if not is_healthy:
    print("系统有问题，请修复")
```

---

## 材料计算 API

### MaterialCalculator

材料用量和造价计算器

#### 初始化

```python
from utils.material_calculator import MaterialCalculator

calculator = MaterialCalculator()
```

#### 方法

##### `calculate_steel_weight(members: List[Dict], section_area: float, density: float = 7850) -> Dict[str, float]`

计算用钢量

**参数**:
- `members` (List[Dict]): 杆件列表，每个杆件包含起点和终点坐标
- `section_area` (float): 截面面积（mm²）
- `density` (float): 钢材密度（kg/m³），默认7850

**返回**:
- `Dict`: 包含理论用钢量、考虑损耗的用钢量等

**示例**:
```python
members = [
    {'start': [0, 0, 0], 'end': [1000, 0, 0]},
    # ...
]
weight = calculator.calculate_steel_weight(members, section_area=5000)
print(f"用钢量: {weight['total_weight_with_loss']} 吨")
```

##### `estimate_cost(total_weight_tons: float, steel_price: float = 9000) -> Dict[str, float]`

估算工程造价

**参数**:
- `total_weight_tons` (float): 总用钢量（吨）
- `steel_price` (float): 钢材单价（元/吨），默认9000

**返回**:
- `Dict`: 包含材料费、加工费、安装费、涂装费、综合造价等

**示例**:
```python
cost = calculator.estimate_cost(total_weight_tons=10.5)
print(f"综合造价: {cost['total_cost']} 元")
```

---

## 3D桁架生成 API

### SpaceTrussGenerator

3D空间桁架生成器

#### 初始化

```python
from utils.space_truss_generator import SpaceTrussGenerator

generator = SpaceTrussGenerator()
```

#### 方法

##### `generate_grid_truss(span_x: float, span_y: float, height: float, segments_x: int, segments_y: int, pattern: str = 'orthogonal') -> Dict`

生成网架结构

**参数**:
- `span_x` (float): X方向跨度（mm）
- `span_y` (float): Y方向跨度（mm）
- `height` (float): 高度（mm）
- `segments_x` (int): X方向节间数
- `segments_y` (int): Y方向节间数
- `pattern` (str): 网格模式，可选 'orthogonal'（正交）或 'diagonal'（斜交）

**返回**:
- `Dict`: 包含节点和杆件信息

**示例**:
```python
truss = generator.generate_grid_truss(
    span_x=12000,
    span_y=12000,
    height=1200,
    segments_x=8,
    segments_y=8,
    pattern='orthogonal'
)
print(f"节点数: {len(truss['nodes'])}")
print(f"杆件数: {len(truss['members'])}")
```

---

## 代码验证 API

### GBCodeValidator

GB 50017-2017 规范验证器

#### 初始化

```python
from utils.code_validator import GBCodeValidator

validator = GBCodeValidator()
```

#### 方法

##### `validate_height_span_ratio(height: float, span: float, truss_type: str = 'parallel') -> Dict`

验证高跨比

**参数**:
- `height` (float): 桁架高度（mm）
- `span` (float): 桁架跨度（mm）
- `truss_type` (str): 桁架类型，可选 'parallel', 'triangle', 'grid'

**返回**:
- `Dict`: 验证结果，包含是否合格、建议范围等

**示例**:
```python
result = validator.validate_height_span_ratio(
    height=1200,
    span=12000,
    truss_type='parallel'
)
if result['is_valid']:
    print("高跨比符合规范")
else:
    print(f"建议高跨比: {result['recommended_range']}")
```

---

## 使用示例

### 完整工作流示例

```python
from pathlib import Path
from utils.performance_monitor import PerformanceMonitor
from utils.health_check import run_quick_health_check

# 1. 健康检查
if not run_quick_health_check():
    print("系统检查失败，请修复")
    exit(1)

# 2. 性能监控
monitor = PerformanceMonitor()

# 3. 执行工作流
monitor.start_timer('nlu')
# ... NLU处理
duration_nlu = monitor.stop_timer('nlu')

monitor.start_timer('ansys_analysis')
# ... Ansys分析
duration_ansys = monitor.stop_timer('ansys_analysis')

monitor.start_timer('optimization')
# ... 优化
duration_opt = monitor.stop_timer('optimization')

# 4. 记录指标
monitor.record_metric('optimization_rounds', 5)
monitor.record_metric('final_stress_ratio', 0.85)

# 5. 生成报告
monitor.print_summary()
monitor.save_report(Path('output/test_results'))
```

---

## 错误处理

所有API方法都包含异常处理，建议使用try-except：

```python
from utils.health_check import HealthChecker

try:
    checker = HealthChecker()
    results = checker.run_all_checks()
    # 处理结果
except Exception as e:
    print(f"健康检查失败: {e}")
```

---

## 日志记录

所有模块都使用Python标准logging模块：

```python
import logging

# 设置日志级别
logging.basicConfig(level=logging.INFO)

# 使用API时会自动记录日志
# 例如: [性能监控] 启动计时器: nlu
```

---

## 相关文档

- [用户手册](USER_MANUAL.md) - 面向终端用户
- [开发文档](DEVELOPMENT_GUIDE.md) - 开发者指南
- [测试指南](TEST_GUIDE.md) - 测试方法

---

**维护者**: Truss Agent Team
**更新日期**: 2025-11-18
**版本**: 1.0.0
