"""
APDL脚本验证器
功能：在执行Ansys前验证APDL脚本，检测常见建模错误
作者：基于Ansys自动化工具v3.0扩展
创建日期：2025-11-01
"""

import re
import math
import sys
import io

# 注意：不在模块级别修改sys.stdout，避免影响导入此模块的其他程序
# 中文输出问题应在主程序入口处理，或使用局部处理方式


class APDLValidator:
    """APDL脚本验证器 - 检测常见建模错误"""

    def __init__(self, apdl_script_content):
        """
        初始化验证器
        Args:
            apdl_script_content: APDL脚本内容（字符串）
        """
        self.script = apdl_script_content
        self.errors = []
        self.warnings = []
        self.nodes = {}  # {节点号: (x, y, z)}
        self.elements = []  # [(elem_num, node1, node2)]
        self.materials = set()  # 已定义的材料号
        self.element_types = set()  # 已定义的单元类型号
        self.real_constants = set()  # 已定义的实常数号
        self.boundary_conditions = []  # [(node, dof)] - 边界条件列表

    def validate(self):
        """
        执行完整验证
        Returns:
            bool: 验证是否通过（无错误）
        """
        self.errors = []
        self.warnings = []

        # 解析阶段
        self.parse_materials()
        self.parse_element_types()
        self.parse_real_constants()
        self.parse_nodes()
        self.parse_elements()
        self.parse_boundary_conditions()  # 新增：解析边界条件

        # 验证阶段
        self.check_element_connectivity()
        self.check_zero_length_elements()
        self.check_coincident_nodes()
        self.check_duplicate_elements()
        self.check_isolated_nodes()
        self.check_element_definitions()
        self.check_boundary_conditions()  # 新增：验证边界条件

        return len(self.errors) == 0

    def parse_materials(self):
        """解析材料定义"""
        # 匹配 MP,EX,材料号,... 或 MPTEMP,... 等
        for line in self.script.split('\n'):
            stripped = line.strip().upper()
            # MP命令格式: MP,属性,材料号,值
            match = re.match(r'MP,\w+,(\d+)', stripped)
            if match:
                mat_num = int(match.group(1))
                self.materials.add(mat_num)

    def parse_element_types(self):
        """解析单元类型定义"""
        # 匹配 ET,类型号,单元名称
        for line in self.script.split('\n'):
            stripped = line.strip().upper()
            match = re.match(r'ET,(\d+),', stripped)
            if match:
                et_num = int(match.group(1))
                self.element_types.add(et_num)

    def parse_real_constants(self):
        """解析实常数定义"""
        # 匹配 R,实常数号,值...
        for line in self.script.split('\n'):
            stripped = line.strip().upper()
            match = re.match(r'R,(\d+),', stripped)
            if match:
                real_num = int(match.group(1))
                self.real_constants.add(real_num)

    def parse_nodes(self):
        """解析节点定义"""
        for line in self.script.split('\n'):
            stripped = line.strip()
            # 跳过注释行
            if stripped.startswith('!'):
                continue

            # 移除行内注释
            if '!' in stripped:
                stripped = stripped.split('!')[0].strip()

            # 匹配 N,节点号,X,Y,Z
            match = re.match(r'^N,(\d+),([\d\.\-eE]+),([\d\.\-eE]+),([\d\.\-eE]+)',
                           stripped, re.IGNORECASE)
            if match:
                try:
                    node_num = int(match.group(1))
                    x = float(match.group(2))
                    y = float(match.group(3))
                    z = float(match.group(4))

                    # 检查重复定义
                    if node_num in self.nodes:
                        self.warnings.append({
                            'type': 'DUPLICATE_NODE_DEFINITION',
                            'severity': 'WARNING',
                            'node': node_num,
                            'message': f'节点 {node_num} 被重复定义',
                            'suggestion': '后定义的坐标会覆盖前面的定义，请检查是否为设计意图'
                        })

                    self.nodes[node_num] = (x, y, z)
                except ValueError as e:
                    self.errors.append({
                        'type': 'INVALID_NODE_COORDINATES',
                        'severity': 'ERROR',
                        'line': line,
                        'message': f'节点坐标解析失败: {line}',
                        'suggestion': f'请检查坐标值格式是否正确: {str(e)}'
                    })

    def parse_elements(self):
        """解析单元定义"""
        elem_count = 0
        for line in self.script.split('\n'):
            stripped = line.strip()
            # 跳过注释行
            if stripped.startswith('!'):
                continue

            # 移除行内注释
            if '!' in stripped:
                stripped = stripped.split('!')[0].strip()

            # 匹配 E,节点1,节点2 (桁架单元是2节点)
            match = re.match(r'^E,(\d+),(\d+)(?:,|$)', stripped, re.IGNORECASE)
            if match:
                elem_count += 1
                try:
                    node1 = int(match.group(1))
                    node2 = int(match.group(2))
                    self.elements.append((elem_count, node1, node2))
                except ValueError:
                    self.errors.append({
                        'type': 'INVALID_ELEMENT_DEFINITION',
                        'severity': 'ERROR',
                        'line': line,
                        'message': f'单元定义解析失败: {line}',
                        'suggestion': '请检查节点编号格式是否正确'
                    })

    def check_element_connectivity(self):
        """检查单元连接的节点是否存在"""
        for elem_num, node1, node2 in self.elements:
            if node1 not in self.nodes:
                self.errors.append({
                    'type': 'UNDEFINED_NODE',
                    'severity': 'ERROR',
                    'element': elem_num,
                    'node': node1,
                    'message': f'[X] 单元 {elem_num} 引用了未定义的节点 {node1}',
                    'suggestion': f'请检查节点定义，确保在创建单元前已通过 N,{node1},X,Y,Z 命令创建此节点',
                    'fix_hint': '这通常是节点编号逻辑错误，请检查桁架生成算法'
                })

            if node2 not in self.nodes:
                self.errors.append({
                    'type': 'UNDEFINED_NODE',
                    'severity': 'ERROR',
                    'element': elem_num,
                    'node': node2,
                    'message': f'[X] 单元 {elem_num} 引用了未定义的节点 {node2}',
                    'suggestion': f'请检查节点定义，确保在创建单元前已通过 N,{node2},X,Y,Z 命令创建此节点',
                    'fix_hint': '这通常是节点编号逻辑错误，请检查桁架生成算法'
                })

    def check_zero_length_elements(self):
        """检查零长度单元"""
        for elem_num, node1, node2 in self.elements:
            if node1 in self.nodes and node2 in self.nodes:
                x1, y1, z1 = self.nodes[node1]
                x2, y2, z2 = self.nodes[node2]
                length = math.sqrt((x2-x1)**2 + (y2-y1)**2 + (z2-z1)**2)

                if length < 0.001:  # 小于0.001mm视为零长度
                    self.errors.append({
                        'type': 'ZERO_LENGTH_ELEMENT',
                        'severity': 'ERROR',
                        'element': elem_num,
                        'nodes': [node1, node2],
                        'message': f'[X] 单元 {elem_num} 长度为零 (节点 {node1} 到 {node2})',
                        'suggestion': '零长度单元会导致求解失败，请检查节点坐标',
                        'fix_hint': f'节点{node1}坐标: ({x1:.3f}, {y1:.3f}, {z1:.3f}), 节点{node2}坐标: ({x2:.3f}, {y2:.3f}, {z2:.3f})'
                    })

    def check_coincident_nodes(self):
        """检查重合节点"""
        node_list = list(self.nodes.items())
        tolerance = 0.001  # 容差 0.001mm

        for i, (num1, (x1, y1, z1)) in enumerate(node_list):
            for num2, (x2, y2, z2) in node_list[i+1:]:
                dist = math.sqrt((x2-x1)**2 + (y2-y1)**2 + (z2-z1)**2)
                if dist < tolerance:
                    self.warnings.append({
                        'type': 'COINCIDENT_NODES',
                        'severity': 'WARNING',
                        'nodes': [num1, num2],
                        'distance': dist,
                        'message': f'[!] 节点 {num1} 和节点 {num2} 位置重合（距离: {dist:.6f} mm）',
                        'suggestion': '重合节点可能导致奇异矩阵或单元退化，建议合并这两个节点',
                        'fix_hint': f'节点{num1}: ({x1:.3f}, {y1:.3f}, {z1:.3f}), 节点{num2}: ({x2:.3f}, {y2:.3f}, {z2:.3f})'
                    })

    def check_duplicate_elements(self):
        """检查重复单元（相同节点对）"""
        element_pairs = {}
        for elem_num, node1, node2 in self.elements:
            # 标准化节点对（小号在前）
            pair = tuple(sorted([node1, node2]))

            if pair in element_pairs:
                self.warnings.append({
                    'type': 'DUPLICATE_ELEMENT',
                    'severity': 'WARNING',
                    'elements': [element_pairs[pair], elem_num],
                    'nodes': list(pair),
                    'message': f'[!] 单元 {elem_num} 与单元 {element_pairs[pair]} 连接相同的节点对 ({pair[0]}-{pair[1]})',
                    'suggestion': '重复单元会导致刚度重复计算，建议删除其中一个',
                    'fix_hint': '这可能是单元生成逻辑错误'
                })
            else:
                element_pairs[pair] = elem_num

    def check_isolated_nodes(self):
        """检查孤立节点（未被任何单元使用）"""
        used_nodes = set()
        for elem_num, node1, node2 in self.elements:
            used_nodes.add(node1)
            used_nodes.add(node2)

        isolated = set(self.nodes.keys()) - used_nodes

        if isolated:
            self.warnings.append({
                'type': 'ISOLATED_NODES',
                'severity': 'WARNING',
                'nodes': sorted(list(isolated)),
                'message': f'[!] 发现 {len(isolated)} 个孤立节点（未被任何单元使用）',
                'suggestion': '孤立节点不参与结构分析，可能是建模遗漏或错误',
                'fix_hint': f'孤立节点编号: {sorted(list(isolated))}'
            })

    def parse_boundary_conditions(self):
        """解析边界条件 (D命令)"""
        for line in self.script.split('\n'):
            stripped = line.strip()
            # 跳过注释行
            if stripped.startswith('!'):
                continue

            # 移除行内注释
            if '!' in stripped:
                stripped = stripped.split('!')[0].strip()

            # 匹配 D,节点号,自由度,值 或 D,ALL,自由度,值
            match = re.match(r'^D,(\w+),(\w+),', stripped, re.IGNORECASE)
            if match:
                node = match.group(1)
                dof = match.group(2).upper()

                # 处理 ALL 关键字
                if node.upper() == 'ALL':
                    self.boundary_conditions.append(('ALL', dof))
                else:
                    try:
                        node_num = int(node)
                        self.boundary_conditions.append((node_num, dof))
                    except ValueError:
                        pass  # 忽略无效的节点号

    def check_boundary_conditions(self):
        """验证边界条件"""
        if not self.boundary_conditions:
            self.warnings.append({
                'type': 'NO_BOUNDARY_CONDITIONS',
                'severity': 'WARNING',
                'message': '[!] 未定义任何边界条件',
                'suggestion': '桁架结构需要边界条件防止刚体运动，请使用 D 命令定义约束',
                'fix_hint': '典型约束：D,1,ALL,0（固定支座）, D,2,UY,0（滚动支座）'
            })
            return

        # 检查边界条件引用的节点是否存在
        for node, dof in self.boundary_conditions:
            if node != 'ALL' and node not in self.nodes:
                self.errors.append({
                    'type': 'BC_UNDEFINED_NODE',
                    'severity': 'ERROR',
                    'node': node,
                    'dof': dof,
                    'message': f'[X] 边界条件引用了未定义的节点 {node}',
                    'suggestion': f'请确保节点 {node} 已通过 N 命令定义',
                    'fix_hint': '这可能是节点编号错误或节点定义遗漏'
                })

        # 统计约束的自由度数量
        constrained_dofs = set()
        constrained_nodes = set()

        for node, dof in self.boundary_conditions:
            if node == 'ALL':
                constrained_dofs.add(dof)
            else:
                constrained_nodes.add(node)
                if dof == 'ALL':
                    constrained_dofs.update(['UX', 'UY', 'UZ'])
                else:
                    constrained_dofs.add(dof)

        # 检查是否有足够的约束（至少2个节点有约束）
        if len(constrained_nodes) < 2 and ('ALL', 'UZ') not in self.boundary_conditions:
            self.warnings.append({
                'type': 'INSUFFICIENT_CONSTRAINTS',
                'severity': 'WARNING',
                'message': f'[!] 约束可能不足（仅 {len(constrained_nodes)} 个节点有约束）',
                'suggestion': '平面桁架至少需要约束2个节点防止刚体运动',
                'fix_hint': '典型约束：左端全约束(D,1,ALL,0) + 右端Y向约束(D,2,UY,0)'
            })

        # 检查平面问题是否约束了Z向
        if 'UZ' not in constrained_dofs and ('ALL', 'UZ') not in self.boundary_conditions:
            self.warnings.append({
                'type': 'NO_Z_CONSTRAINT',
                'severity': 'WARNING',
                'message': '[!] 平面问题未约束Z方向',
                'suggestion': '对于平面桁架问题，建议约束所有节点的Z向自由度',
                'fix_hint': '添加命令: D,ALL,UZ,0'
            })

    def check_element_definitions(self):
        """检查单元定义的完整性"""
        # 检查是否定义了材料
        if not self.materials:
            self.errors.append({
                'type': 'NO_MATERIAL_DEFINED',
                'severity': 'ERROR',
                'message': '[X] 未定义材料属性',
                'suggestion': '请使用 MP 命令定义材料属性（如 MP,EX,1,200000）',
                'fix_hint': '至少需要定义弹性模量（EX）'
            })

        # 检查是否定义了单元类型
        if not self.element_types:
            self.errors.append({
                'type': 'NO_ELEMENT_TYPE_DEFINED',
                'severity': 'ERROR',
                'message': '[X] 未定义单元类型',
                'suggestion': '请使用 ET 命令定义单元类型（如 ET,1,LINK180）',
                'fix_hint': '桁架分析通常使用 LINK180 单元'
            })

        # 检查是否定义了实常数
        if not self.real_constants:
            self.warnings.append({
                'type': 'NO_REAL_CONSTANT_DEFINED',
                'severity': 'WARNING',
                'message': '[!] 未定义实常数（截面积）',
                'suggestion': '桁架单元需要定义截面积，请使用 R 命令（如 R,1,400）',
                'fix_hint': '未定义实常数可能导致使用默认值或求解失败'
            })

        # 检查是否创建了单元
        if not self.elements:
            self.errors.append({
                'type': 'NO_ELEMENTS_DEFINED',
                'severity': 'ERROR',
                'message': '[X] 未创建任何单元',
                'suggestion': '请使用 E 命令创建单元',
                'fix_hint': '没有单元则无法进行结构分析'
            })

        # 检查是否创建了节点
        if not self.nodes:
            self.errors.append({
                'type': 'NO_NODES_DEFINED',
                'severity': 'ERROR',
                'message': '[X] 未创建任何节点',
                'suggestion': '请使用 N 命令创建节点',
                'fix_hint': '没有节点则无法创建单元'
            })

    def get_validation_report(self):
        """
        生成验证报告
        Returns:
            str: 格式化的验证报告
        """
        report_lines = []

        # 报告头
        report_lines.append("=" * 70)
        report_lines.append("APDL脚本验证报告")
        report_lines.append("=" * 70)
        report_lines.append("")

        # 统计信息
        report_lines.append("[脚本统计]")
        report_lines.append(f"  * 节点数量: {len(self.nodes)}")
        report_lines.append(f"  * 单元数量: {len(self.elements)}")
        report_lines.append(f"  * 材料定义: {len(self.materials)}")
        report_lines.append(f"  * 单元类型: {len(self.element_types)}")
        report_lines.append("")

        # 错误信息
        if self.errors:
            report_lines.append(f"[X] 发现 {len(self.errors)} 个错误:")
            report_lines.append("-" * 70)
            for i, error in enumerate(self.errors, 1):
                report_lines.append(f"\n错误 {i}: {error['message']}")
                report_lines.append(f"  建议: {error['suggestion']}")
                if 'fix_hint' in error:
                    report_lines.append(f"  提示: {error['fix_hint']}")
            report_lines.append("")
        else:
            report_lines.append("[OK] 未发现错误")
            report_lines.append("")

        # 警告信息
        if self.warnings:
            report_lines.append(f"[!] 发现 {len(self.warnings)} 个警告:")
            report_lines.append("-" * 70)
            for i, warning in enumerate(self.warnings, 1):
                report_lines.append(f"\n警告 {i}: {warning['message']}")
                report_lines.append(f"  建议: {warning['suggestion']}")
                if 'fix_hint' in warning:
                    report_lines.append(f"  提示: {warning['fix_hint']}")
            report_lines.append("")
        else:
            report_lines.append("[OK] 未发现警告")
            report_lines.append("")

        # 验证结果
        report_lines.append("=" * 70)
        if len(self.errors) == 0:
            report_lines.append("[OK] 验证通过！脚本可以执行")
        else:
            report_lines.append("[X] 验证失败！请修复上述错误后再执行")
        report_lines.append("=" * 70)

        return "\n".join(report_lines)

    def get_error_summary(self):
        """
        获取简短的错误摘要
        Returns:
            str: 错误摘要
        """
        if not self.errors:
            return "[OK] 验证通过"

        summary = [f"发现 {len(self.errors)} 个错误:"]
        for error in self.errors[:3]:  # 只显示前3个
            summary.append(f"  * {error['message']}")

        if len(self.errors) > 3:
            summary.append(f"  ... 还有 {len(self.errors) - 3} 个错误")

        return "\n".join(summary)


def validate_apdl_file(apdl_file_path):
    """
    验证APDL文件的便捷函数
    Args:
        apdl_file_path: APDL文件路径
    Returns:
        tuple: (是否通过, 验证器对象)
    """
    try:
        with open(apdl_file_path, 'r', encoding='utf-8') as f:
            script_content = f.read()

        validator = APDLValidator(script_content)
        is_valid = validator.validate()

        return is_valid, validator

    except Exception as e:
        print(f"❌ 读取APDL文件失败: {str(e)}")
        return False, None


# 测试代码
if __name__ == "__main__":
    import sys

    print("APDL脚本验证器 - 测试模式")
    print("=" * 70)

    if len(sys.argv) > 1:
        # 从命令行参数读取文件
        apdl_file = sys.argv[1]
        print(f"正在验证文件: {apdl_file}\n")

        is_valid, validator = validate_apdl_file(apdl_file)

        if validator:
            print(validator.get_validation_report())
    else:
        # 测试示例
        print("\n使用方法:")
        print("  python apdl_validator.py <APDL脚本文件.txt>")
        print("\n示例:")
        print("  python apdl_validator.py truss_roof.txt")
