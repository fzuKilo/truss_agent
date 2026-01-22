"""
用钢量计算器 (Phase 6 - Task 6.2)

功能:
1. 计算桁架总用钢量（吨）
2. 计算单位用钢量（kg/m^2）
3. 估算工程造价
4. 材料明细统计
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple
import math

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class MaterialCalculator:
    """
    材料用量计算器

    计算桁架结构的用钢量、造价等经济指标
    """

    # 材料密度 (ton/mm^3)
    STEEL_DENSITY = 7.85e-9  # 钢材密度: 7850 kg/m^3 = 7.85e-9 ton/mm^3

    # 材料单价 (元/吨)
    MATERIAL_PRICES = {
        'Q235': 9000,    # Q235钢材: 9000元/吨
        'Q345': 10500,   # Q345钢材: 10500元/吨
        'Q390': 11500,   # Q390钢材: 11500元/吨
        'Q420': 12000,   # Q420钢材: 12000元/吨
    }

    # 损耗系数（考虑焊接、切割等损耗）
    LOSS_FACTOR = 1.05  # 5%损耗

    def __init__(self, params: Dict[str, Any], truss_geometry: Dict[str, Any] = None):
        """
        初始化材料计算器

        Args:
            params: 桁架参数字典
            truss_geometry: 桁架几何信息（节点、杆件等）
        """
        self.params = params
        self.truss_geometry = truss_geometry

        # 提取关键参数
        self.material_grade = self._get_material_grade()
        self.section_params = params.get('section', {})

        # 判断是2D还是3D桁架
        self.is_3d = self._is_3d_truss()

    def _get_material_grade(self) -> str:
        """获取材料牌号"""
        material_info = self.params.get('material', {})

        # 如果是字符串形式
        if isinstance(material_info, str):
            if 'Q235' in material_info.upper():
                return 'Q235'
            elif 'Q345' in material_info.upper():
                return 'Q345'
            elif 'Q390' in material_info.upper():
                return 'Q390'
            elif 'Q420' in material_info.upper():
                return 'Q420'
            else:
                return 'Q235'  # 默认

        # 如果是字典形式
        elif isinstance(material_info, dict):
            grade = material_info.get('grade', material_info.get('name', 'Q235'))
            if 'Q' in grade.upper():
                return grade.upper()
            else:
                return 'Q235'

        return 'Q235'

    def _is_3d_truss(self) -> bool:
        """判断是否为3D桁架"""
        # 检查是否有span_y参数
        if self.params.get('span_y'):
            return True

        # 检查truss_type
        truss_type = self.params.get('truss_type', '')
        if truss_type in ['grid', 'space', 'tower']:
            return True

        return False

    def calculate_steel_weight(self) -> Dict[str, Any]:
        """
        计算总用钢量

        Returns:
            包含用钢量详细信息的字典
        """
        print("\n" + "="*70)
        print("[Material Calculator] 计算用钢量")
        print("="*70)

        # 获取截面参数
        section_area = self.section_params.get('area', 2000)  # mm^2

        # 计算杆件长度统计
        length_stats = self._calculate_member_lengths()

        # 计算体积 (mm^3)
        total_volume = 0
        member_volumes = {}

        for member_type, length in length_stats.items():
            volume = section_area * length
            member_volumes[member_type] = volume
            total_volume += volume

        # 计算质量 (ton)
        total_weight = total_volume * self.STEEL_DENSITY

        # 考虑损耗
        total_weight_with_loss = total_weight * self.LOSS_FACTOR

        # 计算建筑面积
        building_area = self._calculate_building_area()  # m^2

        # 单位用钢量 (kg/m^2)
        unit_steel_weight = (total_weight_with_loss * 1000) / building_area if building_area > 0 else 0

        print(f"\n[用钢量统计]")
        print(f"材料牌号: {self.material_grade}")
        print(f"截面积: {section_area:.1f} mm^2")
        print(f"总杆件长度: {sum(length_stats.values())/1000:.2f} m")
        print(f"总体积: {total_volume/1e9:.6f} m^3")
        print(f"理论用钢量: {total_weight:.3f} 吨")
        print(f"考虑损耗({(self.LOSS_FACTOR-1)*100:.0f}%): {total_weight_with_loss:.3f} 吨")
        print(f"建筑面积: {building_area:.2f} m^2")
        print(f"单位用钢量: {unit_steel_weight:.2f} kg/m^2")
        print("="*70 + "\n")

        return {
            'material_grade': self.material_grade,
            'section_area': section_area,
            'total_length': sum(length_stats.values()),
            'length_by_type': length_stats,
            'total_volume': total_volume,
            'member_volumes': member_volumes,
            'theoretical_weight': total_weight,
            'loss_factor': self.LOSS_FACTOR,
            'total_weight_with_loss': total_weight_with_loss,
            'building_area': building_area,
            'unit_steel_weight': unit_steel_weight,
            'unit': 'ton'
        }

    def _calculate_member_lengths(self) -> Dict[str, float]:
        """
        计算各类型杆件的总长度

        Returns:
            各类型杆件长度字典 (mm)
        """
        length_stats = {
            'upper_chord': 0,    # 上弦杆
            'lower_chord': 0,    # 下弦杆
            'web_member': 0,     # 腹杆
            'total': 0
        }

        # 如果有几何信息，使用几何信息计算
        if self.truss_geometry and 'members' in self.truss_geometry:
            members = self.truss_geometry['members']

            for member in members:
                member_type = member.get('type', 'unknown')
                length = member.get('length', 0)

                if member_type in ['upper_chord', 'upper_horizontal', 'upper_diagonal']:
                    length_stats['upper_chord'] += length
                elif member_type in ['lower_chord', 'lower_horizontal', 'lower_diagonal']:
                    length_stats['lower_chord'] += length
                elif member_type in ['web', 'vertical', 'diagonal']:
                    length_stats['web_member'] += length

                length_stats['total'] += length

        # 否则使用简化估算
        else:
            if self.is_3d:
                length_stats = self._estimate_3d_member_lengths()
            else:
                length_stats = self._estimate_2d_member_lengths()

        return length_stats

    def _estimate_2d_member_lengths(self) -> Dict[str, float]:
        """估算2D桁架杆件长度"""
        span = self.params.get('span', 24000)  # mm
        height = self.params.get('height', 4000)  # mm
        segments = self.params.get('segments', 8)

        # 节间距离
        panel_length = span / segments

        # 上弦杆和下弦杆长度
        chord_length = span * 2  # 上弦+下弦

        # 腹杆长度估算（包括竖杆和斜杆）
        # 竖杆: segments+1 根，每根长度为height
        vertical_length = (segments + 1) * height

        # 斜杆: 约segments*2根，每根长度约为sqrt(panel_length^2 + height^2)
        diagonal_length_single = math.sqrt(panel_length**2 + height**2)
        diagonal_length = segments * 2 * diagonal_length_single

        web_length = vertical_length + diagonal_length

        return {
            'upper_chord': span,
            'lower_chord': span,
            'web_member': web_length,
            'total': chord_length + web_length
        }

    def _estimate_3d_member_lengths(self) -> Dict[str, float]:
        """估算3D网架杆件长度"""
        span_x = self.params.get('span_x', self.params.get('span', 24000))
        span_y = self.params.get('span_y', 12000)
        height = self.params.get('height', 4000)
        segments_x = self.params.get('segments_x', self.params.get('segments', 8))
        segments_y = self.params.get('segments_y', 4)

        # 网格尺寸
        dx = span_x / segments_x
        dy = span_y / segments_y

        # 节点数
        nx = segments_x + 1
        ny = segments_y + 1

        # 上弦杆（水平杆）
        # X方向: ny条线，每条nx-1段
        # Y方向: nx条线，每条ny-1段
        upper_chord_x = ny * (nx - 1) * dx
        upper_chord_y = nx * (ny - 1) * dy
        upper_chord_total = upper_chord_x + upper_chord_y

        # 下弦杆（水平杆，与上弦相同）
        lower_chord_total = upper_chord_total

        # 腹杆（竖向连接上下弦）
        # 每个节点有一根竖杆
        web_vertical = nx * ny * height

        # 斜腹杆（估算，通常有对角连接）
        # 简化估算：每个网格有4根斜杆
        diagonal_length = math.sqrt(dx**2 + dy**2 + height**2)
        web_diagonal = segments_x * segments_y * 4 * diagonal_length

        web_total = web_vertical + web_diagonal

        return {
            'upper_chord': upper_chord_total,
            'lower_chord': lower_chord_total,
            'web_member': web_total,
            'total': upper_chord_total + lower_chord_total + web_total
        }

    def _calculate_building_area(self) -> float:
        """
        计算建筑面积 (m^2)

        Returns:
            建筑面积
        """
        if self.is_3d:
            span_x = self.params.get('span_x', self.params.get('span', 24000))
            span_y = self.params.get('span_y', 12000)
            area = (span_x / 1000) * (span_y / 1000)
        else:
            span = self.params.get('span', 24000)
            width = self.params.get('width', 1000)
            area = (span / 1000) * (width / 1000)

        return area

    def estimate_cost(self, steel_weight_info: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        估算工程造价

        Args:
            steel_weight_info: 用钢量信息（如果为None则自动计算）

        Returns:
            造价估算信息
        """
        print("\n" + "="*70)
        print("[Material Calculator] 估算工程造价")
        print("="*70)

        # 获取用钢量
        if steel_weight_info is None:
            steel_weight_info = self.calculate_steel_weight()

        total_weight = steel_weight_info['total_weight_with_loss']
        material_grade = steel_weight_info['material_grade']
        unit_steel_weight = steel_weight_info['unit_steel_weight']
        building_area = steel_weight_info['building_area']

        # 材料单价
        material_price = self.MATERIAL_PRICES.get(material_grade, 9000)

        # 材料费用
        material_cost = total_weight * material_price

        # 加工费用（估算为材料费的30%）
        fabrication_cost = material_cost * 0.30

        # 安装费用（估算为材料费的25%）
        installation_cost = material_cost * 0.25

        # 涂装费用（估算为材料费的10%）
        coating_cost = material_cost * 0.10

        # 综合造价
        total_cost = material_cost + fabrication_cost + installation_cost + coating_cost

        # 单位造价 (元/m^2)
        unit_cost = total_cost / building_area if building_area > 0 else 0

        print(f"\n[造价估算]")
        print(f"材料: {material_grade}, 单价: {material_price} 元/吨")
        print(f"用钢量: {total_weight:.3f} 吨")
        print(f"\n费用构成:")
        print(f"  材料费: {material_cost:,.2f} 元 ({material_cost/total_cost*100:.1f}%)")
        print(f"  加工费: {fabrication_cost:,.2f} 元 ({fabrication_cost/total_cost*100:.1f}%)")
        print(f"  安装费: {installation_cost:,.2f} 元 ({installation_cost/total_cost*100:.1f}%)")
        print(f"  涂装费: {coating_cost:,.2f} 元 ({coating_cost/total_cost*100:.1f}%)")
        print(f"\n综合造价: {total_cost:,.2f} 元")
        print(f"单位造价: {unit_cost:.2f} 元/m^2")
        print("="*70 + "\n")

        return {
            'material_grade': material_grade,
            'material_price_per_ton': material_price,
            'total_weight': total_weight,
            'material_cost': material_cost,
            'fabrication_cost': fabrication_cost,
            'installation_cost': installation_cost,
            'coating_cost': coating_cost,
            'total_cost': total_cost,
            'building_area': building_area,
            'unit_cost': unit_cost,
            'cost_breakdown': {
                'material': material_cost / total_cost,
                'fabrication': fabrication_cost / total_cost,
                'installation': installation_cost / total_cost,
                'coating': coating_cost / total_cost
            }
        }

    def generate_material_detail(self) -> Dict[str, Any]:
        """
        生成材料明细

        Returns:
            材料明细信息
        """
        material_grade = self.material_grade
        section_params = self.section_params

        # Q235材料属性
        material_properties = {
            'Q235': {
                'name': 'Q235钢',
                'standard': 'GB/T 700-2006',
                'yield_strength': 235,  # MPa
                'tensile_strength': 370,  # MPa
                'elongation': 26,  # %
                'elastic_modulus': 206000,  # MPa
                'poisson_ratio': 0.3,
                'density': 7850,  # kg/m^3
                'thermal_expansion': 12e-6  # 1/°C
            },
            'Q345': {
                'name': 'Q345钢',
                'standard': 'GB/T 1591-2008',
                'yield_strength': 345,
                'tensile_strength': 470,
                'elongation': 21,
                'elastic_modulus': 206000,
                'poisson_ratio': 0.3,
                'density': 7850,
                'thermal_expansion': 12e-6
            }
        }

        material_detail = material_properties.get(material_grade, material_properties['Q235'])

        # 截面规格
        section_detail = {
            'type': 'circular_tube',  # 圆管
            'area': section_params.get('area', 2000),  # mm^2
            'outer_diameter': section_params.get('outer_diameter', 60),  # mm
            'thickness': section_params.get('thickness', 5),  # mm
        }

        # 计算截面特性
        D = section_detail['outer_diameter']
        t = section_detail['thickness']
        d = D - 2*t  # 内径

        # 惯性矩 I = pi/64 * (D^4 - d^4)
        I = math.pi / 64 * (D**4 - d**4)

        # 抗弯模量 W = I / (D/2)
        W = I / (D / 2)

        # 回转半径 i = sqrt(I / A)
        A = section_detail['area']
        i = math.sqrt(I / A) if A > 0 else 0

        section_detail.update({
            'inner_diameter': d,
            'moment_of_inertia': I,
            'section_modulus': W,
            'radius_of_gyration': i
        })

        return {
            'material': material_detail,
            'section': section_detail
        }

    def get_member_statistics(self) -> Dict[str, Any]:
        """
        获取杆件统计信息

        Returns:
            杆件统计字典
        """
        if self.truss_geometry and 'stats' in self.truss_geometry:
            # 使用几何生成器的统计
            stats = self.truss_geometry['stats']
            return {
                'total_nodes': stats.get('total_nodes', 0),
                'upper_nodes': stats.get('upper_nodes_count', 0),
                'lower_nodes': stats.get('lower_nodes_count', 0),
                'total_members': stats.get('total_members', 0),
                'supports': stats.get('support_count', 0)
            }
        else:
            # 估算
            if self.is_3d:
                return self._estimate_3d_statistics()
            else:
                return self._estimate_2d_statistics()

    def _estimate_2d_statistics(self) -> Dict[str, Any]:
        """估算2D桁架统计信息"""
        segments = self.params.get('segments', 8)

        # 节点数：上弦节点 + 下弦节点
        total_nodes = 2 * (segments + 1)

        # 杆件数：上弦杆 + 下弦杆 + 腹杆
        upper_chord_count = segments
        lower_chord_count = segments
        web_count = (segments + 1) + segments * 2  # 竖杆 + 斜杆
        total_members = upper_chord_count + lower_chord_count + web_count

        return {
            'total_nodes': total_nodes,
            'upper_nodes': segments + 1,
            'lower_nodes': segments + 1,
            'total_members': total_members,
            'upper_chord_count': upper_chord_count,
            'lower_chord_count': lower_chord_count,
            'web_count': web_count,
            'supports': 2  # 两端支座
        }

    def _estimate_3d_statistics(self) -> Dict[str, Any]:
        """估算3D网架统计信息"""
        segments_x = self.params.get('segments_x', self.params.get('segments', 8))
        segments_y = self.params.get('segments_y', 4)

        nx = segments_x + 1
        ny = segments_y + 1

        # 节点数
        nodes_per_layer = nx * ny
        total_nodes = nodes_per_layer * 2  # 上弦 + 下弦

        # 杆件数
        # 上弦杆: (nx-1)*ny + nx*(ny-1)
        upper_chord_count = (nx - 1) * ny + nx * (ny - 1)
        # 下弦杆: 与上弦相同
        lower_chord_count = upper_chord_count
        # 腹杆: 竖杆 + 斜杆
        web_vertical = nx * ny
        web_diagonal = segments_x * segments_y * 4
        web_count = web_vertical + web_diagonal

        total_members = upper_chord_count + lower_chord_count + web_count

        # 支座数（四角支座）
        supports = 4

        return {
            'total_nodes': total_nodes,
            'upper_nodes': nodes_per_layer,
            'lower_nodes': nodes_per_layer,
            'total_members': total_members,
            'upper_chord_count': upper_chord_count,
            'lower_chord_count': lower_chord_count,
            'web_count': web_count,
            'supports': supports
        }


def test_material_calculator():
    """测试用钢量计算器"""
    print("\n" + "="*70)
    print("测试: MaterialCalculator")
    print("="*70)

    # 测试2D桁架
    print("\n[TEST 1] 2D平面桁架")
    params_2d = {
        'truss_type': 'plane',
        'span': 24000,
        'height': 4000,
        'segments': 8,
        'width': 1000,
        'material': 'Q235',
        'section': {
            'area': 2000,
            'outer_diameter': 60,
            'thickness': 5
        }
    }

    calc_2d = MaterialCalculator(params_2d)
    steel_weight_2d = calc_2d.calculate_steel_weight()
    cost_2d = calc_2d.estimate_cost(steel_weight_2d)
    material_detail = calc_2d.generate_material_detail()
    stats_2d = calc_2d.get_member_statistics()

    print(f"\n[结果摘要 - 2D桁架]")
    print(f"用钢量: {steel_weight_2d['total_weight_with_loss']:.3f} 吨")
    print(f"单位用钢量: {steel_weight_2d['unit_steel_weight']:.2f} kg/m^2")
    print(f"总造价: {cost_2d['total_cost']:,.2f} 元")
    print(f"单位造价: {cost_2d['unit_cost']:.2f} 元/m^2")
    print(f"总节点: {stats_2d['total_nodes']} 个")
    print(f"总杆件: {stats_2d['total_members']} 根")

    # 测试3D网架
    print("\n" + "="*70)
    print("[TEST 2] 3D网架")
    params_3d = {
        'truss_type': 'grid',
        'span_x': 24000,
        'span_y': 12000,
        'height': 2400,
        'segments_x': 8,
        'segments_y': 4,
        'material': 'Q235',
        'section': {
            'area': 25137,
            'outer_diameter': 180,
            'thickness': 8
        }
    }

    calc_3d = MaterialCalculator(params_3d)
    steel_weight_3d = calc_3d.calculate_steel_weight()
    cost_3d = calc_3d.estimate_cost(steel_weight_3d)
    stats_3d = calc_3d.get_member_statistics()

    print(f"\n[结果摘要 - 3D网架]")
    print(f"用钢量: {steel_weight_3d['total_weight_with_loss']:.3f} 吨")
    print(f"单位用钢量: {steel_weight_3d['unit_steel_weight']:.2f} kg/m^2")
    print(f"总造价: {cost_3d['total_cost']:,.2f} 元")
    print(f"单位造价: {cost_3d['unit_cost']:.2f} 元/m^2")
    print(f"总节点: {stats_3d['total_nodes']} 个")
    print(f"总杆件: {stats_3d['total_members']} 根")

    print("\n" + "="*70)
    print("测试完成!")
    print("="*70)


if __name__ == "__main__":
    test_material_calculator()
