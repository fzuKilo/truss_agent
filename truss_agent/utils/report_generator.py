"""
Report Generator - 人类可读报告生成
Phase 4B.1: 对话式交互增强

功能:
1. 设计报告生成
2. 优化历史报告
3. 经济性评估报告
4. 可读性优化
"""
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path


class ReportGenerator:
    """
    报告生成器

    生成人类可读的设计报告
    """

    def __init__(self):
        """初始化报告生成器"""
        pass

    def generate_full_report(
        self,
        state: Dict[str, Any],
        output_path: Path
    ) -> str:
        """
        生成完整设计报告

        Args:
            state: 工作流状态
            output_path: 输出路径

        Returns:
            报告文件路径
        """
        report_lines = []

        # Header
        report_lines.extend(self._generate_header(state))
        report_lines.append("")

        # 1. 项目概况
        report_lines.extend(self._generate_project_overview(state))
        report_lines.append("")

        # 2. 设计参数
        report_lines.extend(self._generate_design_parameters(state))
        report_lines.append("")

        # 3. 结构分析结果
        report_lines.extend(self._generate_analysis_results(state))
        report_lines.append("")

        # 4. 优化历史
        report_lines.extend(self._generate_optimization_history(state))
        report_lines.append("")

        # 5. 经济性评估
        report_lines.extend(self._generate_economic_evaluation(state))
        report_lines.append("")

        # 6. 设计结论
        report_lines.extend(self._generate_conclusion(state))
        report_lines.append("")

        # 7. 附录
        report_lines.extend(self._generate_appendix(state))

        # 生成报告内容
        report_content = "\n".join(report_lines)

        # 保存到文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = output_path / f"design_report_{timestamp}.txt"

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)

        return str(report_file)

    def _generate_header(self, state: Dict[str, Any]) -> List[str]:
        """生成报告头部"""
        return [
            "="*80,
            "  桁架结构智能设计报告",
            "="*80,
            f"  生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}",
            f"  报告编号: {self._generate_report_id()}",
            "="*80
        ]

    def _generate_project_overview(self, state: Dict[str, Any]) -> List[str]:
        """生成项目概况"""
        parsed = state.get("parsed_input", {})
        params = parsed.get("parameters", {})

        lines = [
            "[一、项目概况]",
            "-"*80,
            ""
        ]

        # 用户需求
        user_query = state.get("user_query", "")
        if user_query:
            lines.append(f"用户需求: {user_query}")
            lines.append("")

        # 基本信息
        truss_type = params.get("truss_type", "N/A")
        truss_type_cn = {
            "plane": "平面桁架",
            "space": "空间桁架",
            "simple": "简支桁架"
        }.get(truss_type, truss_type)

        lines.append(f"结构类型: {truss_type_cn}")
        lines.append(f"设计标准: GB 50017-2017 钢结构设计规范")
        lines.append(f"设计方法: 智能AI优化设计")
        lines.append("")

        return lines

    def _generate_design_parameters(self, state: Dict[str, Any]) -> List[str]:
        """生成设计参数"""
        parsed = state.get("parsed_input", {})
        params = parsed.get("parameters", {})

        lines = [
            "[二、设计参数]",
            "-"*80,
            ""
        ]

        # 几何参数
        lines.append("(1) 几何参数")
        lines.append(f"    跨度 L = {params.get('span', 0)/1000:.2f} m")

        height = params.get('height')
        if height:
            lines.append(f"    高度 H = {height/1000:.2f} m")
            span_height_ratio = params.get('span', 1) / height
            lines.append(f"    跨高比 L/H = {span_height_ratio:.2f}")

        segments = params.get('segments')
        if segments:
            lines.append(f"    节间数 n = {segments}")

        section_area = params.get('section_area')
        if section_area:
            lines.append(f"    杆件截面积 A = {section_area:.0f} mm^2")

        lines.append("")

        # 荷载参数
        lines.append("(2) 荷载参数")
        vert_load = params.get('vertical_load')
        if vert_load:
            lines.append(f"    竖向荷载 F = {vert_load/1000:.2f} kN")

        lines.append("")

        # 材料参数
        lines.append("(3) 材料参数")
        material = params.get('material', 'steel Q235')
        lines.append(f"    材料: {material}")
        lines.append(f"    弹性模量 E = 206000 MPa")
        lines.append(f"    设计强度 f = 215 MPa (Q235)")
        lines.append("")

        return lines

    def _generate_analysis_results(self, state: Dict[str, Any]) -> List[str]:
        """生成结构分析结果"""
        diagnosis = state.get("diagnosis_result", {})

        lines = [
            "[三、结构分析结果]",
            "-"*80,
            ""
        ]

        if not diagnosis:
            lines.append("  未找到分析结果")
            return lines

        # 应力分析
        lines.append("(1) 应力分析")
        max_stress = diagnosis.get('max_stress', 0)
        allowable_stress = diagnosis.get('allowable_stress', 215)
        stress_ratio = diagnosis.get('stress_ratio', 0)

        lines.append(f"    最大应力 sigma_max = {max_stress:.2f} MPa")
        lines.append(f"    容许应力 [sigma] = {allowable_stress:.0f} MPa")
        lines.append(f"    应力比 = {stress_ratio:.1%}")

        if stress_ratio < 1.0:
            lines.append(f"    结论: 应力满足要求")
        else:
            lines.append(f"    结论: [WARNING] 应力超限 {(stress_ratio-1)*100:.1f}%")

        lines.append("")

        # 挠度分析
        lines.append("(2) 挠度分析")
        max_disp = diagnosis.get('max_displacement', 0)
        allowable_disp = diagnosis.get('allowable_displacement', 0)
        disp_ratio = diagnosis.get('displacement_ratio', 0)

        lines.append(f"    最大挠度 f_max = {max_disp:.2f} mm")
        lines.append(f"    容许挠度 [f] = {allowable_disp:.2f} mm")
        lines.append(f"    挠度比 = {disp_ratio:.1%}")

        if disp_ratio < 1.0:
            lines.append(f"    结论: 挠度满足要求")
        else:
            lines.append(f"    结论: [WARNING] 挠度超限 {(disp_ratio-1)*100:.1f}%")

        lines.append("")

        # 综合评价
        is_valid = diagnosis.get('is_valid', False)
        lines.append("(3) 综合评价")
        if is_valid:
            lines.append("    [PASS] 结构设计满足规范要求")
        else:
            lines.append("    [FAIL] 结构设计不满足规范要求")

        in_optimal = diagnosis.get('in_optimal_range', False)
        if in_optimal:
            lines.append("    [OPTIMAL] 设计经济合理")
        else:
            if stress_ratio < 0.6:
                lines.append("    [INFO] 存在优化空间，建议减材优化")
            else:
                lines.append("    [INFO] 设计偏保守或偏激进")

        lines.append("")

        return lines

    def _generate_optimization_history(self, state: Dict[str, Any]) -> List[str]:
        """生成优化历史"""
        opt_history = state.get("optimization_history", [])

        lines = [
            "[四、优化过程]",
            "-"*80,
            ""
        ]

        if not opt_history:
            lines.append("  未进行优化")
            return lines

        lines.append(f"优化迭代次数: {len(opt_history)} 次")
        lines.append("")

        for i, entry in enumerate(opt_history, 1):
            diagnosis = entry.get("diagnosis", {})
            adjustments = entry.get("adjustments", [])

            lines.append(f"[迭代 {i}]")
            lines.append(f"  应力利用率: {diagnosis.get('stress_ratio', 0):.1%}")
            lines.append(f"  挠度利用率: {diagnosis.get('displacement_ratio', 0):.1%}")

            if adjustments:
                lines.append(f"  调整策略:")
                for adj in adjustments:
                    param = adj.get('parameter')
                    direction = "增材" if adj.get("optimization_direction") == "increase" else "减材"
                    ratio = adj.get('adjustment_ratio', 0)
                    lines.append(f"    - {param}: {direction} {ratio:+.1%}")

            lines.append("")

        return lines

    def _generate_economic_evaluation(self, state: Dict[str, Any]) -> List[str]:
        """生成经济性评估"""
        # TODO: 从状态中提取经济性数据
        lines = [
            "[五、经济性评估]",
            "-"*80,
            ""
        ]

        opt_history = state.get("optimization_history", [])
        if not opt_history:
            lines.append("  未进行经济性评估")
            return lines

        # 计算材料变化
        # TODO: 实现详细的经济性分析

        lines.append("  材料用量分析:")
        lines.append("    (基于优化过程)")
        lines.append("")

        return lines

    def _generate_conclusion(self, state: Dict[str, Any]) -> List[str]:
        """生成设计结论"""
        diagnosis = state.get("diagnosis_result", {})

        lines = [
            "[六、设计结论]",
            "-"*80,
            ""
        ]

        is_valid = diagnosis.get('is_valid', False)
        in_optimal = diagnosis.get('in_optimal_range', False)

        if is_valid and in_optimal:
            lines.append("  本设计满足GB 50017-2017规范要求,")
            lines.append("  结构安全可靠，经济性良好，建议采用。")
        elif is_valid:
            lines.append("  本设计满足GB 50017-2017规范要求,")
            lines.append("  但存在优化空间，建议进一步优化。")
        else:
            lines.append("  本设计不满足GB 50017-2017规范要求,")
            lines.append("  需要调整设计参数。")

        lines.append("")

        return lines

    def _generate_appendix(self, state: Dict[str, Any]) -> List[str]:
        """生成附录"""
        lines = [
            "[七、附录]",
            "-"*80,
            ""
        ]

        # CAD图纸
        cad_result = state.get("cad_result")
        if cad_result and cad_result.get('success'):
            files = cad_result.get('files', [])
            if files:
                lines.append("(1) CAD图纸")
                for f in files:
                    lines.append(f"    - {Path(f).name}")
                lines.append("")

        # APDL脚本
        lines.append("(2) APDL计算文件")
        lines.append("    - truss_*.txt (Ansys APDL脚本)")
        lines.append("")

        # 设计依据
        lines.append("(3) 设计依据")
        lines.append("    - GB 50017-2017 钢结构设计规范")
        lines.append("    - GB 50009-2012 建筑结构荷载规范")
        lines.append("")

        lines.append("="*80)
        lines.append("  报告结束")
        lines.append("="*80)

        return lines

    def _generate_report_id(self) -> str:
        """生成报告编号"""
        return datetime.now().strftime("TR-%Y%m%d-%H%M%S")

    def generate_summary(self, state: Dict[str, Any]) -> str:
        """
        生成简要总结（用于控制台输出）

        Args:
            state: 工作流状态

        Returns:
            总结文本
        """
        lines = []

        lines.append("\n" + "="*70)
        lines.append("  设计总结")
        lines.append("="*70)

        # 基本信息
        parsed = state.get("parsed_input", {})
        params = parsed.get("parameters", {})

        truss_type = params.get("truss_type", "N/A")
        span = params.get("span", 0) / 1000
        lines.append(f"\n结构类型: {truss_type}")
        lines.append(f"跨度: {span:.2f} m")

        # 分析结果
        diagnosis = state.get("diagnosis_result", {})
        if diagnosis:
            stress_ratio = diagnosis.get('stress_ratio', 0)
            disp_ratio = diagnosis.get('displacement_ratio', 0)
            is_valid = diagnosis.get('is_valid', False)

            lines.append(f"\n应力利用率: {stress_ratio:.1%}")
            lines.append(f"挠度利用率: {disp_ratio:.1%}")
            lines.append(f"设计状态: {'合格' if is_valid else '不合格'}")

        # 优化信息
        opt_history = state.get("optimization_history", [])
        if opt_history:
            lines.append(f"\n优化迭代: {len(opt_history)} 次")

        lines.append("\n" + "="*70)

        return "\n".join(lines)
