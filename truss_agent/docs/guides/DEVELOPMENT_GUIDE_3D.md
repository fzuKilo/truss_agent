# Truss Agent 3.0 开发文档 - 立体桁架实现

Truss Agent 3D空间桁架技术实现文档

**版本**: 3.0
**最后更新**: 2025-11-18
**适用对象**: 开发者、系统架构师

---

## 目录

1. [3D几何生成算法](#3d几何生成算法)
2. [荷载分配原理](#荷载分配原理)
3. [等轴测投影算法](#等轴测投影算法)
4. [Ansys 3D建模](#ansys-3d建模)
5. [性能优化](#性能优化)
6. [测试策略](#测试策略)

---

## 3D几何生成算法

### 概述

3D空间桁架的几何生成是整个系统的核心。我们需要生成节点坐标和杆件连接关系。

### 正交网架 (Orthogonal Grid)

#### 节点生成

正交网架包含上弦和下弦两层节点。

**上弦节点**:

```python
def generate_top_chord_nodes(span_x, span_y, height, segments_x, segments_y):
    """
    生成上弦节点

    参数:
        span_x: X方向跨度 (mm)
        span_y: Y方向跨度 (mm)
        height: 网架高度 (mm)
        segments_x: X方向节间数
        segments_y: Y方向节间数

    返回:
        List[Tuple[float, float, float]]: 节点坐标列表 (x, y, z)
    """
    top_nodes = []
    dx = span_x / segments_x  # X方向节间距
    dy = span_y / segments_y  # Y方向节间距

    for i in range(segments_x + 1):
        for j in range(segments_y + 1):
            x = i * dx
            y = j * dy
            z = height  # 上弦在高度height处
            top_nodes.append((x, y, z))

    return top_nodes
```

**下弦节点**:

```python
def generate_bottom_chord_nodes(span_x, span_y, segments_x, segments_y):
    """
    生成下弦节点

    参数: 同上弦节点

    返回:
        List[Tuple[float, float, float]]: 节点坐标列表 (x, y, z)
    """
    bottom_nodes = []
    dx = span_x / segments_x
    dy = span_y / segments_y

    for i in range(segments_x + 1):
        for j in range(segments_y + 1):
            x = i * dx
            y = j * dy
            z = 0  # 下弦在z=0平面
            bottom_nodes.append((x, y, z))

    return bottom_nodes
```

**节点数量**:
- 上弦节点: `(segments_x + 1) × (segments_y + 1)`
- 下弦节点: `(segments_x + 1) × (segments_y + 1)`
- 总节点数: `2 × (segments_x + 1) × (segments_y + 1)`

---

#### 杆件生成

杆件分为三类：上弦杆、下弦杆、腹杆

**上弦杆** (X方向和Y方向):

```python
def generate_top_chord_members(top_nodes, segments_x, segments_y):
    """
    生成上弦杆件

    杆件类型:
        1. X方向上弦杆
        2. Y方向上弦杆
    """
    members = []
    n_cols = segments_y + 1  # Y方向节点数

    # X方向上弦杆
    for i in range(segments_x):
        for j in range(segments_y + 1):
            node_1 = i * n_cols + j
            node_2 = (i + 1) * n_cols + j
            members.append({
                'start_node': node_1,
                'end_node': node_2,
                'type': 'top_chord_x'
            })

    # Y方向上弦杆
    for i in range(segments_x + 1):
        for j in range(segments_y):
            node_1 = i * n_cols + j
            node_2 = i * n_cols + (j + 1)
            members.append({
                'start_node': node_1,
                'end_node': node_2,
                'type': 'top_chord_y'
            })

    return members
```

**下弦杆** (类似上弦杆):

```python
def generate_bottom_chord_members(bottom_nodes, segments_x, segments_y):
    """生成下弦杆件（逻辑同上弦杆）"""
    # 实现与上弦杆相同，只是节点索引偏移
    pass
```

**腹杆** (连接上下弦):

```python
def generate_web_members(top_nodes, bottom_nodes, segments_x, segments_y):
    """
    生成腹杆

    腹杆类型:
        1. 竖腹杆: 上弦节点 -> 下弦节点（垂直）
        2. 斜腹杆: 上弦节点 -> 相邻下弦节点（斜向）
    """
    members = []
    n_cols = segments_y + 1
    n_top = len(top_nodes)

    for i in range(segments_x + 1):
        for j in range(segments_y + 1):
            top_node = i * n_cols + j
            bottom_node = n_top + i * n_cols + j

            # 竖腹杆
            members.append({
                'start_node': top_node,
                'end_node': bottom_node,
                'type': 'vertical_web'
            })

            # 斜腹杆（4个方向）
            if i < segments_x:
                members.append({
                    'start_node': top_node,
                    'end_node': n_top + (i+1) * n_cols + j,
                    'type': 'diagonal_web'
                })

            if j < segments_y:
                members.append({
                    'start_node': top_node,
                    'end_node': n_top + i * n_cols + (j+1),
                    'type': 'diagonal_web'
                })

            # ... 其他方向

    return members
```

**杆件数量估算**:
- 上弦杆: 约 `segments_x × (segments_y + 1) + segments_y × (segments_x + 1)`
- 下弦杆: 同上弦杆
- 腹杆: 约 `5 × (segments_x + 1) × (segments_y + 1)` (竖杆+4向斜杆)
- 总杆件数: 约 `2×弦杆 + 5×节点数`

**示例**: 8×8网格
- 节点数: 2 × 9 × 9 = 162个
- 杆件数: 约800根

---

### 斜交网架 (Diagonal Grid)

斜交网架的上下弦杆沿对角线方向布置。

**节点生成**: 与正交网架相同

**杆件生成**: 上下弦杆沿45°方向

```python
def generate_diagonal_chord_members(nodes, segments_x, segments_y):
    """
    生成斜交网架的弦杆

    杆件方向:
        1. +45°方向（东北-西南）
        2. -45°方向（西北-东南）
    """
    members = []
    n_cols = segments_y + 1

    # +45°方向
    for i in range(segments_x):
        for j in range(segments_y):
            node_1 = i * n_cols + j
            node_2 = (i + 1) * n_cols + (j + 1)
            members.append({
                'start_node': node_1,
                'end_node': node_2,
                'type': 'diagonal_chord_45'
            })

    # -45°方向
    for i in range(segments_x):
        for j in range(1, segments_y + 1):
            node_1 = i * n_cols + j
            node_2 = (i + 1) * n_cols + (j - 1)
            members.append({
                'start_node': node_1,
                'end_node': node_2,
                'type': 'diagonal_chord_-45'
            })

    return members
```

---

## 荷载分配原理

### 影响面积法

3D网架的荷载按影响面积分配到节点。

### 原理

每个节点承担其周围一定面积的荷载。

**节点类型**:
1. **角节点**: 1/4网格面积
2. **边节点**: 1/2网格面积
3. **内部节点**: 完整网格面积

### 计算公式

**网格面积**:
```
grid_area = (span_x / segments_x) × (span_y / segments_y)
```

**角节点荷载**:
```
F_corner = load_per_area × grid_area × 0.25
```

**边节点荷载**:
```
F_edge = load_per_area × grid_area × 0.5
```

**内部节点荷载**:
```
F_internal = load_per_area × grid_area × 1.0
```

### 实现代码

```python
def distribute_loads_3d(span_x, span_y, segments_x, segments_y,
                         total_load, apply_to='top'):
    """
    3D荷载分配

    参数:
        span_x, span_y: 跨度 (mm)
        segments_x, segments_y: 节间数
        total_load: 总荷载 (N)
        apply_to: 施加位置 ('top' 或 'bottom')

    返回:
        Dict[int, float]: {节点编号: 荷载值}
    """
    # 计算荷载密度
    area = span_x * span_y / 1e6  # 转换为m²
    load_per_area = total_load / area  # N/m²

    # 单个网格面积
    grid_area = (span_x / segments_x) * (span_y / segments_y) / 1e6

    node_loads = {}
    n_cols = segments_y + 1

    for i in range(segments_x + 1):
        for j in range(segments_y + 1):
            node_id = i * n_cols + j

            # 判断节点类型
            is_corner = (i in [0, segments_x]) and (j in [0, segments_y])
            is_edge_x = (i in [0, segments_x]) and (0 < j < segments_y)
            is_edge_y = (0 < i < segments_x) and (j in [0, segments_y])
            is_edge = is_edge_x or is_edge_y

            # 计算影响系数
            if is_corner:
                factor = 0.25
            elif is_edge:
                factor = 0.5
            else:
                factor = 1.0

            # 计算节点荷载
            node_load = load_per_area * grid_area * factor
            node_loads[node_id] = node_load

    return node_loads
```

### 验证

**总荷载守恒**:
```python
sum(node_loads.values()) ≈ total_load
```

**示例**: 12m×12m网架，8×8网格，荷载432kN

```
网格面积 = 1.5m × 1.5m = 2.25 m²
荷载密度 = 432000 N / 144 m² = 3000 N/m²

角节点荷载 = 3000 × 2.25 × 0.25 = 1687.5 N
边节点荷载 = 3000 × 2.25 × 0.5  = 3375 N
内部节点荷载 = 3000 × 2.25 × 1.0 = 6750 N

验证:
  4个角节点: 4 × 1687.5 = 6750 N
  28个边节点: 28 × 3375 = 94500 N
  49个内部节点: 49 × 6750 = 330750 N
  总计: 432000 N ✓
```

---

## 等轴测投影算法

### 原理

等轴测投影（Isometric Projection）是一种伪3D投影，将3D坐标投影到2D平面。

### 投影公式

```
x_iso = (x - y) × cos(30°)
y_iso = (x + y) × sin(30°) + z
```

其中:
- `(x, y, z)`: 3D空间坐标
- `(x_iso, y_iso)`: 2D投影坐标
- `cos(30°) = √3 / 2 ≈ 0.866`
- `sin(30°) = 0.5`

### 实现代码

```python
import math

def isometric_projection(x, y, z):
    """
    等轴测投影

    参数:
        x, y, z: 3D坐标 (mm)

    返回:
        (x_iso, y_iso): 2D投影坐标 (mm)
    """
    cos_30 = math.sqrt(3) / 2
    sin_30 = 0.5

    x_iso = (x - y) * cos_30
    y_iso = (x + y) * sin_30 + z

    return x_iso, y_iso
```

### CAD绘制

```python
def draw_isometric_view(drawer, nodes, members):
    """
    绘制等轴测图

    参数:
        drawer: CAD绘图对象
        nodes: 节点列表 [(x, y, z), ...]
        members: 杆件列表 [{'start': node_i, 'end': node_j}, ...]
    """
    # 投影所有节点
    projected_nodes = []
    for x, y, z in nodes:
        x_iso, y_iso = isometric_projection(x, y, z)
        projected_nodes.append((x_iso, y_iso))

    # 绘制杆件
    for member in members:
        start = projected_nodes[member['start']]
        end = projected_nodes[member['end']]
        drawer.add_line(start, end)

    # 绘制节点
    for node in projected_nodes:
        drawer.add_circle(node, radius=50)
```

### 视角调整

可以通过旋转3D坐标来调整视角：

```python
def rotate_z(x, y, z, angle):
    """绕Z轴旋转"""
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    x_new = x * cos_a - y * sin_a
    y_new = x * sin_a + y * cos_a
    z_new = z

    return x_new, y_new, z_new
```

---

## Ansys 3D建模

### APDL脚本生成

Ansys APDL（ANSYS Parametric Design Language）用于3D有限元建模。

### 节点定义

```apdl
! 定义节点
N, 1, 0, 0, 0              ! 节点1: (0, 0, 0)
N, 2, 1500, 0, 0           ! 节点2: (1500, 0, 0)
N, 3, 0, 1500, 0           ! 节点3: (0, 1500, 0)
N, 4, 0, 0, 1200           ! 节点4: (0, 0, 1200) - 上弦
...
```

### 杆件定义

```apdl
! 定义单元类型
ET, 1, LINK180             ! 杆单元

! 定义材料
MP, EX, 1, 206000          ! 弹性模量 (MPa)
MP, PRXY, 1, 0.3           ! 泊松比
MP, DENS, 1, 7.85e-9       ! 密度 (tonne/mm^3)

! 定义截面
SECTYPE, 1, LINK           ! 截面类型
SECDATA, 5000              ! 截面面积 (mm²)

! 定义杆件
E, 1, 2                    ! 单元1: 连接节点1和2
E, 2, 3                    ! 单元2: 连接节点2和3
...
```

### 边界条件

```apdl
! 四角支撑
D, 1, ALL, 0               ! 节点1: 完全固定
D, 9, ALL, 0               ! 节点9: 完全固定 (右后角)
D, 73, ALL, 0              ! 节点73: 完全固定 (左前角)
D, 81, ALL, 0              ! 节点81: 完全固定 (右前角)
```

### 荷载施加

```apdl
! 施加节点荷载
F, 10, FZ, -6750           ! 节点10: Z方向荷载-6750N (内部节点)
F, 11, FZ, -6750           ! 节点11: Z方向荷载-6750N
F, 2, FZ, -3375            ! 节点2: Z方向荷载-3375N (边节点)
F, 1, FZ, -1687.5          ! 节点1: Z方向荷载-1687.5N (角节点)
...
```

### 求解

```apdl
! 求解
/SOLU
ANTYPE, STATIC             ! 静力分析
SOLVE
FINISH
```

### 后处理

```apdl
! 后处理
/POST1
SET, LAST                  ! 读取最后一个载荷步
ETABLE, STRESS, LS, 1      ! 提取应力
ETABLE, STRAIN, LEPEL, 1   ! 提取应变
*GET, MAX_STRESS, ETAB, , MAX  ! 获取最大应力
*GET, MAX_DISP, NODE, 0, U, Z, MAX  ! 获取最大位移
```

---

## 性能优化

### 1. 节点编号优化

使用矩阵索引减少计算：

```python
def node_index(i, j, n_cols):
    """计算节点编号"""
    return i * n_cols + j
```

### 2. 杆件去重

使用集合避免重复杆件：

```python
members_set = set()
for member in members:
    # 确保start < end
    start, end = sorted([member['start'], member['end']])
    members_set.add((start, end))
```

### 3. 并行处理

对于大型网架，可以并行生成节点：

```python
from multiprocessing import Pool

def generate_large_grid(span_x, span_y, height, segments_x, segments_y):
    with Pool(4) as pool:
        # 并行生成上弦、下弦
        top_nodes = pool.apply_async(generate_top_chord, ...)
        bottom_nodes = pool.apply_async(generate_bottom_chord, ...)

        top = top_nodes.get()
        bottom = bottom_nodes.get()

    return top + bottom
```

### 4. 内存优化

对于超大网架（节点>10000），使用NumPy数组：

```python
import numpy as np

# 使用NumPy数组存储节点
nodes = np.zeros((n_nodes, 3), dtype=np.float32)

# 批量生成
for i in range(segments_x + 1):
    for j in range(segments_y + 1):
        idx = node_index(i, j, n_cols)
        nodes[idx] = [i * dx, j * dy, height]
```

---

## 测试策略

### 单元测试

```python
def test_node_generation():
    """测试节点生成"""
    nodes = generate_grid_nodes(12000, 12000, 1200, 8, 8)

    # 检查节点数量
    assert len(nodes) == 2 * 9 * 9  # 162个节点

    # 检查第一个节点
    assert nodes[0] == (0, 0, 0)

    # 检查最后一个上弦节点
    assert nodes[80] == (12000, 12000, 1200)
```

### 集成测试

```python
def test_full_grid_generation():
    """测试完整网架生成"""
    truss = generate_grid_truss(
        span_x=24000,
        span_y=12000,
        height=2000,
        segments_x=12,
        segments_y=6
    )

    # 检查节点和杆件
    assert len(truss['nodes']) > 0
    assert len(truss['members']) > 0

    # 检查荷载分配
    loads = distribute_loads_3d(24000, 12000, 12, 6, 432000)
    assert abs(sum(loads.values()) - 432000) < 1  # 误差<1N
```

### 性能测试

```python
import time

def test_performance():
    """测试大型网架生成性能"""
    start = time.time()

    truss = generate_grid_truss(
        span_x=48000,
        span_y=30000,
        height=3000,
        segments_x=32,
        segments_y=20
    )

    duration = time.time() - start

    # 应该在1秒内完成
    assert duration < 1.0

    # 检查节点数
    expected_nodes = 2 * 33 * 21  # 1386个节点
    assert len(truss['nodes']) == expected_nodes
```

---

## 相关文档

- [API参考](API_REFERENCE.md) - API详细说明
- [用户手册](USER_MANUAL_3D.md) - 用户使用指南
- [测试指南](TEST_GUIDE.md) - 测试方法

---

**作者**: Truss Agent Team
**版本**: 1.0.0
**更新日期**: 2025-11-18
