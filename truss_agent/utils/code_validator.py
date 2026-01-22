"""
GB 50017-2017 钢结构设计规范验证器
独立的规范验证模块，可后续迁移到MCP服务器
"""
import sys
from pathlib import Path
from typing import Dict, List, Any

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class GB50017Validator:
    """GB 50017-2017 钢结构设计规范验证器"""

    def __init__(self):
        """初始化验证器"""
        # GB 50017-2017 标准值
        self.STEEL_YIELD_STRENGTH = {
            "Q235": 215,  # MPa
            "Q345": 310,  # MPa
            "Q390": 350,  # MPa
            "Q420": 380,  # MPa
        }

        # 构造要求
        self.HEIGHT_SPAN_RATIO_MIN = 0.1
        self.HEIGHT_SPAN_RATIO_MAX = 0.2
        self.HEIGHT_SPAN_RATIO_RECOMMENDED = (0.1, 0.2)

        # 长细比限值（GB 50017-2017 表5.3.8）
        self.SLENDERNESS_RATIO_LIMITS = {
            "compression": 150,  # 受压杆件
            "tension": 350,      # 受拉杆件
            "both": 200,         # 压弯杆件
        }

        # 最小截面尺寸
        self.MIN_SECTION_AREA = 500  # mm²
        self.MIN_THICKNESS = 3       # mm

        print("[OK] GB50017验证器初始化完成")

    def validate_all(self, params: Dict[str, Any], analysis_result: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        完整的规范验证

        Args:
            params: 桁架参数
            analysis_result: Ansys分析结果（可选）

        Returns:
            问题列表
        """
        issues = []

        # 1. 强度验算（如果有分析结果）
        if analysis_result:
            issues.extend(self.check_strength(params, analysis_result))
            issues.extend(self.check_stiffness(params, analysis_result))

        # 2. 构造要求检查（新增）
        issues.extend(self.check_construction(params))

        # 3. 稳定性检查（新增）
        issues.extend(self.check_stability(params))

        # 4. 材料选用检查
        issues.extend(self.check_material(params))

        return issues

    def check_strength(self, params: Dict[str, Any], analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        强度验算（GB 50017-2017 第5章）

        检查应力是否超过材料强度设计值
        """
        issues = []

        max_stress = analysis_result.get("max_stress", 0)
        material = params.get("material", {})
        material_name = material.get("name", "steel")

        # 确定强度设计值
        if material_name in self.STEEL_YIELD_STRENGTH:
            strength_limit = self.STEEL_YIELD_STRENGTH[material_name]
        else:
            # 默认使用Q235
            strength_limit = self.STEEL_YIELD_STRENGTH["Q235"]

        if max_stress > strength_limit:
            excess = (max_stress / strength_limit - 1) * 100
            issues.append({
                "type": "stress_exceeded",
                "code_reference": "GB 50017-2017 第5.1.1条",
                "description": f"应力超限 {excess:.1f}%",
                "actual_value": max_stress,
                "allowed_value": strength_limit,
                "ratio": max_stress / strength_limit,
                "excess_percentage": excess,
                "severity": self._classify_severity(excess),
                "suggestion": "增大截面面积或提高材料强度等级"
            })

        return issues

    def check_stiffness(self, params: Dict[str, Any], analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        刚度验算（GB 50017-2017 附录A）

        检查挠度是否超过限值 L/250
        """
        issues = []

        max_displacement = analysis_result.get("max_displacement", 0)
        span = params.get("span", 0)

        if span > 0:
            deflection_limit = span / 250.0  # GB 50017-2017 附录A
            if max_displacement > deflection_limit:
                excess = (max_displacement / deflection_limit - 1) * 100
                issues.append({
                    "type": "displacement_exceeded",
                    "code_reference": "GB 50017-2017 附录A.0.1",
                    "description": f"挠度超限 {excess:.1f}%",
                    "actual_value": max_displacement,
                    "allowed_value": deflection_limit,
                    "ratio": max_displacement / deflection_limit,
                    "excess_percentage": excess,
                    "severity": self._classify_severity(excess),
                    "suggestion": "增加桁架高度或增大截面面积"
                })

        return issues

    def check_construction(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        构造要求检查（GB 50017-2017 第7章，支持2D和3D桁架 - Phase 5扩展）

        包括：
        1. 高跨比
        2. 长细比
        3. 最小截面尺寸
        4. 长宽比（仅3D桁架 - Phase 5新增）
        """
        issues = []

        # 1. 高跨比检查（GB 50017-2017 第7.1.2条）
        issues.extend(self._check_height_span_ratio(params))

        # 2. 长细比检查（GB 50017-2017 第5.3.8条）
        issues.extend(self._check_slenderness_ratio(params))

        # 3. 最小截面尺寸检查
        issues.extend(self._check_minimum_dimensions(params))

        # 4. 长宽比检查（仅3D桁架 - Phase 5新增）
        from workflows.state import is_3d_truss
        if is_3d_truss(params):
            issues.extend(self._check_aspect_ratio_3d(params))

        return issues

    def _check_height_span_ratio(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        检查高跨比（支持2D和3D桁架 - Phase 5扩展）

        2D桁架: height / span
        3D桁架: height / max(span_x, span_y)
        """
        issues = []
        from workflows.state import is_3d_truss

        height = params.get("height", 0)

        # 判断是否为3D桁架，确定有效跨度
        if is_3d_truss(params):
            # 3D桁架：取较大跨度
            span_x = params.get("span_x", params.get("span", 0))
            span_y = params.get("span_y", 0)
            span = max(span_x, span_y)
            truss_dimension = "3D"
        else:
            # 2D桁架
            span = params.get("span", 0)
            truss_dimension = "2D"

        if span > 0 and height > 0:
            ratio = height / span

            # 3D桁架的高跨比建议范围不同（一般为1/10到1/20）
            if is_3d_truss(params):
                # 网架建议高跨比 1/15 左右 (0.05-0.10)
                ratio_min = 0.05
                ratio_max = 0.10
                ratio_recommended = 1/15
            else:
                # 2D桁架建议高跨比 1/4 到 1/5 (0.20-0.25)
                ratio_min = self.HEIGHT_SPAN_RATIO_MIN
                ratio_max = self.HEIGHT_SPAN_RATIO_MAX
                ratio_recommended = 0.20

            # 判断是否在建议范围内
            if ratio < ratio_min or ratio > ratio_max:
                # 计算偏离程度
                if ratio < ratio_min:
                    deviation = (ratio_min / ratio - 1) * 100
                    direction = "偏低"
                    suggestion = f"建议增加桁架高度至{span * ratio_min:.0f}mm以上（推荐{span * ratio_recommended:.0f}mm）"
                else:
                    deviation = (ratio / ratio_max - 1) * 100
                    direction = "偏高"
                    suggestion = f"建议降低桁架高度至{span * ratio_max:.0f}mm以下（推荐{span * ratio_recommended:.0f}mm）"

                # 根据偏离程度确定严重性
                if deviation < 50:
                    severity = "minor"
                elif deviation < 200:
                    severity = "moderate"
                else:
                    severity = "severe"

                # 3D桁架的描述
                if is_3d_truss(params):
                    span_desc = f"max(span_x={params.get('span_x', 0)}, span_y={params.get('span_y', 0)})={span}"
                else:
                    span_desc = f"span={span}"

                issues.append({
                    "type": "height_span_ratio_out_of_range",
                    "code_reference": "GB 50017-2017 第7.1.2条（建议值）",
                    "description": f"{truss_dimension}桁架高跨比{ratio:.3f}{direction}，不在建议范围{ratio_min:.2f}-{ratio_max:.2f}内",
                    "actual_value": ratio,
                    "recommended_min": ratio_min,
                    "recommended_max": ratio_max,
                    "deviation_percentage": deviation,
                    "severity": severity,
                    "suggestion": suggestion,
                    "span_info": span_desc,
                    "height": height,
                    "effective_span": span,
                    "truss_dimension": truss_dimension
                })

        return issues

    def _check_slenderness_ratio(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """检查长细比（GB 50017-2017 表5.3.8）"""
        issues = []

        # 计算长细比 λ = l/i
        # l: 计算长度，i: 回转半径
        # 简化计算：对于圆管 i ≈ 0.35 * d (d为直径)

        section = params.get("section", {})
        area = section.get("area", 0)
        outer_diameter = section.get("outer_diameter", 60)

        # 估算回转半径（简化）
        if area > 0:
            # 对于圆管: i ≈ 0.35 * d
            radius_of_gyration = 0.35 * outer_diameter

            # 计算杆件长度（简化：取桁架节间长度）
            span = params.get("span", 0)
            segments = params.get("segments", 4)
            member_length = span / segments if segments > 0 else span

            if radius_of_gyration > 0:
                slenderness_ratio = member_length / radius_of_gyration

                # 检查是否超过限值
                # 假设为受压杆件（保守）
                limit = self.SLENDERNESS_RATIO_LIMITS["compression"]

                if slenderness_ratio > limit:
                    excess = (slenderness_ratio / limit - 1) * 100
                    issues.append({
                        "type": "slenderness_ratio_exceeded",
                        "code_reference": "GB 50017-2017 表5.3.8",
                        "description": f"长细比{slenderness_ratio:.1f}超过限值{limit}",
                        "actual_value": slenderness_ratio,
                        "allowed_value": limit,
                        "excess_percentage": excess,
                        "severity": self._classify_severity(excess),
                        "suggestion": "增大截面尺寸或减小杆件长度"
                    })

        return issues

    def _check_minimum_dimensions(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """检查最小截面尺寸"""
        issues = []

        section = params.get("section", {})
        area = section.get("area", 0)
        thickness = section.get("thickness", 0)

        # 检查最小截面面积
        if 0 < area < self.MIN_SECTION_AREA:
            issues.append({
                "type": "section_area_too_small",
                "code_reference": "GB 50017-2017 第7.4.1条",
                "description": f"截面面积{area:.0f}mm^2小于最小值{self.MIN_SECTION_AREA}mm^2",
                "actual_value": area,
                "minimum_value": self.MIN_SECTION_AREA,
                "severity": "moderate",
                "suggestion": f"增大截面面积至{self.MIN_SECTION_AREA}mm^2以上"
            })

        # 检查最小厚度
        if 0 < thickness < self.MIN_THICKNESS:
            issues.append({
                "type": "thickness_too_small",
                "code_reference": "GB 50017-2017 第7.4.2条",
                "description": f"壁厚{thickness:.1f}mm小于最小值{self.MIN_THICKNESS}mm",
                "actual_value": thickness,
                "minimum_value": self.MIN_THICKNESS,
                "severity": "moderate",
                "suggestion": f"增大壁厚至{self.MIN_THICKNESS}mm以上"
            })

        return issues

    def _check_aspect_ratio_3d(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Check aspect ratio for 3D truss (GB 50017-2017)

        For 3D space truss, the length-to-width ratio (aspect ratio) should
        generally be less than 2.0 to ensure structural efficiency and stability.

        Args:
            params: Truss parameters dictionary

        Returns:
            List of validation issues
        """
        issues = []

        span_x = params.get("span_x", 0)
        span_y = params.get("span_y", 0)

        if span_x <= 0 or span_y <= 0:
            return issues

        # Calculate aspect ratio (longer / shorter)
        aspect_ratio = max(span_x, span_y) / min(span_x, span_y)

        # Recommended limit
        RECOMMENDED_MAX_ASPECT_RATIO = 2.0

        if aspect_ratio > RECOMMENDED_MAX_ASPECT_RATIO:
            excess_percentage = (aspect_ratio - RECOMMENDED_MAX_ASPECT_RATIO) / RECOMMENDED_MAX_ASPECT_RATIO * 100
            severity = self._classify_severity(excess_percentage)

            issues.append({
                "type": "aspect_ratio_exceeded",
                "description": f"3D truss aspect ratio {aspect_ratio:.2f} exceeds recommended limit {RECOMMENDED_MAX_ASPECT_RATIO}",
                "current_value": aspect_ratio,
                "limit": RECOMMENDED_MAX_ASPECT_RATIO,
                "severity": severity,
                "suggestion": f"Reduce aspect ratio to below {RECOMMENDED_MAX_ASPECT_RATIO} for better structural efficiency"
            })

        return issues

    def check_stability(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        稳定性检查（GB 50017-2017 第5.2章）

        简化检查，主要关注：
        1. 压杆稳定性
        2. 平面外稳定性
        """
        issues = []

        # 当前为简化实现，主要通过长细比控制
        # 更详细的稳定性验算需要结合内力分析

        return issues

    def check_material(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """材料选用检查"""
        issues = []

        material = params.get("material", {})
        material_name = material.get("name", "steel")

        # 检查材料牌号是否在支持范围内
        if material_name not in ["steel"] and material_name not in self.STEEL_YIELD_STRENGTH:
            issues.append({
                "type": "unsupported_material",
                "description": f"材料{material_name}不在支持的材料牌号范围内",
                "severity": "minor",
                "suggestion": f"建议使用Q235、Q345、Q390或Q420钢材"
            })

        return issues

    def _classify_severity(self, excess_percentage: float) -> str:
        """
        根据超限程度分类严重性

        Args:
            excess_percentage: 超限百分比

        Returns:
            严重性等级: minor/moderate/severe/critical
        """
        if excess_percentage < 10:
            return "minor"
        elif excess_percentage < 50:
            return "moderate"
        elif excess_percentage < 100:
            return "severe"
        else:
            return "critical"

    def generate_report(self, issues: List[Dict[str, Any]]) -> str:
        """
        生成规范验证报告

        Args:
            issues: 问题列表

        Returns:
            格式化的报告文本
        """
        if not issues:
            return "[OK] 所有规范检查通过"

        report = []
        report.append("=" * 70)
        report.append("GB 50017-2017 规范验证报告")
        report.append("=" * 70)
        report.append(f"\n发现 {len(issues)} 个问题:\n")

        for i, issue in enumerate(issues, 1):
            report.append(f"{i}. {issue.get('description', '')}")
            if "code_reference" in issue:
                report.append(f"   规范依据: {issue['code_reference']}")
            if "severity" in issue:
                report.append(f"   严重性: {issue['severity']}")
            if "suggestion" in issue:
                report.append(f"   建议: {issue['suggestion']}")
            report.append("")

        return "\n".join(report)


# 便捷函数
def validate_design(params: Dict[str, Any], analysis_result: Dict[str, Any] = None) -> List[Dict[str, Any]]:
    """
    便捷的设计验证函数

    Args:
        params: 桁架参数
        analysis_result: Ansys分析结果（可选）

    Returns:
        问题列表
    """
    validator = GB50017Validator()
    return validator.validate_all(params, analysis_result)


class DesignQualityScorer:
    """
    设计质量评分系统 (Design Quality Score, DQS)

    评分范围: 0-100分
    - 安全性评分: 60分 (强度25分 + 刚度25分 + 构造10分)
    - 经济性评分: 40分 (材料利用率25分 + 用钢效率15分)

    借鉴FrameMARL的思路,使用标准化指标 x = 实际值/允许值
    """

    def __init__(self):
        """初始化评分器"""
        # 安全性评分权重
        self.WEIGHT_SAFETY = 60  # 总分60
        self.WEIGHT_STRENGTH = 25  # 强度25分
        self.WEIGHT_STIFFNESS = 25  # 刚度25分
        self.WEIGHT_CONSTRUCTION = 10  # 构造10分

        # 经济性评分权重
        self.WEIGHT_ECONOMY = 40  # 总分40
        self.WEIGHT_MATERIAL_UTIL = 25  # 材料利用率25分
        self.WEIGHT_STEEL_EFFICIENCY = 15  # 用钢效率15分

        # 最优应力比范围 (应力/强度限值) - v2.2.0优化
        # 卓越区间: 0.80-0.87, 优秀区间: 0.75-0.80 和 0.87-0.92
        self.EXCELLENT_STRESS_RATIO_MIN = 0.80
        self.EXCELLENT_STRESS_RATIO_MAX = 0.87
        self.GOOD_STRESS_RATIO_LOW_MIN = 0.75
        self.GOOD_STRESS_RATIO_HIGH_MAX = 0.92

        # 最优挠度比范围 (挠度/挠度限值) - v2.2.0优化
        # 卓越区间: 0.83-0.90, 优秀区间: 0.78-0.83 和 0.90-0.95
        self.EXCELLENT_DEFLECTION_RATIO_MIN = 0.83
        self.EXCELLENT_DEFLECTION_RATIO_MAX = 0.90
        self.GOOD_DEFLECTION_RATIO_LOW_MIN = 0.78
        self.GOOD_DEFLECTION_RATIO_HIGH_MAX = 0.95

        # 用钢效率基准值 (kg/m²)
        self.STEEL_EFFICIENCY_BASELINE = 30  # 每平方米用钢量基准

        print("[OK] DQS评分器初始化完成")

    def _calculate_score_curve(self, value: float,
                               excellent_min: float, excellent_max: float,
                               good_low_min: float, good_high_max: float,
                               max_score: float) -> float:
        """
        通用评分曲线函数 (v2.2.0新增)

        评分规则:
        - 卓越区间 [excellent_min, excellent_max]: 92-100分
        - 优秀区间 [good_low_min, excellent_min) 和 (excellent_max, good_high_max]: 85-92分
        - 良好区间及以外: 逐渐降低

        Args:
            value: 当前值
            excellent_min: 卓越区间下限
            excellent_max: 卓越区间上限
            good_low_min: 优秀区间下限(低侧)
            good_high_max: 优秀区间上限(高侧)
            max_score: 该项满分

        Returns:
            得分 (0-max_score)
        """
        # 卓越区间: 92-100%得分,峰值在中心
        if excellent_min <= value <= excellent_max:
            center = (excellent_min + excellent_max) / 2
            distance_from_center = abs(value - center)
            max_distance = (excellent_max - excellent_min) / 2

            # 在中心得满分,向两端线性下降到92%
            if max_distance > 0:
                score_ratio = 1.0 - 0.08 * (distance_from_center / max_distance)
            else:
                score_ratio = 1.0
            return max_score * score_ratio

        # 优秀区间-低侧: 85-92%得分
        elif good_low_min <= value < excellent_min:
            ratio = (value - good_low_min) / (excellent_min - good_low_min)
            score_ratio = 0.85 + 0.07 * ratio  # 从85%线性增长到92%
            return max_score * score_ratio

        # 优秀区间-高侧: 85-92%得分
        elif excellent_max < value <= good_high_max:
            ratio = 1 - (value - excellent_max) / (good_high_max - excellent_max)
            score_ratio = 0.85 + 0.07 * ratio  # 从92%线性下降到85%
            return max_score * score_ratio

        # 良好区间及以外: 逐渐降低
        elif value < good_low_min:
            # 低于良好区间
            if value >= good_low_min * 0.9:
                # 90-100%良好下限: 70-85%得分
                ratio = value / good_low_min
                score_ratio = 0.70 + 0.15 * (ratio - 0.9) / 0.1
            elif value >= good_low_min * 0.8:
                # 80-90%良好下限: 50-70%得分
                ratio = value / good_low_min
                score_ratio = 0.50 + 0.20 * (ratio - 0.8) / 0.1
            elif value >= good_low_min * 0.7:
                # 70-80%良好下限: 25-50%得分
                ratio = value / good_low_min
                score_ratio = 0.25 + 0.25 * (ratio - 0.7) / 0.1
            else:
                # <70%良好下限: 0-25%得分
                ratio = min(value / (good_low_min * 0.7), 1.0)
                score_ratio = 0.25 * ratio
            return max_score * score_ratio

        elif value > good_high_max:
            # 高于良好区间
            # 对于应力比和挠度比,超过上限应快速下降
            if value <= good_high_max * 1.05:
                # 100-105%良好上限: 70-85%得分
                ratio = 1 - (value - good_high_max) / (good_high_max * 0.05)
                score_ratio = 0.70 + 0.15 * ratio
            elif value <= good_high_max * 1.10:
                # 105-110%良好上限: 40-70%得分
                ratio = 1 - (value - good_high_max * 1.05) / (good_high_max * 0.05)
                score_ratio = 0.40 + 0.30 * ratio
            elif value <= 1.0:
                # 110%-100% (挠度比限值内): 10-40%得分
                ratio = 1 - (value - good_high_max * 1.10) / (1.0 - good_high_max * 1.10)
                score_ratio = 0.10 + 0.30 * ratio
            else:
                # 超过100% (超限): 0分
                score_ratio = 0
            return max_score * score_ratio

        else:
            # 理论上不应到达这里
            return max_score * 0.60

    def calculate_dqs(self, params: Dict[str, Any], analysis_result: Dict[str, Any],
                      issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算设计质量评分 (DQS)

        Args:
            params: 桁架参数
            analysis_result: Ansys分析结果
            issues: GB50017验证问题列表

        Returns:
            DQS评分详情字典
        """
        # 初始化评分结果
        dqs_result = {
            "total_score": 0.0,
            "safety_score": 0.0,
            "economy_score": 0.0,
            "breakdown": {},
            "grade": "",
            "pass": False
        }

        # 1. 安全性评分 (60分)
        safety_breakdown = self._calculate_safety_score(params, analysis_result, issues)
        dqs_result["safety_score"] = safety_breakdown["total"]
        dqs_result["breakdown"]["safety"] = safety_breakdown

        # 2. 经济性评分 (40分)
        economy_breakdown = self._calculate_economy_score(params, analysis_result)
        dqs_result["economy_score"] = economy_breakdown["total"]
        dqs_result["breakdown"]["economy"] = economy_breakdown

        # 3. 总分
        dqs_result["total_score"] = dqs_result["safety_score"] + dqs_result["economy_score"]

        # 4. 评级
        dqs_result["grade"] = self._get_grade(dqs_result["total_score"])

        # 5. 判断是否通过 (60分及格)
        dqs_result["pass"] = dqs_result["total_score"] >= 60

        return dqs_result

    def _calculate_safety_score(self, params: Dict[str, Any], analysis_result: Dict[str, Any],
                                issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算安全性评分 (总分60)

        包括:
        - 强度评分 (25分)
        - 刚度评分 (25分)
        - 构造评分 (10分)
        """
        breakdown = {
            "total": 0.0,
            "strength": 0.0,
            "stiffness": 0.0,
            "construction": 0.0
        }

        # 1. 强度评分 (25分)
        breakdown["strength"] = self._score_strength(params, analysis_result)

        # 2. 刚度评分 (25分)
        breakdown["stiffness"] = self._score_stiffness(params, analysis_result)

        # 3. 构造评分 (10分)
        breakdown["construction"] = self._score_construction(params, issues)

        # 总分
        breakdown["total"] = breakdown["strength"] + breakdown["stiffness"] + breakdown["construction"]

        return breakdown

    def _score_strength(self, params: Dict[str, Any], analysis_result: Dict[str, Any]) -> float:
        """
        强度评分 (25分) - v2.2.0优化

        评分规则:
        - x = 应力/强度限值
        - 卓越区间 [0.80, 0.87]: 92-100%得分 (23-25分)
        - 优秀区间 [0.75, 0.80) 和 (0.87, 0.92]: 85-92%得分 (21.25-23分)
        - 良好区间及以外: 逐渐降低
        - x > 1.00: 0分 (超限,不合格)
        """
        max_stress = analysis_result.get("max_stress", 0)
        material = params.get("material", {})
        material_name = material.get("name", "steel")

        # 获取强度限值
        validator = GB50017Validator()
        if material_name in validator.STEEL_YIELD_STRENGTH:
            strength_limit = validator.STEEL_YIELD_STRENGTH[material_name]
        else:
            strength_limit = validator.STEEL_YIELD_STRENGTH["Q235"]

        if strength_limit == 0:
            return 0.0

        # 计算应力比 x
        x = max_stress / strength_limit

        # 使用通用评分曲线函数
        score = self._calculate_score_curve(
            value=x,
            excellent_min=self.EXCELLENT_STRESS_RATIO_MIN,
            excellent_max=self.EXCELLENT_STRESS_RATIO_MAX,
            good_low_min=self.GOOD_STRESS_RATIO_LOW_MIN,
            good_high_max=self.GOOD_STRESS_RATIO_HIGH_MAX,
            max_score=25.0
        )

        return round(score, 2)

    def _score_stiffness(self, params: Dict[str, Any], analysis_result: Dict[str, Any]) -> float:
        """
        刚度评分 (25分) - v2.2.0优化

        评分规则:
        - x = 挠度/挠度限值
        - 卓越区间 [0.83, 0.90]: 92-100%得分 (23-25分)
        - 优秀区间 [0.78, 0.83) 和 (0.90, 0.95]: 85-92%得分 (21.25-23分)
        - 良好区间及以外: 逐渐降低
        - x > 1.00: 0分 (超限,不合格)
        支持2D平面桁架和3D空间桁架
        """
        max_displacement = analysis_result.get("max_displacement", 0)

        # 获取跨度 (兼容2D和3D)
        truss_type = params.get("truss_type", "plane")
        if truss_type == "space":
            # 3D桁架: 使用较大的跨度
            span_x = params.get("span_x", 0)
            span_y = params.get("span_y", 0)
            span = max(span_x, span_y)
        else:
            # 2D平面桁架
            span = params.get("span", 0)

        if span == 0:
            return 0.0

        deflection_limit = span / 250.0  # GB 50017-2017 附录A

        if deflection_limit == 0:
            return 0.0

        # 计算挠度比 x
        x = max_displacement / deflection_limit

        # 使用通用评分曲线函数
        score = self._calculate_score_curve(
            value=x,
            excellent_min=self.EXCELLENT_DEFLECTION_RATIO_MIN,
            excellent_max=self.EXCELLENT_DEFLECTION_RATIO_MAX,
            good_low_min=self.GOOD_DEFLECTION_RATIO_LOW_MIN,
            good_high_max=self.GOOD_DEFLECTION_RATIO_HIGH_MAX,
            max_score=25.0
        )

        return round(score, 2)

    def _score_construction(self, params: Dict[str, Any], issues: List[Dict[str, Any]]) -> float:
        """
        构造评分 (10分)

        评分规则:
        - 无构造问题: 10分
        - 有轻微问题 (minor): 每个扣1分
        - 有中等问题 (moderate): 每个扣2分
        - 有严重问题 (severe/critical): 每个扣3分
        """
        score = 10.0

        # 统计构造相关问题
        construction_issues = [
            issue for issue in issues
            if issue.get("type") in [
                "height_span_ratio_out_of_range",
                "slenderness_ratio_exceeded",
                "section_area_too_small",
                "thickness_too_small",
                "aspect_ratio_exceeded"
            ]
        ]

        # 根据严重性扣分
        for issue in construction_issues:
            severity = issue.get("severity", "minor")
            if severity == "minor":
                score -= 1
            elif severity == "moderate":
                score -= 2
            elif severity in ["severe", "critical"]:
                score -= 3

        return max(0.0, score)

    def _calculate_economy_score(self, params: Dict[str, Any],
                                 analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算经济性评分 (总分40)

        包括:
        - 材料利用率评分 (25分) - 综合应力比和挠度比
        - 用钢效率评分 (15分) - 单位面积用钢量
        """
        breakdown = {
            "total": 0.0,
            "material_utilization": 0.0,
            "steel_efficiency": 0.0
        }

        # 1. 材料利用率评分 (25分)
        breakdown["material_utilization"] = self._score_material_utilization(params, analysis_result)

        # 2. 用钢效率评分 (15分)
        breakdown["steel_efficiency"] = self._score_steel_efficiency(params)

        # 总分
        breakdown["total"] = breakdown["material_utilization"] + breakdown["steel_efficiency"]

        return breakdown

    def _score_material_utilization(self, params: Dict[str, Any],
                                   analysis_result: Dict[str, Any]) -> float:
        """
        材料利用率评分 (25分)

        综合考虑应力利用率和刚度利用率:
        - 利用率 = (应力比 + 挠度比) / 2
        - 利用率越接近0.85,分数越高

        支持2D平面桁架和3D空间桁架
        """
        max_stress = analysis_result.get("max_stress", 0)
        max_displacement = analysis_result.get("max_displacement", 0)

        material = params.get("material", {})
        material_name = material.get("name", "steel")

        # 获取跨度 (兼容2D和3D)
        from workflows.state import is_3d_truss
        if is_3d_truss(params):
            # 3D桁架: 使用较大的跨度
            span_x = params.get("span_x", 0)
            span_y = params.get("span_y", 0)
            span = max(span_x, span_y)
        else:
            # 2D平面桁架
            span = params.get("span", 0)

        # 获取限值
        validator = GB50017Validator()
        if material_name in validator.STEEL_YIELD_STRENGTH:
            strength_limit = validator.STEEL_YIELD_STRENGTH[material_name]
        else:
            strength_limit = validator.STEEL_YIELD_STRENGTH["Q235"]

        if span == 0 or strength_limit == 0:
            return 0.0

        deflection_limit = span / 250.0

        # 计算利用率
        stress_ratio = max_stress / strength_limit if strength_limit > 0 else 0
        deflection_ratio = max_displacement / deflection_limit if deflection_limit > 0 else 0

        avg_utilization = (stress_ratio + deflection_ratio) / 2

        # 最优利用率目标: 0.85
        target = 0.85

        if avg_utilization > 1.0:
            # 超限,0分
            score = 0.0
        else:
            # 距离目标越近,分数越高
            deviation = abs(avg_utilization - target)
            score = 25 * (1 - deviation / target)
            score = max(0, score)

        return round(score, 2)

    def _score_steel_efficiency(self, params: Dict[str, Any]) -> float:
        """
        用钢效率评分 (15分)

        评分规则:
        - 计算单位面积用钢量 (kg/m²)
        - 与基准值30 kg/m²比较
        - 用钢量越少,分数越高

        支持2D平面桁架和3D空间桁架
        """
        section = params.get("section", {})
        area = section.get("area", 0)  # mm²
        height = params.get("height", 0)  # mm

        # 获取跨度 (兼容2D和3D)
        from workflows.state import is_3d_truss
        if is_3d_truss(params):
            # 3D桁架: 使用span_x和span_y
            span_x = params.get("span_x", 0)  # mm
            span_y = params.get("span_y", 0)  # mm
            segments_x = params.get("segments_x", 4)
            segments_y = params.get("segments_y", 4)

            if span_x == 0 or span_y == 0 or height == 0 or area == 0:
                return 0.0

            # 3D桁架简化估算
            # 上下弦: 沿x和y方向
            top_bottom_length = 2 * (span_x * (segments_y + 1) + span_y * (segments_x + 1))
            # 腹杆: 简化估算
            web_count = segments_x * segments_y * 4  # 每个网格4根腹杆
            avg_web_length = ((span_x/segments_x)**2 + (span_y/segments_y)**2 + height**2)**0.5
            web_length = web_count * avg_web_length
            total_length = top_bottom_length + web_length

            # 覆盖面积
            covered_area = span_x * span_y / 1e6  # m²
        else:
            # 2D平面桁架
            span = params.get("span", 0)  # mm
            segments = params.get("segments", 4)

            if span == 0 or height == 0 or area == 0:
                return 0.0

            # 上弦 + 下弦 + 腹杆
            top_bottom_length = 2 * span  # 上下弦
            web_length = segments * 2 * ((span/segments)**2 + height**2)**0.5  # 腹杆
            total_length = top_bottom_length + web_length  # mm

            # 覆盖面积
            covered_area = span * span / 1e6  # m²

        # 计算总重量 (钢密度7850 kg/m³)
        volume = area * total_length  # mm³
        weight = volume * 7.85e-9  # kg

        # 单位面积用钢量
        steel_per_area = weight / covered_area  # kg/m²

        # 评分: 基准值30 kg/m²,越低越好
        if steel_per_area <= self.STEEL_EFFICIENCY_BASELINE:
            score = 15.0
        else:
            # 超过基准值,线性降分
            excess_ratio = (steel_per_area - self.STEEL_EFFICIENCY_BASELINE) / self.STEEL_EFFICIENCY_BASELINE
            score = 15 * (1 - excess_ratio)
            score = max(0, score)

        return round(score, 2)

    def _get_grade(self, total_score: float) -> str:
        """
        根据总分评级

        评级标准:
        - A (优秀): 85-100分
        - B (良好): 70-84分
        - C (合格): 60-69分
        - D (不合格): <60分
        """
        if total_score >= 85:
            return "A (优秀)"
        elif total_score >= 70:
            return "B (良好)"
        elif total_score >= 60:
            return "C (合格)"
        else:
            return "D (不合格)"

    def generate_dqs_report(self, dqs_result: Dict[str, Any]) -> str:
        """
        生成DQS评分报告

        Args:
            dqs_result: DQS评分结果

        Returns:
            格式化的报告文本
        """
        report = []
        report.append("=" * 70)
        report.append("设计质量评分 (Design Quality Score, DQS)")
        report.append("=" * 70)
        report.append(f"\n总分: {dqs_result['total_score']:.2f} / 100")
        report.append(f"评级: {dqs_result['grade']}")
        report.append(f"状态: {'通过' if dqs_result['pass'] else '不通过'}")
        report.append("\n" + "-" * 70)

        # 安全性评分
        safety = dqs_result["breakdown"]["safety"]
        report.append(f"\n安全性评分: {safety['total']:.2f} / 60")
        report.append(f"  - 强度评分: {safety['strength']:.2f} / 25")
        report.append(f"  - 刚度评分: {safety['stiffness']:.2f} / 25")
        report.append(f"  - 构造评分: {safety['construction']:.2f} / 10")

        # 经济性评分
        economy = dqs_result["breakdown"]["economy"]
        report.append(f"\n经济性评分: {economy['total']:.2f} / 40")
        report.append(f"  - 材料利用率: {economy['material_utilization']:.2f} / 25")
        report.append(f"  - 用钢效率: {economy['steel_efficiency']:.2f} / 15")

        report.append("\n" + "=" * 70)

        return "\n".join(report)


# 便捷函数
def calculate_design_quality_score(params: Dict[str, Any], analysis_result: Dict[str, Any],
                                   issues: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    便捷的DQS计算函数

    Args:
        params: 桁架参数
        analysis_result: Ansys分析结果
        issues: GB50017验证问题列表

    Returns:
        DQS评分结果
    """
    scorer = DesignQualityScorer()
    return scorer.calculate_dqs(params, analysis_result, issues)


if __name__ == "__main__":
    # 测试示例
    print("GB 50017-2017 规范验证器测试\n")

    test_params = {
        "truss_type": "plane",
        "span": 12000,      # 12米
        "height": 16000,    # 16米（高跨比1.33，超标）
        "segments": 6,
        "material": {
            "name": "steel"
        },
        "section": {
            "area": 1311,
            "outer_diameter": 60,
            "thickness": 5
        }
    }

    test_analysis = {
        "max_stress": 80,
        "max_displacement": 46
    }

    validator = GB50017Validator()
    issues = validator.validate_all(test_params, test_analysis)

    print(validator.generate_report(issues))
    print(f"\n总共发现 {len(issues)} 个问题")

    # 测试DQS评分
    print("\n" + "=" * 70)
    print("DQS评分测试")
    print("=" * 70)

    scorer = DesignQualityScorer()
    dqs_result = scorer.calculate_dqs(test_params, test_analysis, issues)
    print(scorer.generate_dqs_report(dqs_result))
