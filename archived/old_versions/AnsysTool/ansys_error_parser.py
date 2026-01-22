"""
Ansys错误日志解析器
功能：解析Ansys的.err和.out文件，提取并解释错误信息，提供用户友好的反馈
作者：基于Ansys自动化工具v3.0扩展
创建日期：2025-11-01
"""

import re
import sys
import io
from pathlib import Path

# 注意：不在模块级别修改sys.stdout，避免影响导入此模块的其他程序
# 中文输出问题应在主程序入口处理


class AnsysErrorParser:
    """Ansys错误日志解析器"""

    def __init__(self, error_file_path, output_file_path):
        """
        初始化解析器
        Args:
            error_file_path: Ansys .err 错误文件路径
            output_file_path: Ansys .out 输出文件路径
        """
        self.error_file = Path(error_file_path) if error_file_path else None
        self.output_file = Path(output_file_path) if output_file_path else None
        self.errors = []
        self.warnings = []
        self.analysis_terminated = False

    def parse(self):
        """
        解析错误和输出文件
        Returns:
            bool: 是否发现错误
        """
        self.errors = []
        self.warnings = []

        # 解析错误文件
        if self.error_file and self.error_file.exists():
            self._parse_error_file()

        # 解析输出文件（检查额外信息）
        if self.output_file and self.output_file.exists():
            self._parse_output_file()

        return len(self.errors) > 0

    def _parse_error_file(self):
        """解析.err错误文件"""
        try:
            with open(self.error_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            if not content.strip():
                return

            # 匹配Ansys错误格式: *** ERROR *** ... (多行)
            error_pattern = r'\*\*\* ERROR \*\*\*(.*?)(?=\n\s*\n|\*\*\*|$)'
            matches = re.finditer(error_pattern, content, re.DOTALL)

            for match in matches:
                error_text = match.group(0).strip()
                error_info = self._parse_error_message(error_text)
                if error_info:
                    self.errors.append(error_info)

            # 匹配警告
            warning_pattern = r'\*\*\* WARNING \*\*\*(.*?)(?=\n\s*\n|\*\*\*|$)'
            matches = re.finditer(warning_pattern, content, re.DOTALL)

            for match in matches:
                warning_text = match.group(0).strip()
                warning_info = self._parse_warning_message(warning_text)
                if warning_info:
                    self.warnings.append(warning_info)

        except Exception as e:
            print(f"⚠ 解析错误文件时出错: {str(e)}")

    def _parse_output_file(self):
        """解析.out输出文件，获取额外信息"""
        try:
            with open(self.output_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # 检查是否因错误终止
            if 'PROBLEM TERMINATED BY INDICATED ERROR' in content:
                self.analysis_terminated = True

            # 检查错误和警告计数
            error_count_match = re.search(r'NUMBER OF ERROR\s+MESSAGES ENCOUNTERED=\s+(\d+)', content)
            warning_count_match = re.search(r'NUMBER OF WARNING MESSAGES ENCOUNTERED=\s+(\d+)', content)

            if error_count_match:
                error_count = int(error_count_match.group(1))
                if error_count > len(self.errors):
                    # 输出文件显示的错误数比我们解析到的多
                    self.errors.append({
                        'type': 'ADDITIONAL_ERRORS',
                        'severity': 'ERROR',
                        'user_message': f'❌ 检测到 {error_count} 个错误（部分错误信息可能未完整记录）',
                        'suggestions': ['请查看完整的 Ansys 输出日志文件了解详情']
                    })

        except Exception as e:
            print(f"⚠ 解析输出文件时出错: {str(e)}")

    def _parse_error_message(self, error_text):
        """
        解析具体错误信息并提供友好说明
        Args:
            error_text: 错误文本
        Returns:
            dict: 错误信息字典
        """
        error_info = {
            'raw_message': error_text,
            'type': 'UNKNOWN',
            'severity': 'ERROR',
            'user_message': '',
            'suggestions': [],
            'technical_details': ''
        }

        # 提取CP时间和实际时间
        time_match = re.search(r'CP\s*=\s*([\d\.]+)\s+TIME=\s*([\d\:]+)', error_text)
        if time_match:
            error_info['cp_time'] = time_match.group(1)
            error_info['real_time'] = time_match.group(2)

        # ========== 错误类型识别 ==========

        # 1. 节点未定义错误
        if re.search(r'cannot store element.*nodes? is not defined', error_text, re.IGNORECASE):
            error_info.update(self._parse_undefined_node_error(error_text))

        # 2. 许可证错误
        elif re.search(r'license|licensing', error_text, re.IGNORECASE):
            error_info.update(self._parse_license_error(error_text))

        # 3. 刚体运动错误（约束不足）- 新增，优先级高
        elif re.search(r'rigid body motion|unconstrained|insufficient constraint', error_text, re.IGNORECASE):
            error_info.update(self._parse_rigid_body_motion_error(error_text))

        # 4. 奇异矩阵错误
        elif re.search(r'pivot|singular|ill-conditioned', error_text, re.IGNORECASE):
            error_info.update(self._parse_singular_matrix_error(error_text))

        # 5. 收敛失败
        elif re.search(r'convergence|not converge', error_text, re.IGNORECASE):
            error_info.update(self._parse_convergence_error(error_text))

        # 6. 材料属性错误
        elif re.search(r'material.*not defined|invalid material', error_text, re.IGNORECASE):
            error_info.update(self._parse_material_error(error_text))

        # 7. 单元类型错误
        elif re.search(r'element type.*not defined', error_text, re.IGNORECASE):
            error_info.update(self._parse_element_type_error(error_text))

        # 8. 实常数错误
        elif re.search(r'real constant.*not defined', error_text, re.IGNORECASE):
            error_info.update(self._parse_real_constant_error(error_text))

        # 9. 载荷/约束错误
        elif re.search(r'constraint|boundary|displacement', error_text, re.IGNORECASE):
            error_info.update(self._parse_constraint_error(error_text))

        # 10. 通用错误
        else:
            error_info['user_message'] = f'❌ Ansys执行错误'
            error_info['technical_details'] = error_text[:200]
            error_info['suggestions'] = [
                '请查看完整的错误信息以了解详情',
                '检查APDL脚本是否有语法错误',
                '查看Ansys输出日志: *_ansys_output.txt'
            ]

        return error_info

    def _parse_undefined_node_error(self, error_text):
        """解析节点未定义错误"""
        elem_match = re.search(r'element\s+(\d+)', error_text, re.IGNORECASE)
        element_num = elem_match.group(1) if elem_match else '未知'

        return {
            'type': 'UNDEFINED_NODE',
            'element': element_num,
            'user_message': f'❌ 建模错误: 单元 {element_num} 引用了不存在的节点',
            'technical_details': error_text,
            'suggestions': [
                '【问题原因】',
                f'  • 单元 {element_num} 尝试连接未定义的节点',
                '  • 这通常是桁架生成算法的逻辑错误',
                '',
                '【解决方法】',
                '  1. 检查APDL脚本中的单元定义部分（E命令）',
                '  2. 确认所有单元引用的节点都已通过N命令创建',
                '  3. 检查节点编号是否超出了预期范围',
                '  4. 如果使用自动生成工具，请调整桁架参数后重新生成',
                '',
                '【快速修复】',
                '  运行 APDL 验证器可以在执行前发现此类错误:',
                '  python apdl_validator.py <脚本文件>'
            ]
        }

    def _parse_rigid_body_motion_error(self, error_text):
        """解析刚体运动错误（约束不足）"""
        return {
            'type': 'RIGID_BODY_MOTION',
            'user_message': '❌ 约束不足错误: 结构存在刚体运动',
            'technical_details': error_text,
            'suggestions': [
                '【问题原因】',
                '  • 边界条件不足，结构可以自由移动或旋转 ★ 核心问题',
                '  • 对于平面桁架，至少需要3个约束防止刚体运动',
                '',
                '【解决方法】',
                '  1. 添加足够的边界约束:',
                '     - 左端固定支座: D,1,ALL,0  (约束X和Y方向)',
                '     - 右端滚动支座: D,2,UY,0   (约束Y方向)',
                '     - Z向约束: D,ALL,UZ,0       (平面问题必须)',
                '',
                '  2. 使用APDL验证器自动检查约束:',
                '     python apdl_validator.py <脚本文件>',
                '     验证器会检测:',
                '       • 是否定义了边界条件',
                '       • 约束是否充分（至少2个节点）',
                '       • 是否约束了Z方向（平面问题）',
                '',
                '【典型约束方案】',
                '  简支梁: D,1,ALL,0 + D,右端节点,UY,0 + D,ALL,UZ,0',
                '  固支梁: D,1,ALL,0 + D,ALL,UZ,0',
                '',
                '【快速诊断】',
                '  如果验证器报告"未定义任何边界条件"或"约束可能不足"，',
                '  说明这就是问题所在，请按建议添加约束。'
            ]
        }


    def _parse_license_error(self, error_text):
        """解析许可证错误"""
        return {
            'type': 'LICENSE_ERROR',
            'user_message': '❌ 许可证错误: Ansys许可证不可用',
            'technical_details': error_text,
            'suggestions': [
                '【问题原因】',
                '  • Ansys许可证服务器未运行',
                '  • 许可证已过期',
                '  • 所有许可证已被其他用户占用',
                '',
                '【解决方法】',
                '  1. 检查许可证服务器状态',
                '  2. 确认许可证未过期',
                '  3. 查看是否有其他用户占用了许可证',
                '  4. 联系系统管理员获取帮助',
                '',
                '【临时解决】',
                '  稍后重试，或等待其他用户释放许可证'
            ]
        }

    def _parse_singular_matrix_error(self, error_text):
        """解析奇异矩阵错误"""
        return {
            'type': 'SINGULAR_MATRIX',
            'user_message': '❌ 求解错误: 刚度矩阵奇异（无法求解）',
            'technical_details': error_text,
            'suggestions': [
                '【问题原因】',
                '  • 结构存在刚体运动（约束不足）★ 最常见原因',
                '  • 存在重合节点或零长度单元',
                '  • 存在未连接的节点（孤立节点）',
                '  • 材料属性定义错误（如弹性模量为零）',
                '',
                '【解决方法】',
                '  1. 检查边界条件是否充分约束了结构 ★ 优先检查',
                '     - 平面桁架至少需要3个约束（防止平移和旋转）',
                '     - 典型约束: 左端固定(D,1,ALL,0), 右端Y向约束(D,2,UY,0)',
                '     - 约束Z方向: D,ALL,UZ,0（平面问题必须）',
                '  2. 使用APDL验证器检查边界条件:',
                '     python apdl_validator.py <脚本文件>',
                '  3. 检查是否有重合节点或零长度单元',
                '  4. 确认材料属性正确（弹性模量不能为零）',
                '  5. 检查是否有孤立节点（未被任何单元连接）',
                '',
                '【快速诊断】',
                '  运行验证器会自动检查约束是否充分，并给出修复建议'
            ]
        }

    def _parse_convergence_error(self, error_text):
        """解析收敛失败错误"""
        return {
            'type': 'CONVERGENCE_ERROR',
            'user_message': '❌ 求解错误: 迭代未收敛',
            'technical_details': error_text,
            'suggestions': [
                '【问题原因】',
                '  • 非线性问题的迭代过程未能收敛',
                '  • 载荷步长过大',
                '  • 模型存在数值不稳定性',
                '',
                '【解决方法】',
                '  1. 减小载荷步长（使用多个子步）',
                '  2. 调整收敛容差',
                '  3. 检查模型是否合理',
                '  4. 对于桁架静态分析，通常不应出现收敛问题',
                '     如果出现，检查是否误用了非线性分析选项'
            ]
        }

    def _parse_material_error(self, error_text):
        """解析材料属性错误"""
        return {
            'type': 'MATERIAL_ERROR',
            'user_message': '❌ 材料定义错误',
            'technical_details': error_text,
            'suggestions': [
                '【问题原因】',
                '  • 单元引用了未定义的材料号',
                '  • 材料属性不完整',
                '',
                '【解决方法】',
                '  1. 确保使用 MP 命令定义了材料',
                '  2. 至少需要定义弹性模量: MP,EX,1,200000',
                '  3. 检查 MAT 命令引用的材料号是否已定义',
                '  4. 桁架分析常用材料参数:',
                '     - 钢材: EX=200000 MPa, PRXY=0.3',
                '     - 铝合金: EX=69000 MPa, PRXY=0.33'
            ]
        }

    def _parse_element_type_error(self, error_text):
        """解析单元类型错误"""
        return {
            'type': 'ELEMENT_TYPE_ERROR',
            'user_message': '❌ 单元类型定义错误',
            'technical_details': error_text,
            'suggestions': [
                '【问题原因】',
                '  • 单元引用了未定义的单元类型号',
                '',
                '【解决方法】',
                '  1. 确保使用 ET 命令定义了单元类型',
                '  2. 桁架分析使用: ET,1,LINK180',
                '  3. 检查 TYPE 命令引用的类型号是否已定义'
            ]
        }

    def _parse_real_constant_error(self, error_text):
        """解析实常数错误"""
        return {
            'type': 'REAL_CONSTANT_ERROR',
            'user_message': '❌ 实常数（截面积）定义错误',
            'technical_details': error_text,
            'suggestions': [
                '【问题原因】',
                '  • 桁架单元需要定义截面积',
                '  • 单元引用了未定义的实常数号',
                '',
                '【解决方法】',
                '  1. 使用 R 命令定义截面积: R,1,400',
                '  2. 确保 REAL 命令引用的实常数号已定义',
                '  3. 截面积单位为 mm²'
            ]
        }

    def _parse_constraint_error(self, error_text):
        """解析约束/边界条件错误"""
        return {
            'type': 'CONSTRAINT_ERROR',
            'user_message': '❌ 边界条件或约束错误',
            'technical_details': error_text,
            'suggestions': [
                '【可能原因】',
                '  • 约束不足导致刚体运动 ★ 最常见',
                '  • 约束冲突或重复定义',
                '  • 约束值不合理',
                '  • 约束引用的节点不存在',
                '',
                '【解决方法】',
                '  1. 检查D命令的语法是否正确',
                '  2. 确认约束的节点号存在',
                '  3. 验证约束是否充分:',
                '     - 平面桁架最少需要3个约束',
                '     - 典型方案: D,1,ALL,0 + D,2,UY,0 + D,ALL,UZ,0',
                '  4. 使用APDL验证器自动检查:',
                '     python apdl_validator.py <脚本文件>',
                '',
                '【常见错误示例】',
                '  • 只约束了1个节点 → 结构可以旋转',
                '  • 未约束Z方向 → 平面问题会失败',
                '  • 约束了不存在的节点 → 约束无效'
            ]
        }

    def _parse_warning_message(self, warning_text):
        """解析警告信息"""
        return {
            'raw_message': warning_text,
            'type': 'WARNING',
            'severity': 'WARNING',
            'message': warning_text[:150] + '...' if len(warning_text) > 150 else warning_text
        }

    def generate_user_report(self):
        """
        生成用户友好的错误报告
        Returns:
            str: 格式化的错误报告，如果无错误则返回None
        """
        if not self.errors and not self.warnings:
            return None

        report = []
        report.append("=" * 70)
        report.append("❌ Ansys 分析执行失败 - 错误详情")
        report.append("=" * 70)
        report.append("")

        if self.analysis_terminated:
            report.append("⚠ 分析因错误而终止")
            report.append("")

        # 错误详情
        for i, error in enumerate(self.errors, 1):
            report.append(f"【错误 {i}】 {error['user_message']}")
            report.append("")

            if error.get('suggestions'):
                for suggestion in error['suggestions']:
                    report.append(f"{suggestion}")
                report.append("")

            report.append("-" * 70)
            report.append("")

        # 警告信息（如果有）
        if self.warnings:
            report.append(f"⚠ 另外发现 {len(self.warnings)} 个警告")
            report.append("")

        # 下一步操作建议
        report.append("📋 下一步操作:")
        report.append("  1. 根据上述建议检查并修复错误")
        report.append("  2. 使用 APDL 验证器提前检测问题:")
        report.append("     python apdl_validator.py <脚本文件>")
        report.append("  3. 调整桁架设计参数后重新生成")
        report.append("  4. 如问题持续，请查看详细日志: *_ansys_output.txt")
        report.append("")
        report.append("=" * 70)

        return "\n".join(report)

    def get_error_summary(self):
        """
        获取简短的错误摘要
        Returns:
            str: 错误摘要
        """
        if not self.errors:
            return "✓ 未发现错误"

        summary = [f"发现 {len(self.errors)} 个错误:"]
        for error in self.errors[:2]:  # 只显示前2个
            summary.append(f"  • {error['user_message']}")

        if len(self.errors) > 2:
            summary.append(f"  ... 还有 {len(self.errors) - 2} 个错误")

        return "\n".join(summary)

    def has_errors(self):
        """是否有错误"""
        return len(self.errors) > 0

    def has_warnings(self):
        """是否有警告"""
        return len(self.warnings) > 0


def parse_ansys_errors(error_file, output_file=None):
    """
    解析Ansys错误的便捷函数
    Args:
        error_file: .err 错误文件路径
        output_file: .out 输出文件路径（可选）
    Returns:
        AnsysErrorParser: 解析器对象
    """
    parser = AnsysErrorParser(error_file, output_file)
    parser.parse()
    return parser


# 测试代码
if __name__ == "__main__":
    import sys

    print("Ansys错误日志解析器 - 测试模式")
    print("=" * 70)

    if len(sys.argv) > 1:
        # 从命令行参数读取文件
        error_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else None

        print(f"正在解析错误文件: {error_file}")
        if output_file:
            print(f"输出文件: {output_file}")
        print()

        parser = parse_ansys_errors(error_file, output_file)

        if parser.has_errors():
            report = parser.generate_user_report()
            if report:
                print(report)
        else:
            print("✓ 未发现错误")

        if parser.has_warnings():
            print(f"\n⚠ 发现 {len(parser.warnings)} 个警告")

    else:
        # 显示使用说明
        print("\n使用方法:")
        print("  python ansys_error_parser.py <错误文件.err> [输出文件.txt]")
        print("\n示例:")
        print("  python ansys_error_parser.py truss_roof.err")
        print("  python ansys_error_parser.py truss_roof.err truss_roof_output.txt")
