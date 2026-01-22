"""
Ansys桁架结构自动建模工具
支持多种桁架类型的静态结构分析
"""

import os
import sys
import io

# 注意：不在模块级别修改sys.stdout，避免影响导入此模块的其他程序
# 中文输出问题应在主程序入口处理


class AnsysTrussBuilder:
    """Ansys桁架模型构建器"""

    def __init__(self):
        self.parameters = {}
        self.nodes = []
        self.elements = []
        self.boundary_conditions = []  # 存储自定义边界条件

    def get_user_requirements(self):
        """获取用户需求"""
        print("=" * 60)
        print("欢迎使用Ansys桁架结构自动建模工具")
        print("=" * 60)
        print("\n请选择桁架类型：")
        print("1. 简单三角形桁架 (Simple Triangle Truss)")
        print("2. 平面桁架 (Plane Truss)")
        print("3. 桥式桁架 (Bridge Truss - Warren)")
        print("4. 屋顶桁架 (Roof Truss)")
        print("5. 自定义桁架 (Custom Truss)")

        choice = input("\n请输入选项 (1-5): ").strip()

        truss_types = {
            '1': 'simple',
            '2': 'plane',
            '3': 'bridge',
            '4': 'roof',
            '5': 'custom'
        }

        self.parameters['truss_type'] = truss_types.get(choice)

        if not self.parameters['truss_type']:
            print("无效的选择！")
            return False

        print(f"\n已选择: {self.parameters['truss_type']}")

        # 获取桁架参数
        if self.parameters['truss_type'] == 'simple':
            self.get_simple_truss_params()
        elif self.parameters['truss_type'] == 'plane':
            self.get_plane_truss_params()
        elif self.parameters['truss_type'] == 'bridge':
            self.get_bridge_truss_params()
        elif self.parameters['truss_type'] == 'roof':
            self.get_roof_truss_params()
        elif self.parameters['truss_type'] == 'custom':
            self.get_custom_truss_params()

        # 获取材料和杆件参数
        self.get_material_and_section_params()

        # 获取载荷和边界条件
        self.get_loads_and_bc()

        return True

    def get_simple_truss_params(self):
        """简单三角形桁架参数"""
        print("\n" + "=" * 60)
        print("简单三角形桁架参数")
        print("=" * 60)
        self.parameters['span'] = float(input("跨度 (mm, 默认2000): ") or 2000)
        self.parameters['height'] = float(input("高度 (mm, 默认1000): ") or 1000)

    def get_plane_truss_params(self):
        """平面桁架参数"""
        print("\n" + "=" * 60)
        print("平面桁架参数")
        print("=" * 60)
        self.parameters['num_bays'] = int(input("节间数 (默认6): ") or 6)
        self.parameters['bay_width'] = float(input("每节宽度 (mm, 默认500): ") or 500)
        self.parameters['height'] = float(input("桁架高度 (mm, 默认800): ") or 800)

    def get_bridge_truss_params(self):
        """桥式桁架参数"""
        print("\n" + "=" * 60)
        print("桥式桁架参数 (Warren桁架)")
        print("=" * 60)
        self.parameters['num_panels'] = int(input("面板数量 (默认8, 必须为偶数): ") or 8)
        if self.parameters['num_panels'] % 2 != 0:
            self.parameters['num_panels'] += 1
            print(f"调整为偶数: {self.parameters['num_panels']}")
        self.parameters['panel_width'] = float(input("面板宽度 (mm, 默认600): ") or 600)
        self.parameters['height'] = float(input("桁架高度 (mm, 默认1200): ") or 1200)

    def get_roof_truss_params(self):
        """屋顶桁架参数"""
        print("\n" + "=" * 60)
        print("屋顶桁架参数")
        print("=" * 60)
        self.parameters['span'] = float(input("跨度 (mm, 默认6000): ") or 6000)
        self.parameters['rise'] = float(input("升高/屋脊高度 (mm, 默认2000): ") or 2000)
        self.parameters['num_segments'] = int(input("每侧段数 (默认4): ") or 4)

    def get_custom_truss_params(self):
        """自定义桁架参数"""
        print("\n" + "=" * 60)
        print("自定义桁架参数")
        print("=" * 60)
        print("您将手动输入节点坐标和单元连接")
        self.parameters['num_nodes'] = int(input("节点总数: "))
        self.parameters['num_elements'] = int(input("单元总数: "))

    def get_material_and_section_params(self):
        """获取材料和截面参数"""
        print("\n" + "=" * 60)
        print("材料和截面参数")
        print("=" * 60)

        print("\n材料选择:")
        print("1. 钢材 (Steel) - E=200GPa")
        print("2. 铝合金 (Aluminum) - E=69GPa")
        print("3. 自定义材料")

        mat_choice = input("请选择材料 (1-3, 默认1): ").strip() or '1'

        if mat_choice == '1':
            self.parameters['material'] = 'steel'
            self.parameters['E'] = 200000  # MPa
            self.parameters['v'] = 0.3
            self.parameters['density'] = 7850  # kg/m³
        elif mat_choice == '2':
            self.parameters['material'] = 'aluminum'
            self.parameters['E'] = 69000  # MPa
            self.parameters['v'] = 0.33
            self.parameters['density'] = 2700  # kg/m³
        else:
            self.parameters['material'] = 'custom'
            self.parameters['E'] = float(input("弹性模量 E (MPa): "))
            self.parameters['v'] = float(input("泊松比 (0-0.5): "))
            self.parameters['density'] = float(input("密度 (kg/m³): "))

        print("\n截面参数:")
        print("1. 圆形截面")
        print("2. 矩形截面")
        print("3. 直接输入截面积")

        section_choice = input("请选择 (1-3, 默认3): ").strip() or '3'

        if section_choice == '1':
            diameter = float(input("直径 (mm, 默认20): ") or 20)
            self.parameters['area'] = 3.14159 * (diameter/2) ** 2
            print(f"计算得截面积: {self.parameters['area']:.2f} mm²")
        elif section_choice == '2':
            width = float(input("宽度 (mm, 默认20): ") or 20)
            height = float(input("高度 (mm, 默认20): ") or 20)
            self.parameters['area'] = width * height
            print(f"计算得截面积: {self.parameters['area']:.2f} mm²")
        else:
            self.parameters['area'] = float(input("截面积 (mm², 默认400): ") or 400)

    def get_loads_and_bc(self):
        """获取载荷和边界条件"""
        print("\n" + "=" * 60)
        print("载荷和边界条件")
        print("=" * 60)

        if self.parameters['truss_type'] != 'custom':
            self.parameters['load_magnitude'] = float(input("集中载荷大小 (N, 默认10000): ") or 10000)

            # 边界条件设置
            print("\n" + "=" * 60)
            print("边界条件设置")
            print("=" * 60)
            print("\n选择边界条件设置方式:")
            print("1. 使用默认边界条件 (推荐)")
            print("   - 左端: 固定支座 (UX=UY=UZ=0)")
            print("   - 右端: 滚动支座 (UY=UZ=0, X向可移动)")
            print("   - 所有节点: Z向约束 (平面问题)")
            print("2. 自定义边界条件 (高级)")

            bc_choice = input("\n请选择 (1-2, 默认1): ").strip() or '1'

            if bc_choice == '2':
                self.get_custom_boundary_conditions()
            else:
                self.parameters['use_default_bc'] = True
                print("\n✓ 使用默认边界条件")
        else:
            self.parameters['load_magnitude'] = float(input("默认载荷大小 (N): "))
            print("边界条件将在生成脚本中手动设置")
            self.parameters['use_default_bc'] = True

    def get_custom_boundary_conditions(self):
        """获取自定义边界条件(简化版)"""
        print("\n" + "-" * 60)
        print("自定义边界条件")
        print("-" * 60)
        print("\n说明:")
        print("  - 只需设置左端和右端的约束类型")
        print("  - 自动对所有节点添加Z向约束(平面问题)")
        print()

        self.parameters['use_default_bc'] = False

        # 左端约束
        print("=" * 60)
        print("【左端约束】")
        print("=" * 60)
        print("选择左端支座类型:")
        print("  1. 固定支座 (UX=UY=UZ=0, 完全固定)")
        print("  2. 铰支座 (UX=UY=0, Z向随平面约束)")
        print("  3. 滚动支座-X向 (UY=0, X向可移动)")
        print("  4. 滚动支座-Y向 (UX=0, Y向可移动)")
        print("  5. 仅X向约束 (UX=0)")
        print("  6. 仅Y向约束 (UY=0)")

        left_choice = input("\n请选择左端支座类型 (1-6, 默认1-固定支座): ").strip() or '1'

        # 右端约束
        print("\n" + "=" * 60)
        print("【右端约束】")
        print("=" * 60)
        print("选择右端支座类型:")
        print("  1. 固定支座 (UX=UY=UZ=0, 完全固定)")
        print("  2. 铰支座 (UX=UY=0, Z向随平面约束)")
        print("  3. 滚动支座-X向 (UY=0, X向可移动) ⭐常用")
        print("  4. 滚动支座-Y向 (UX=0, Y向可移动)")
        print("  5. 仅X向约束 (UX=0)")
        print("  6. 仅Y向约束 (UY=0)")

        right_choice = input("\n请选择右端支座类型 (1-6, 默认3-滚动支座): ").strip() or '3'

        # 保存选择
        self.parameters['left_support_type'] = left_choice
        self.parameters['right_support_type'] = right_choice

        # 显示设置结果
        support_names = {
            '1': '固定支座',
            '2': '铰支座',
            '3': '滚动支座-X向',
            '4': '滚动支座-Y向',
            '5': '仅X向约束',
            '6': '仅Y向约束'
        }

        print("\n✓ 边界条件设置完成!")
        print(f"  左端: {support_names.get(left_choice, '固定支座')}")
        print(f"  右端: {support_names.get(right_choice, '滚动支座-X向')}")
        print(f"  平面约束: 所有节点Z向约束(UZ=0)")

    def generate_boundary_condition_script(self, left_node=1, right_node=2):
        """
        生成边界条件APDL脚本(简化版)
        Args:
            left_node: 左端节点编号
            right_node: 右端节点编号
        Returns:
            list: 边界条件脚本行
        """
        script = []

        if self.parameters.get('use_default_bc', True):
            # 使用默认边界条件
            script.extend([
                "! 施加边界条件 (默认)",
                f"D,{left_node},ALL,0      ! 左端: 固定支座 (全约束)",
                f"D,{right_node},UY,0       ! 右端: 滚动支座 Y方向",
                f"D,{right_node},UZ,0       ! 右端: 滚动支座 Z方向",
                "D,ALL,UZ,0     ! 所有节点Z方向约束(平面问题)",
                ""
            ])
        else:
            # 使用自定义边界条件
            script.append("! 施加边界条件 (自定义)")

            left_type = self.parameters.get('left_support_type', '1')
            right_type = self.parameters.get('right_support_type', '3')

            support_names = {
                '1': '固定支座',
                '2': '铰支座',
                '3': '滚动支座-X向',
                '4': '滚动支座-Y向',
                '5': 'X向约束',
                '6': 'Y向约束'
            }

            # 左端约束
            script.append(f"! 左端: {support_names.get(left_type, '固定支座')}")
            if left_type == '1':  # 固定支座
                script.append(f"D,{left_node},ALL,0")
            elif left_type == '2':  # 铰支座
                script.append(f"D,{left_node},UX,0")
                script.append(f"D,{left_node},UY,0")
            elif left_type == '3':  # 滚动支座-X向
                script.append(f"D,{left_node},UY,0")
            elif left_type == '4':  # 滚动支座-Y向
                script.append(f"D,{left_node},UX,0")
            elif left_type == '5':  # 仅X向
                script.append(f"D,{left_node},UX,0")
            elif left_type == '6':  # 仅Y向
                script.append(f"D,{left_node},UY,0")

            script.append("")

            # 右端约束
            script.append(f"! 右端: {support_names.get(right_type, '滚动支座-X向')}")
            if right_type == '1':  # 固定支座
                script.append(f"D,{right_node},ALL,0")
            elif right_type == '2':  # 铰支座
                script.append(f"D,{right_node},UX,0")
                script.append(f"D,{right_node},UY,0")
            elif right_type == '3':  # 滚动支座-X向
                script.append(f"D,{right_node},UY,0")
            elif right_type == '4':  # 滚动支座-Y向
                script.append(f"D,{right_node},UX,0")
            elif right_type == '5':  # 仅X向
                script.append(f"D,{right_node},UX,0")
            elif right_type == '6':  # 仅Y向
                script.append(f"D,{right_node},UY,0")

            script.append("")

            # 平面约束 (所有节点Z向)
            script.append("! 平面约束")
            script.append("D,ALL,UZ,0     ! 所有节点Z方向约束")
            script.append("")

        return script

    def generate_apdl_script(self):
        """生成APDL脚本"""
        script = [
            "/PREP7  ! 进入前处理器",
            "! ============================================================",
            f"! Ansys桁架结构静态分析 - {self.parameters['truss_type']}",
            "! ============================================================",
            ""
        ]

        # 定义材料属性
        script.extend([
            "! 定义材料属性",
            f"MP,EX,1,{self.parameters['E']}  ! 弹性模量 (MPa)",
            f"MP,PRXY,1,{self.parameters['v']}  ! 泊松比",
            f"MP,DENS,1,{self.parameters['density']}  ! 密度 (kg/m³)",
            ""
        ])

        # 定义单元类型
        script.extend([
            "! 定义单元类型 - LINK180 (3D桁架单元)",
            "ET,1,LINK180",
            f"R,1,{self.parameters['area']}  ! 实常数: 截面积 (mm²)",
            "KEYOPT,1,3,0  ! 桁架模式 (仅承受轴向力)",
            ""
        ])

        # 根据桁架类型创建节点和单元
        if self.parameters['truss_type'] == 'simple':
            script.extend(self.create_simple_truss())
        elif self.parameters['truss_type'] == 'plane':
            script.extend(self.create_plane_truss())
        elif self.parameters['truss_type'] == 'bridge':
            script.extend(self.create_bridge_truss())
        elif self.parameters['truss_type'] == 'roof':
            script.extend(self.create_roof_truss())
        elif self.parameters['truss_type'] == 'custom':
            script.extend(self.create_custom_truss())

        # 求解设置
        script.extend([
            "",
            "! ============================================================",
            "! 求解设置",
            "! ============================================================",
            "FINISH",
            "/SOLUTION",
            "ANTYPE,STATIC  ! 静态分析",
            "SOLVE",
            "FINISH",
            ""
        ])

        # 后处理
        script.extend([
            "! ============================================================",
            "! 后处理",
            "! ============================================================",
            "/POST1",
            "SET,LAST  ! 读取最后一个载荷步",
            "",
            "! 绘制变形图",
            "PLDISP,1  ! 绘制变形后的结构",
            "",
            "! 提取单元应力",
            "ETABLE,AXIAL_S,LS,1  ! 轴向应力",
            "ETABLE,AXIAL_F,SMISC,1  ! 轴向力",
            "",
            "! 列出单元应力",
            "PRETAB,AXIAL_S,AXIAL_F",
            "",
            "! 绘制轴向应力",
            "PLLS,AXIAL_S,AXIAL_S,1,0",
            "",
            "! 列出节点位移",
            "PRNSOL,U,COMP",
            "",
            "! 列出支反力",
            "PRRSOL,F",
            "",
            "FINISH",
            ""
        ])

        # 添加注释说明
        script.extend([
            "! ============================================================",
            "! 使用说明:",
            "! 1. 在APDL中执行: /INPUT,<脚本文件名>",
            "! 2. 或使用 File > Read Input From... 导入此文件",
            "! 3. 结果保存在数据库中，可用GUI查看",
            "! ============================================================",
        ])

        return "\n".join(script)

    def create_simple_truss(self):
        """创建简单三角形桁架"""
        span = self.parameters['span']
        height = self.parameters['height']
        load = self.parameters['load_magnitude']

        script = [
            "! ============================================================",
            "! 创建简单三角形桁架",
            "! ============================================================",
            "! 创建节点",
            f"N,1,0,0,0              ! 左支座",
            f"N,2,{span},0,0         ! 右支座",
            f"N,3,{span/2},{height},0  ! 顶点",
            ""
        ]

        # 创建单元
        script.extend([
            "! 创建桁架单元",
            "TYPE,1",
            "REAL,1",
            "MAT,1",
            "E,1,3  ! 左斜杆",
            "E,2,3  ! 右斜杆",
            "E,1,2  ! 底杆",
            ""
        ])

        # 边界条件
        script.extend(self.generate_boundary_condition_script(left_node=1, right_node=2))

        # 施加载荷
        script.extend([
            "! 施加载荷",
            f"F,3,FY,{-load}  ! 顶点施加向下的力 (N)",
            ""
        ])

        return script

    def create_plane_truss(self):
        """创建平面桁架"""
        num_bays = self.parameters['num_bays']
        bay_width = self.parameters['bay_width']
        height = self.parameters['height']
        load = self.parameters['load_magnitude']

        script = [
            "! ============================================================",
            f"! 创建平面桁架 ({num_bays}节间)",
            "! ============================================================",
            "! 创建下弦节点",
        ]

        # 下弦节点
        for i in range(num_bays + 1):
            x = i * bay_width
            script.append(f"N,{i+1},{x},0,0")

        script.append("\n! 创建上弦节点")
        # 上弦节点
        for i in range(num_bays + 1):
            x = i * bay_width
            node_num = num_bays + 2 + i
            script.append(f"N,{node_num},{x},{height},0")

        script.append("")

        # 创建单元
        script.extend([
            "! 创建桁架单元",
            "TYPE,1",
            "REAL,1",
            "MAT,1",
            ""
        ])

        # 下弦杆
        script.append("! 下弦杆")
        for i in range(num_bays):
            script.append(f"E,{i+1},{i+2}")

        # 上弦杆
        script.append("\n! 上弦杆")
        for i in range(num_bays):
            node1 = num_bays + 2 + i
            node2 = num_bays + 3 + i
            script.append(f"E,{node1},{node2}")

        # 竖杆
        script.append("\n! 竖杆")
        for i in range(num_bays + 1):
            node1 = i + 1
            node2 = num_bays + 2 + i
            script.append(f"E,{node1},{node2}")

        # 斜杆
        script.append("\n! 斜腹杆")
        for i in range(num_bays):
            node1 = i + 1
            node2 = num_bays + 3 + i
            script.append(f"E,{node1},{node2}")

        script.append("")

        # 边界条件
        script.extend(self.generate_boundary_condition_script(left_node=1, right_node=num_bays+1))

        # 施加载荷 - 在上弦节点
        script.append("! 施加载荷 (在上弦节点)")
        for i in range(1, num_bays):
            node_num = num_bays + 2 + i
            script.append(f"F,{node_num},FY,{-load}")

        script.append("")

        return script

    def create_bridge_truss(self):
        """创建桥式Warren桁架"""
        num_panels = self.parameters['num_panels']
        panel_width = self.parameters['panel_width']
        height = self.parameters['height']
        load = self.parameters['load_magnitude']

        script = [
            "! ============================================================",
            f"! 创建桥式Warren桁架 ({num_panels}面板)",
            "! ============================================================",
            "! 创建下弦节点",
        ]

        # 下弦节点
        for i in range(num_panels + 1):
            x = i * panel_width
            script.append(f"N,{i+1},{x},0,0")

        script.append("\n! 创建上弦节点")
        # 上弦节点
        for i in range(num_panels + 1):
            x = i * panel_width
            node_num = num_panels + 2 + i
            script.append(f"N,{node_num},{x},{height},0")

        script.append("")

        # 创建单元
        script.extend([
            "! 创建桁架单元",
            "TYPE,1",
            "REAL,1",
            "MAT,1",
            ""
        ])

        # 下弦杆
        script.append("! 下弦杆")
        for i in range(num_panels):
            script.append(f"E,{i+1},{i+2}")

        # 上弦杆
        script.append("\n! 上弦杆")
        for i in range(num_panels):
            node1 = num_panels + 2 + i
            node2 = num_panels + 3 + i
            script.append(f"E,{node1},{node2}")

        # Warren桁架斜腹杆
        script.append("\n! 斜腹杆 (Warren桁架特征)")
        for i in range(num_panels):
            if i % 2 == 0:
                # 正斜杆: 下弦左->上弦右
                node1 = i + 1
                node2 = num_panels + 3 + i
                script.append(f"E,{node1},{node2}  ! /型")
            else:
                # 反斜杆: 下弦右->上弦左
                node1 = i + 2
                node2 = num_panels + 2 + i
                script.append(f"E,{node1},{node2}  ! \\型")

        script.append("")

        # 边界条件
        script.extend(self.generate_boundary_condition_script(left_node=1, right_node=num_panels+1))

        # 施加载荷 - 在下弦节点模拟车辆载荷
        script.append("! 施加载荷 (模拟车辆载荷在下弦)")
        for i in range(1, num_panels):
            script.append(f"F,{i+1},FY,{-load}")

        script.append("")

        return script

    def create_roof_truss(self):
        """创建屋顶桁架"""
        span = self.parameters['span']
        rise = self.parameters['rise']
        num_segments = self.parameters['num_segments']
        load = self.parameters['load_magnitude']

        script = [
            "! ============================================================",
            f"! 创建屋顶桁架 (跨度{span}mm, 升高{rise}mm)",
            "! ============================================================",
            "! 创建节点",
        ]

        node_num = 1

        # 左右支座
        script.append(f"N,{node_num},0,0,0  ! 左支座")
        node_num += 1
        script.append(f"N,{node_num},{span},0,0  ! 右支座")
        node_num += 1

        # 底弦中间节点
        for i in range(1, num_segments):
            x = span * (i / num_segments)
            script.append(f"N,{node_num},{x},0,0")
            node_num += 1

        # 左斜面节点
        script.append("\n! 左斜面节点")
        for i in range(1, num_segments + 1):
            x = (span / 2) * (i / num_segments)
            y = rise * (i / num_segments)
            script.append(f"N,{node_num},{x},{y},0")
            node_num += 1

        # 右斜面节点
        script.append("\n! 右斜面节点")
        for i in range(1, num_segments):
            x = span / 2 + (span / 2) * (i / num_segments)
            y = rise * (1 - i / num_segments)
            script.append(f"N,{node_num},{x},{y},0")
            node_num += 1

        script.append("")

        # 创建单元
        script.extend([
            "! 创建桁架单元",
            "TYPE,1",
            "REAL,1",
            "MAT,1",
            ""
        ])

        # 底弦
        script.append("! 底弦")
        script.append("E,1,3")
        for i in range(num_segments - 2):
            script.append(f"E,{3+i},{4+i}")
        script.append("E,{0},2".format(num_segments + 1))

        # 左斜面
        script.append("\n! 左斜面")
        left_start = num_segments + 2
        script.append(f"E,1,{left_start}")
        for i in range(num_segments - 1):
            script.append(f"E,{left_start+i},{left_start+i+1}")

        # 右斜面
        script.append("\n! 右斜面")
        right_start = left_start + num_segments
        # 从顶点连接到右斜面第一个节点（修复缺失的连接）
        top_node = left_start + num_segments - 1  # 左斜面最后一个节点（顶点）
        if num_segments > 1:
            script.append(f"E,{top_node},{right_start}")
        # 右斜面内部连接 (只有当num_segments > 2时才有内部连接)
        if num_segments > 2:
            for i in range(num_segments - 2):
                script.append(f"E,{right_start+i},{right_start+i+1}")
        # 右斜面最后一个节点连接到右支座
        if num_segments > 1:
            script.append(f"E,{right_start+num_segments-2},2")
        else:
            script.append(f"E,{top_node},2")

        # 内部斜撑
        script.append("\n! 内部斜撑")
        # 左半部分：底弦节点连接到左斜面节点
        for i in range(num_segments - 1):
            script.append(f"E,{3+i},{left_start+i}")
            script.append(f"E,{3+i},{left_start+i+1}")

        # 右半部分：底弦节点连接到右斜面节点（修复缺失部分）
        for i in range(num_segments - 1):
            # 从右往左连接：底弦节点连接到右斜面节点
            bottom_node = 2 + num_segments - 1 - i  # 底弦节点从右往左：5,4,3
            if i < num_segments - 1:
                script.append(f"E,{bottom_node},{right_start+i}")
            if i + 1 < num_segments - 1:
                script.append(f"E,{bottom_node},{right_start+i+1}")

        script.append("")

        # 边界条件
        script.extend(self.generate_boundary_condition_script(left_node=1, right_node=2))

        # 施加载荷 - 屋顶雪载
        script.append("! 施加载荷 (模拟雪载)")
        # 在左右斜面节点施加载荷
        for i in range(num_segments):
            script.append(f"F,{left_start+i},FY,{-load}")
        for i in range(num_segments - 1):
            script.append(f"F,{right_start+i},FY,{-load}")

        script.append("")

        return script

    def create_custom_truss(self):
        """创建自定义桁架 - 需要用户手动输入"""
        script = [
            "! ============================================================",
            "! 自定义桁架 - 请手动编辑节点和单元",
            "! ============================================================",
            "! 示例: 创建节点",
            "! N,节点号,X坐标,Y坐标,Z坐标",
            "N,1,0,0,0",
            "N,2,1000,0,0",
            "N,3,500,866,0",
            "",
            "! 示例: 创建单元",
            "! E,节点1,节点2",
            "TYPE,1",
            "REAL,1",
            "MAT,1",
            "E,1,2",
            "E,2,3",
            "E,3,1",
            "",
            "! 示例: 边界条件 (请根据实际需求修改)",
            "D,1,ALL,0      ! 节点1: 固定支座",
            "D,2,UY,0       ! 节点2: Y向约束",
            "D,2,UZ,0       ! 节点2: Z向约束",
            "D,ALL,UZ,0     ! 所有节点: Z向约束(平面问题)",
            "",
            "! 示例: 施加载荷",
            f"F,3,FY,{-self.parameters['load_magnitude']}",
            ""
        ]

        return script

    def save_script(self):
        """保存生成的脚本"""
        # 使用脚本所在目录，而不是硬编码路径
        script_dir = os.path.dirname(os.path.abspath(__file__))

        truss_type = self.parameters['truss_type']

        # 保存APDL脚本
        apdl_script = self.generate_apdl_script()
        apdl_file = os.path.join(script_dir, f'truss_{truss_type}.txt')
        with open(apdl_file, 'w', encoding='utf-8') as f:
            f.write(apdl_script)
        print(f"\nAPDL脚本已保存到: {apdl_file}")

        # 保存参数文件
        params_file = os.path.join(script_dir, f'truss_{truss_type}_params.txt')
        with open(params_file, 'w', encoding='utf-8') as f:
            f.write("桁架模型参数:\n")
            f.write("=" * 60 + "\n")
            for key, value in self.parameters.items():
                f.write(f"{key}: {value}\n")

            # 保存边界条件信息
            if not self.parameters.get('use_default_bc', True):
                support_names = {
                    '1': '固定支座', '2': '铰支座', '3': '滚动支座-X向',
                    '4': '滚动支座-Y向', '5': 'X向约束', '6': 'Y向约束'
                }
                f.write("\n边界条件 (自定义):\n")
                f.write("-" * 60 + "\n")
                left_type = self.parameters.get('left_support_type', '1')
                right_type = self.parameters.get('right_support_type', '3')
                f.write(f"  左端: {support_names.get(left_type, '固定支座')}\n")
                f.write(f"  右端: {support_names.get(right_type, '滚动支座-X向')}\n")
                f.write(f"  平面约束: 所有节点Z向约束\n")
            else:
                f.write("\n边界条件: 使用默认设置\n")
                f.write("  左端: 固定支座\n")
                f.write("  右端: 滚动支座-X向\n")
                f.write("  平面约束: 所有节点Z向约束\n")

        print(f"参数文件已保存到: {params_file}")

        print("\n" + "=" * 60)
        print("脚本生成完成！")
        print("=" * 60)
        print("\n使用说明:")
        print("=" * 60)
        print("1. 打开Ansys Mechanical APDL")
        print("2. 方法一: File > Read Input From... > 选择生成的.txt文件")
        print("   方法二: 在命令行输入: /INPUT,'" + apdl_file + "'")
        print("\n3. 脚本将自动:")
        print("   - 创建节点和单元")
        print("   - 定义材料属性")
        print("   - 施加边界条件和载荷")
        print("   - 执行求解")
        print("   - 显示结果")
        print("\n4. 查看结果:")
        print("   - 变形图: 自动显示")
        print("   - 轴向应力: 已列表")
        print("   - 节点位移: 已列表")
        print("   - 支反力: 已列表")
        print("=" * 60)
        print("\n桁架类型说明:")
        print("- simple: 简单三角形桁架")
        print("- plane: 平面桁架(多节间)")
        print("- bridge: Warren桥式桁架")
        print("- roof: 屋顶桁架")
        print("- custom: 自定义桁架(需手动编辑)")
        print("=" * 60)


def main():
    """主函数"""
    try:
        builder = AnsysTrussBuilder()

        if builder.get_user_requirements():
            print("\n正在生成Ansys桁架建模脚本...")
            builder.save_script()
        else:
            print("程序已退出")

    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
    except Exception as e:
        print(f"\n发生错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
