"""
Parameter Optimization Node for Phase 3
参数优化节点 - 根据诊断结果自动调整设计参数
"""
import sys
from pathlib import Path
from typing import Dict, Any, List
import copy

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.state import TrussDesignState, add_log
from utils.error_handler import global_error_handler, OptimizationError, ErrorSeverity


class OptimizationNode:
    """参数优化节点 - Phase 3.2"""

    def __init__(self):
        """初始化优化节点"""
        self.max_adjustment_ratio = 1.0  # 单次最大调整幅度：100%（提高以应对严重超限）
        self.min_adjustment_ratio = 0.05  # 最小调整幅度：5%

        # Phase 3.3: 经济性优化配置
        self.target_utilization_min = 0.75  # 目标利用率下限
        self.target_utilization_max = 0.90  # 目标利用率上限
        self.max_reduction_ratio = 0.25  # 单次最大减材幅度：25%
        self.min_reduction_ratio = 0.05  # 最小减材幅度：5%

        print("[OK] 优化节点初始化完成")
        print(f"[INFO] 增材范围: +{self.min_adjustment_ratio*100:.0f}% ~ +{self.max_adjustment_ratio*100:.0f}%")
        print(f"[INFO] 减材范围: -{self.min_reduction_ratio*100:.0f}% ~ -{self.max_reduction_ratio*100:.0f}%")

    def optimize(self, state: TrussDesignState) -> TrussDesignState:
        """
        根据诊断结果优化参数

        功能：
        1. 读取诊断结果，识别问题
        2. 根据问题类型确定调整策略
        3. 根据超限程度和严重性计算调整幅度
        4. 更新桁架参数
        5. 记录优化历史
        6. 增加迭代计数
        7. 设置next_action为"analyze"（重新分析）

        Args:
            state: 当前工作流状态

        Returns:
            更新后的状态
        """
        print("\n" + "="*70)
        print("[OPTIMIZATION] 参数优化节点 - Phase 3.2")
        print("="*70)

        state = add_log(state, "开始参数优化")

        try:
            # 1. 获取诊断结果
            diagnosis = state.get("diagnosis_result")

            if not diagnosis:
                print("[ERROR] 无诊断结果，无法优化")
                state["error_message"] = "缺少诊断结果"
                state["next_action"] = "error"
                return state

            # Phase 3.3: 区分安全性合格和经济性优化
            is_valid = diagnosis.get("is_valid")
            has_optimization_potential = diagnosis.get("has_optimization_potential", False)

            if is_valid and not has_optimization_potential:
                print("[INFO] 设计已达最优状态，无需优化")
                state["next_action"] = "generate_cad"
                return state

            if is_valid and has_optimization_potential:
                print("[INFO] 设计合格，但有经济性优化空间，将进行减材优化")

            # 2. 获取当前参数
            current_params = state["truss_params"]
            iteration_count = state.get("iteration_count", 0)

            print(f"\n[INFO] 当前迭代: {iteration_count + 1}/{state.get('max_iterations', 3)}")
            print(f"[INFO] 发现问题数: {diagnosis.get('problem_count', 0)}")

            # 3. 备份原始参数到历史记录 (v2.1.2: 添加DQS记录)
            history_entry = {
                "iteration": iteration_count,
                "params_before": copy.deepcopy(current_params),
                "diagnosis": {
                    "is_valid": diagnosis.get("is_valid"),
                    "problems": diagnosis.get("problems", []),
                    "stress_ratio": diagnosis.get("stress_ratio", 0),
                    "displacement_ratio": diagnosis.get("displacement_ratio", 0),
                    # v2.1.2: 保存DQS分数用于历史追踪
                    "dqs": diagnosis.get("dqs", {}),
                    "dqs_result": diagnosis.get("dqs_result", {})
                }
            }

            # 4. 分析问题并确定调整策略
            problems = diagnosis.get("problems", [])
            adjustments = self._determine_adjustments(problems, current_params)

            if not adjustments:
                print("[WARNING] 无法确定调整策略")
                state["next_action"] = "generate_cad"
                return state

            # 5. 应用调整
            new_params = self._apply_adjustments(current_params, adjustments)

            # 6. 打印调整详情
            self._print_adjustment_summary(current_params, new_params, adjustments)

            # 7. 更新状态
            history_entry["params_after"] = copy.deepcopy(new_params)
            history_entry["adjustments"] = adjustments

            state["truss_params"] = new_params
            state["iteration_count"] = iteration_count + 1
            state["optimization_history"].append(history_entry)
            state["next_action"] = "analyze"  # 重新分析

            state = add_log(state, f"优化完成: 迭代{iteration_count + 1}")

            print(f"\n[OK] 参数优化完成，将重新分析")

        except Exception as e:
            print(f"\n[ERROR] 优化出错: {e}")

            # 使用全局错误处理器
            error_context = "Optimization Node Execution"
            opt_error = OptimizationError(
                message=f"参数优化失败: {str(e)}",
                severity=ErrorSeverity.ERROR,
                recoverable=False,
                suggestions=["检查诊断结果有效性", "验证参数调整策略", "查看优化历史记录"],
                details={"diagnosis": state.get("diagnosis_result"), "params": state.get("truss_params")}
            )
            handled_result = global_error_handler.handle_error(opt_error, error_context, state=state)

            state["error_message"] = str(e)
            state["error_details"] = handled_result.get("error", {})
            state["next_action"] = "error"
            state = add_log(state, f"优化出错: {e}")

        return state

    def _determine_adjustments(self, problems: List[Dict[str, Any]],
                               current_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        根据问题确定调整策略（Phase 3.3: 双向优化）

        安全性优化策略（增材）：
        1. 应力超限 -> 增大截面面积
        2. 挠度超限 -> 增加桁架高度
        3. 高跨比偏低 -> 增加桁架高度（次要）

        经济性优化策略（减材）：
        4. 应力利用率过低 -> 减小截面面积
        5. 挠度利用率过低 -> 减小桁架高度

        Args:
            problems: 问题列表
            current_params: 当前参数

        Returns:
            调整列表
        """
        adjustments = []

        for problem in problems:
            problem_type = problem.get("type")
            severity = problem.get("severity", "minor")

            # ========== 安全性优化（增材）==========
            if problem_type == "stress_exceeded":
                # 应力超限：增大截面面积
                excess_percentage = problem.get("excess_percentage", 0)
                adjustment_ratio = self._calculate_adjustment_ratio(
                    excess_percentage, severity, base_factor=200, is_increase=True
                )

                adjustments.append({
                    "parameter": "section.area",
                    "reason": f"应力超限 {excess_percentage:.1f}%",
                    "severity": severity,
                    "adjustment_type": "multiply",
                    "adjustment_value": 1 + adjustment_ratio,
                    "adjustment_ratio": adjustment_ratio,
                    "optimization_direction": "increase"  # Phase 3.3
                })

            elif problem_type == "displacement_exceeded":
                # 挠度超限：增加桁架高度
                excess_percentage = problem.get("excess_percentage", 0)
                adjustment_ratio = self._calculate_adjustment_ratio(
                    excess_percentage, severity, base_factor=100, is_increase=True
                )

                adjustments.append({
                    "parameter": "height",
                    "reason": f"挠度超限 {excess_percentage:.1f}%",
                    "severity": severity,
                    "adjustment_type": "multiply",
                    "adjustment_value": 1 + adjustment_ratio,
                    "adjustment_ratio": adjustment_ratio,
                    "optimization_direction": "increase"
                })

            elif problem_type == "low_height_span_ratio":
                # 高跨比偏低：轻微增加高度（仅在没有其他主要问题时）
                has_major_problem = any(
                    p.get("type") in ["stress_exceeded", "displacement_exceeded"]
                    for p in problems
                )

                if not has_major_problem:
                    adjustment_ratio = 0.1  # 增加10%

                    adjustments.append({
                        "parameter": "height",
                        "reason": "高跨比偏低",
                        "severity": "minor",
                        "adjustment_type": "multiply",
                        "adjustment_value": 1 + adjustment_ratio,
                        "adjustment_ratio": adjustment_ratio,
                        "optimization_direction": "increase"
                    })

            # ========== 经济性优化（减材）Phase 3.3 ==========
            elif problem_type == "over_design_strength":
                # 应力利用率过低：减小截面面积
                actual_utilization = problem.get("actual_utilization", 0.5)
                reduction_ratio = self._calculate_reduction_ratio(
                    actual_utilization, self.target_utilization_min
                )

                adjustments.append({
                    "parameter": "section.area",
                    "reason": f"应力利用率过低 ({actual_utilization:.1%})",
                    "severity": "optimization",
                    "adjustment_type": "multiply",
                    "adjustment_value": 1 - reduction_ratio,  # 减小
                    "adjustment_ratio": -reduction_ratio,  # 负值表示减小
                    "optimization_direction": "decrease",  # 减材
                    "material_saving_potential": f"{reduction_ratio*100:.1f}%"
                })

            elif problem_type == "over_design_stiffness":
                # 挠度利用率过低：减小桁架高度
                actual_utilization = problem.get("actual_utilization", 0.5)
                reduction_ratio = self._calculate_reduction_ratio(
                    actual_utilization, self.target_utilization_min
                )

                adjustments.append({
                    "parameter": "height",
                    "reason": f"挠度利用率过低 ({actual_utilization:.1%})",
                    "severity": "optimization",
                    "adjustment_type": "multiply",
                    "adjustment_value": 1 - reduction_ratio,  # 减小
                    "adjustment_ratio": -reduction_ratio,
                    "optimization_direction": "decrease",
                    "material_saving_potential": f"{reduction_ratio*100:.1f}%"
                })

        return adjustments

    def _calculate_adjustment_ratio(self, excess_percentage: float,
                                    severity: str, base_factor: float = 200,
                                    is_increase: bool = True) -> float:
        """
        计算增材调整幅度（改进算法）

        策略：
        1. 对于小超限（<50%）：温和调整，使用原公式
        2. 对于中超限（50%-200%）：中等调整
        3. 对于大超限（200%-500%）：激进调整
        4. 对于特大超限（>500%）：非常激进调整

        Args:
            excess_percentage: 超限百分比
            severity: 严重性级别
            base_factor: 基础因子（应力用200，挠度用100）
            is_increase: 是否为增材（Phase 3.3）

        Returns:
            调整比例（0.05-1.0）
        """
        # 严重性权重
        severity_weights = {
            "minor": 1.0,
            "moderate": 1.2,
            "severe": 1.5,
            "critical": 2.0
        }

        weight = severity_weights.get(severity, 1.0)

        # 分段调整策略（更智能）
        if excess_percentage < 50:
            # 小超限：温和调整
            base_ratio = (excess_percentage / base_factor) * weight
        elif excess_percentage < 200:
            # 中超限：中等调整（50%-200%超限 -> 30%-60%调整）
            base_ratio = (0.3 + (excess_percentage - 50) / 150 * 0.3) * weight
        elif excess_percentage < 500:
            # 大超限：激进调整（200%-500%超限 -> 60%-90%调整）
            base_ratio = (0.6 + (excess_percentage - 200) / 300 * 0.3) * weight
        else:
            # 特大超限：非常激进调整（>500%超限 -> 直接100%调整）
            base_ratio = 1.0 * weight

        # 限制在最小和最大范围内
        adjustment_ratio = max(self.min_adjustment_ratio,
                              min(base_ratio, self.max_adjustment_ratio))

        return adjustment_ratio

    def _calculate_reduction_ratio(self, actual_utilization: float,
                                   target_utilization: float) -> float:
        """
        计算减材幅度（Phase 3.3: 经济性优化）

        策略：
        - 当前利用率越低，减材幅度越大
        - 但要保守，避免减材后超限

        公式：reduction_ratio = (target_utilization - actual_utilization) / target_utilization * 0.5

        Args:
            actual_utilization: 当前利用率（如 0.4 = 40%）
            target_utilization: 目标利用率（如 0.75 = 75%）

        Returns:
            减材比例（0-0.25）
        """
        if actual_utilization >= target_utilization:
            return 0.0  # 已经在目标范围，不减材

        # 计算利用率差距百分比
        utilization_gap = target_utilization - actual_utilization

        # 减材幅度 = 利用率差距的一半（保守策略）
        # 例如：当前40%，目标75%，差距35%，减材17.5%
        reduction_ratio = utilization_gap * 0.5

        # 限制在最小和最大范围内
        reduction_ratio = max(self.min_reduction_ratio,
                             min(reduction_ratio, self.max_reduction_ratio))

        return reduction_ratio

    def _apply_adjustments(self, current_params: Dict[str, Any],
                          adjustments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        应用参数调整

        Args:
            current_params: 当前参数
            adjustments: 调整列表

        Returns:
            调整后的参数
        """
        new_params = copy.deepcopy(current_params)

        for adj in adjustments:
            param_path = adj["parameter"]
            adj_type = adj["adjustment_type"]
            adj_value = adj["adjustment_value"]

            # 解析参数路径（如 "section.area" -> ["section", "area"]）
            path_parts = param_path.split(".")

            if len(path_parts) == 1:
                # 简单参数（如 "height"）
                param_name = path_parts[0]
                old_value = new_params.get(param_name, 0)

                # 防护：当参数为0或极小值时，使用合理的默认值
                if adj_type == "multiply":
                    if old_value <= 0:
                        # 参数为0，无法进行乘法调整，使用默认值
                        if param_name == "height":
                            # height默认使用跨度的1/4作为基准
                            span = new_params.get("span", 6000)
                            default_height = span / 4
                            print(f"[WARNING] {param_name}为0，使用默认值: {default_height:.0f}")
                            old_value = default_height
                        elif param_name == "section":
                            # section默认值
                            if "area" in adj["parameter"]:
                                old_value = 2000
                                print(f"[WARNING] section.area为0，使用默认值: {old_value}")
                        else:
                            print(f"[WARNING] {param_name}为0，无法进行乘法调整，跳过")
                            continue

                    new_value = old_value * adj_value
                elif adj_type == "add":
                    new_value = old_value + adj_value
                else:
                    new_value = old_value

                new_params[param_name] = new_value

            elif len(path_parts) == 2:
                # 嵌套参数（如 "section.area"）
                parent_name = path_parts[0]
                child_name = path_parts[1]

                if parent_name in new_params and isinstance(new_params[parent_name], dict):
                    old_value = new_params[parent_name].get(child_name, 0)

                    # 防护：当嵌套参数为0时，使用合理的默认值
                    if adj_type == "multiply":
                        if old_value <= 0:
                            # 使用默认值
                            if parent_name == "section" and child_name == "area":
                                old_value = 2000  # 默认截面积
                                print(f"[WARNING] {param_path}为0，使用默认值: {old_value}")
                            else:
                                print(f"[WARNING] {param_path}为0，无法进行乘法调整，跳过")
                                continue

                        new_value = old_value * adj_value
                    elif adj_type == "add":
                        new_value = old_value + adj_value
                    else:
                        new_value = old_value

                    new_params[parent_name][child_name] = new_value

        return new_params

    def _print_adjustment_summary(self, old_params: Dict[str, Any],
                                 new_params: Dict[str, Any],
                                 adjustments: List[Dict[str, Any]]) -> None:
        """
        打印调整摘要（Phase 3.3: 区分增材/减材）

        Args:
            old_params: 原始参数
            new_params: 调整后参数
            adjustments: 调整列表
        """
        print("\n" + "="*70)
        print("[SUMMARY] 参数调整摘要")
        print("="*70)

        for i, adj in enumerate(adjustments, 1):
            param_path = adj["parameter"]
            reason = adj["reason"]
            severity = adj["severity"]
            adj_ratio = adj["adjustment_ratio"]
            direction = adj.get("optimization_direction", "increase")

            # Phase 3.3: 区分增材和减材
            if direction == "decrease":
                print(f"\n调整 {i}: {reason} [经济性优化]")
                print(f"  优化类型: 减材优化（节省材料）")
            else:
                print(f"\n调整 {i}: {reason} (严重性: {severity})")
                print(f"  优化类型: 安全性优化（增强设计）")

            print(f"  参数: {param_path}")

            # 获取旧值和新值
            path_parts = param_path.split(".")

            if len(path_parts) == 1:
                old_value = old_params.get(path_parts[0], 0)
                new_value = new_params.get(path_parts[0], 0)
            elif len(path_parts) == 2:
                old_value = old_params.get(path_parts[0], {}).get(path_parts[1], 0)
                new_value = new_params.get(path_parts[0], {}).get(path_parts[1], 0)
            else:
                old_value = new_value = 0

            print(f"  原值: {old_value:.2f}")
            print(f"  新值: {new_value:.2f}")
            # 避免除零错误
            if old_value != 0:
                change_percent = (new_value/old_value - 1)*100
                print(f"  变化: {new_value - old_value:+.2f} ({change_percent:+.1f}%)")
            else:
                print(f"  变化: {new_value - old_value:+.2f} (新增参数)")

            # Phase 3.3: 显示材料节省潜力
            if "material_saving_potential" in adj:
                print(f"  材料节省: {adj['material_saving_potential']}")

        print("\n" + "="*70)


# 创建单例实例
optimization_node_instance = OptimizationNode()


def optimization_node(state: TrussDesignState) -> TrussDesignState:
    """
    优化节点的包装函数

    Args:
        state: 当前状态

    Returns:
        更新后的状态
    """
    return optimization_node_instance.optimize(state)
