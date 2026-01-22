"""
3D空间桁架几何生成器 (Phase 5)
用于生成立体桁架（网架、空间桁架、塔架）的节点和杆件
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple
import math

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class SpaceTrussGenerator:
    """
    3D空间桁架几何生成器

    支持的桁架类型:
    - grid: 网架（正交网格）
    - space: 空间桁架
    - tower: 塔架

    生成内容:
    - 上弦节点坐标
    - 下弦节点坐标
    - 上弦杆件连接
    - 下弦杆件连接
    - 腹杆连接
    - 支撑约束
    """

    def __init__(self, params: Dict[str, Any]):
        """
        初始化3D桁架生成器

        Args:
            params: 桁架参数字典，必须包含:
                - span_x: x方向跨度 (mm)
                - span_y: y方向跨度 (mm)
                - height: 桁架高度 (mm)
                - segments_x: x方向分段数
                - segments_y: y方向分段数
                - grid_pattern: 网格模式 (orthogonal/diagonal/two-way)
                - support_type: 支撑类型 (four_corner/perimeter/column)
        """
        self.params = params

        # 提取关键参数
        self.span_x = params.get("span_x", params.get("span", 24000))
        self.span_y = params.get("span_y", 12000)
        self.height = params.get("height", 4000)
        self.segments_x = params.get("segments_x", params.get("segments", 8))
        self.segments_y = params.get("segments_y", 4)
        self.grid_pattern = params.get("grid_pattern", "orthogonal")
        self.support_type = params.get("support_type", "four_corner")

        # 计算节点数
        self.nx = self.segments_x + 1  # x方向节点数
        self.ny = self.segments_y + 1  # y方向节点数
        self.total_nodes_per_layer = self.nx * self.ny

        # 计算节间距离
        self.dx = self.span_x / self.segments_x
        self.dy = self.span_y / self.segments_y

        # 节点和杆件列表
        self.upper_nodes = []  # 上弦节点
        self.lower_nodes = []  # 下弦节点
        self.members = []      # 杆件列表
        self.supports = []     # 支撑约束

    def generate(self) -> Dict[str, Any]:
        """
        生成3D桁架几何

        Returns:
            包含节点、杆件、支撑的字典
        """
        print("\n" + "="*70)
        print("[3D Truss Generator] 生成3D桁架几何")
        print("="*70)
        print(f"跨度: {self.span_x}mm x {self.span_y}mm")
        print(f"高度: {self.height}mm")
        print(f"分段: {self.segments_x} x {self.segments_y}")
        print(f"网格模式: {self.grid_pattern}")
        print(f"支撑类型: {self.support_type}")

        # 1. 生成节点
        self._generate_nodes()

        # 2. 生成杆件
        self._generate_members()

        # 3. 生成支撑
        self._generate_supports()

        # 4. 统计信息
        total_nodes = len(self.upper_nodes) + len(self.lower_nodes)
        total_members = len(self.members)

        print(f"\n[统计]")
        print(f"上弦节点: {len(self.upper_nodes)}个")
        print(f"下弦节点: {len(self.lower_nodes)}个")
        print(f"总节点: {total_nodes}个")
        print(f"总杆件: {total_members}根")
        print(f"支撑约束: {len(self.supports)}个")
        print("="*70 + "\n")

        return {
            "upper_nodes": self.upper_nodes,
            "lower_nodes": self.lower_nodes,
            "all_nodes": self.upper_nodes + self.lower_nodes,
            "members": self.members,
            "supports": self.supports,
            "stats": {
                "total_nodes": total_nodes,
                "upper_nodes_count": len(self.upper_nodes),
                "lower_nodes_count": len(self.lower_nodes),
                "total_members": total_members,
                "support_count": len(self.supports),
                "span_x": self.span_x,
                "span_y": self.span_y,
                "height": self.height,
                "grid_pattern": self.grid_pattern,
                "support_type": self.support_type
            }
        }

    def _generate_nodes(self):
        """
        生成上下弦节点坐标

        坐标系定义:
        - X轴: 沿着span_x方向
        - Y轴: 沿着span_y方向
        - Z轴: 竖向，向上为正
        - 原点: 左下角底部
        """
        print("\n[STEP 1] 生成节点坐标...")

        # 生成上弦节点 (z = height)
        node_id = 1
        for j in range(self.ny):  # y方向
            for i in range(self.nx):  # x方向
                x = i * self.dx
                y = j * self.dy
                z = self.height

                self.upper_nodes.append({
                    "id": node_id,
                    "x": x,
                    "y": y,
                    "z": z,
                    "layer": "upper",
                    "grid_i": i,
                    "grid_j": j
                })
                node_id += 1

        # 生成下弦节点 (z = 0)
        for j in range(self.ny):  # y方向
            for i in range(self.nx):  # x方向
                x = i * self.dx
                y = j * self.dy
                z = 0

                self.lower_nodes.append({
                    "id": node_id,
                    "x": x,
                    "y": y,
                    "z": z,
                    "layer": "lower",
                    "grid_i": i,
                    "grid_j": j
                })
                node_id += 1

        print(f"生成上弦节点: {len(self.upper_nodes)}个")
        print(f"生成下弦节点: {len(self.lower_nodes)}个")

    def _generate_members(self):
        """
        生成杆件连接

        杆件类型:
        1. 上弦杆: 连接上弦节点
        2. 下弦杆: 连接下弦节点
        3. 腹杆: 连接上下弦节点
        """
        print("\n[STEP 2] 生成杆件连接...")

        member_id = 1

        # 1. 生成上弦杆件
        upper_members = self._generate_chord_members("upper", member_id)
        self.members.extend(upper_members)
        member_id += len(upper_members)
        print(f"上弦杆件: {len(upper_members)}根")

        # 2. 生成下弦杆件
        lower_members = self._generate_chord_members("lower", member_id)
        self.members.extend(lower_members)
        member_id += len(lower_members)
        print(f"下弦杆件: {len(lower_members)}根")

        # 3. 生成腹杆
        web_members = self._generate_web_members(member_id)
        self.members.extend(web_members)
        print(f"腹杆: {len(web_members)}根")

    def _generate_chord_members(self, layer: str, start_id: int) -> List[Dict[str, Any]]:
        """
        生成弦杆（上弦或下弦）

        Args:
            layer: "upper" 或 "lower"
            start_id: 起始杆件ID

        Returns:
            弦杆列表
        """
        members = []
        member_id = start_id

        nodes = self.upper_nodes if layer == "upper" else self.lower_nodes

        # 正交网格：生成x方向和y方向的杆件
        if self.grid_pattern == "orthogonal" or self.grid_pattern == "two-way":
            # x方向杆件
            for j in range(self.ny):
                for i in range(self.nx - 1):
                    node1_idx = j * self.nx + i
                    node2_idx = j * self.nx + i + 1

                    node1_global = nodes[node1_idx]["id"]
                    node2_global = nodes[node2_idx]["id"]
                    members.append({
                        "id": member_id,
                        "node1": node1_global,
                        "node2": node2_global,
                        "nodes": (node1_global, node2_global),  # For CAD tool compatibility
                        "type": f"{layer}_chord_x",
                        "length": self.dx
                    })
                    member_id += 1

            # y方向杆件
            for i in range(self.nx):
                for j in range(self.ny - 1):
                    node1_idx = j * self.nx + i
                    node2_idx = (j + 1) * self.nx + i

                    node1_global = nodes[node1_idx]["id"]
                    node2_global = nodes[node2_idx]["id"]
                    members.append({
                        "id": member_id,
                        "node1": node1_global,
                        "node2": node2_global,
                        "nodes": (node1_global, node2_global),  # For CAD tool compatibility
                        "type": f"{layer}_chord_y",
                        "length": self.dy
                    })
                    member_id += 1

        # 斜向网格：增加对角线杆件
        if self.grid_pattern == "diagonal" or self.grid_pattern == "two-way":
            # 对角线杆件
            for j in range(self.ny - 1):
                for i in range(self.nx - 1):
                    node1_idx = j * self.nx + i
                    node2_idx = (j + 1) * self.nx + i + 1
                    diag_length = math.sqrt(self.dx**2 + self.dy**2)

                    node1_global = nodes[node1_idx]["id"]
                    node2_global = nodes[node2_idx]["id"]
                    members.append({
                        "id": member_id,
                        "node1": node1_global,
                        "node2": node2_global,
                        "nodes": (node1_global, node2_global),  # For CAD tool compatibility
                        "type": f"{layer}_chord_diag1",
                        "length": diag_length
                    })
                    member_id += 1

                    # 另一条对角线
                    node1_idx = j * self.nx + i + 1
                    node2_idx = (j + 1) * self.nx + i

                    node1_global = nodes[node1_idx]["id"]
                    node2_global = nodes[node2_idx]["id"]
                    members.append({
                        "id": member_id,
                        "node1": node1_global,
                        "node2": node2_global,
                        "nodes": (node1_global, node2_global),  # For CAD tool compatibility
                        "type": f"{layer}_chord_diag2",
                        "length": diag_length
                    })
                    member_id += 1

        return members

    def _generate_web_members(self, start_id: int) -> List[Dict[str, Any]]:
        """
        生成腹杆（连接上下弦）

        Args:
            start_id: 起始杆件ID

        Returns:
            腹杆列表
        """
        members = []
        member_id = start_id

        # 竖向腹杆：每个网格点上下对应连接
        for j in range(self.ny):
            for i in range(self.nx):
                upper_idx = j * self.nx + i
                lower_idx = j * self.nx + i

                node1_global = self.upper_nodes[upper_idx]["id"]
                node2_global = self.lower_nodes[lower_idx]["id"]
                members.append({
                    "id": member_id,
                    "node1": node1_global,
                    "node2": node2_global,
                    "nodes": (node1_global, node2_global),  # For CAD tool compatibility
                    "type": "web_vertical",
                    "length": self.height
                })
                member_id += 1

        # 斜向腹杆：连接上弦节点到相邻的下弦节点
        # 这里采用简化方案：只在网格内部添加交叉腹杆
        for j in range(self.ny - 1):
            for i in range(self.nx - 1):
                # 上弦左下 -> 下弦右上
                upper_idx = j * self.nx + i
                lower_idx = (j + 1) * self.nx + i + 1
                length = math.sqrt(self.dx**2 + self.dy**2 + self.height**2)

                node1_global = self.upper_nodes[upper_idx]["id"]
                node2_global = self.lower_nodes[lower_idx]["id"]
                members.append({
                    "id": member_id,
                    "node1": node1_global,
                    "node2": node2_global,
                    "nodes": (node1_global, node2_global),  # For CAD tool compatibility
                    "type": "web_diagonal1",
                    "length": length
                })
                member_id += 1

                # 上弦右下 -> 下弦左上
                upper_idx = j * self.nx + i + 1
                lower_idx = (j + 1) * self.nx + i

                node1_global = self.upper_nodes[upper_idx]["id"]
                node2_global = self.lower_nodes[lower_idx]["id"]
                members.append({
                    "id": member_id,
                    "node1": node1_global,
                    "node2": node2_global,
                    "nodes": (node1_global, node2_global),  # For CAD tool compatibility
                    "type": "web_diagonal2",
                    "length": length
                })
                member_id += 1

        return members

    def _generate_supports(self):
        """
        生成支撑约束

        支撑类型:
        - four_corner: 四角支撑（最常用）
        - perimeter: 周边支撑
        - column: 柱支撑（均布）
        """
        print("\n[STEP 3] 生成支撑约束...")

        if self.support_type == "four_corner":
            # 四角支撑：四个角点固定
            corner_indices = [
                0,                          # 左下
                self.nx - 1,                # 右下
                (self.ny - 1) * self.nx,    # 左上
                self.ny * self.nx - 1       # 右上
            ]

            for idx in corner_indices:
                self.supports.append({
                    "node_id": self.lower_nodes[idx]["id"],
                    "ux": 0,  # x方向约束
                    "uy": 0,  # y方向约束
                    "uz": 0,  # z方向约束
                    "rotx": 0,
                    "roty": 0,
                    "rotz": 0,
                    "type": "fixed"
                })

            print(f"四角支撑: 4个支撑点")

        elif self.support_type == "perimeter":
            # 周边支撑：所有边界节点
            for j in range(self.ny):
                for i in range(self.nx):
                    # 判断是否为边界节点
                    if i == 0 or i == self.nx - 1 or j == 0 or j == self.ny - 1:
                        idx = j * self.nx + i
                        self.supports.append({
                            "node_id": self.lower_nodes[idx]["id"],
                            "ux": 0,
                            "uy": 0,
                            "uz": 0,
                            "rotx": 0,
                            "roty": 0,
                            "rotz": 0,
                            "type": "fixed"
                        })

            print(f"周边支撑: {len(self.supports)}个支撑点")

        elif self.support_type == "column":
            # 柱支撑：均布支撑点（间隔2个节间）
            support_interval = 2
            for j in range(0, self.ny, support_interval):
                for i in range(0, self.nx, support_interval):
                    idx = j * self.nx + i
                    self.supports.append({
                        "node_id": self.lower_nodes[idx]["id"],
                        "ux": 0,
                        "uy": 0,
                        "uz": 0,
                        "rotx": 0,
                        "roty": 0,
                        "rotz": 0,
                        "type": "fixed"
                    })

            print(f"柱支撑: {len(self.supports)}个支撑点")

    def get_node_by_grid(self, i: int, j: int, layer: str) -> Dict[str, Any]:
        """
        根据网格坐标获取节点

        Args:
            i: x方向索引 (0 to segments_x)
            j: y方向索引 (0 to segments_y)
            layer: "upper" 或 "lower"

        Returns:
            节点字典
        """
        nodes = self.upper_nodes if layer == "upper" else self.lower_nodes
        idx = j * self.nx + i

        if 0 <= idx < len(nodes):
            return nodes[idx]
        else:
            return None

    def calculate_influence_area(self, i: int, j: int) -> float:
        """
        计算节点的影响面积（用于荷载分配）

        采用影响面积法:
        - 角节点: 1/4 网格面积
        - 边节点: 1/2 网格面积
        - 内部节点: 完整网格面积

        Args:
            i: x方向索引
            j: y方向索引

        Returns:
            影响面积 (mm²)
        """
        grid_area = self.dx * self.dy

        # 判断节点位置
        is_corner = (i == 0 or i == self.segments_x) and (j == 0 or j == self.segments_y)
        is_edge_x = (i == 0 or i == self.segments_x) and (0 < j < self.segments_y)
        is_edge_y = (j == 0 or j == self.segments_y) and (0 < i < self.segments_x)

        if is_corner:
            return grid_area * 0.25
        elif is_edge_x or is_edge_y:
            return grid_area * 0.5
        else:
            return grid_area


# 辅助函数
def generate_3d_truss(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    生成3D桁架几何（便捷函数）

    Args:
        params: 桁架参数字典

    Returns:
        包含节点、杆件、支撑的字典
    """
    generator = SpaceTrussGenerator(params)
    return generator.generate()


if __name__ == "__main__":
    # 测试3D桁架生成器
    print("Testing 3D Truss Generator...")
    print("="*70)

    # 测试参数：24x12米网架
    test_params = {
        "span_x": 24000,
        "span_y": 12000,
        "height": 4000,
        "segments_x": 8,
        "segments_y": 4,
        "grid_pattern": "orthogonal",
        "support_type": "four_corner"
    }

    # 生成3D桁架
    result = generate_3d_truss(test_params)

    # 输出统计信息
    print("\n[Test Result]")
    print(f"Total nodes: {result['stats']['total_nodes']}")
    print(f"Total members: {result['stats']['total_members']}")
    print(f"Support count: {result['stats']['support_count']}")

    # 测试影响面积计算
    print("\n[Influence Area Test]")
    generator = SpaceTrussGenerator(test_params)
    generator._generate_nodes()

    # 角节点
    area_corner = generator.calculate_influence_area(0, 0)
    expected_corner = test_params['span_x']/8 * test_params['span_y']/4 * 0.25
    print(f"Corner node (0,0): {area_corner:.2f} mm^2 (expected: {expected_corner:.2f})")

    # 边节点
    area_edge = generator.calculate_influence_area(4, 0)
    expected_edge = test_params['span_x']/8 * test_params['span_y']/4 * 0.5
    print(f"Edge node (4,0): {area_edge:.2f} mm^2 (expected: {expected_edge:.2f})")

    # 内部节点
    area_interior = generator.calculate_influence_area(4, 2)
    expected_interior = test_params['span_x']/8 * test_params['span_y']/4
    print(f"Interior node (4,2): {area_interior:.2f} mm^2 (expected: {expected_interior:.2f})")

    print("\n[OK] 3D Truss Generator test completed!")
