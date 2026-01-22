"""
Result Diagnosis Node for Phase 3
结果诊断节点 - 详细诊断设计问题并提供优化依据
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple
import copy  # Phase 5.2: 用于优化回退

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.state import TrussDesignState, add_log, is_3d_truss
from config import VALIDATION_LIMITS, EARLY_STOP_CONSECUTIVE
from utils.code_validator import GB50017Validator, DesignQualityScorer
from utils.error_handler import global_error_handler, TrussAgentError, ErrorSeverity, ErrorCategory
from utils.optimization_objective import evaluate_optimization_objective, get_optimization_strategy


class DiagnosisNode:
    """结果诊断节点 - Phase 3"""

    def __init__(self):
        """初始化诊断节点"""
        self.max_allowed_stress = VALIDATION_LIMITS["max_stress"]

        # Phase 3.3: 目标利用率区间（经济性优化）
        self.target_utilization_min = 0.75  # 75% - 下限
        self.target_utilization_max = 0.90  # 90% - 上限
        self.over_design_threshold = 0.60  # 60% - 低于此值认为过度设计

        # 初始化GB 50017-2017规范验证器
        self.code_validator = GB50017Validator()

        # 初始化DQS评分器
        self.dqs_scorer = DesignQualityScorer()

        # 震荡检测阈值
        self.oscillation_tolerance = 0.15  # 15%的变化幅度内认为是震荡
        self.oscillation_check_window = 4  # 检查最近4轮是否震荡

        print("[OK] 诊断节点初始化完成")
        print(f"[INFO] 目标利用率区间: {self.target_utilization_min*100:.0f}%-{self.target_utilization_max*100:.0f}%")
        print(f"[INFO] 过度设计阈值: <{self.over_design_threshold*100:.0f}%")
        print(f"[INFO] 震荡检测窗口: 最近{self.oscillation_check_window}轮，变化幅度<{self.oscillation_tolerance*100:.0f}%")

    def diagnose(self, state: TrussDesignState) -> TrussDesignState:
        """
        详细诊断分析结果

        功能：
        1. 解析Ansys输出结果
        2. 判断是否满足规范要求（应力、挠度）
        3. 诊断问题类型（应力超限/刚度不足/其他）
        4. 计算超限程度
        5. 确定问题严重性级别
        6. 为参数调整提供依据

        Args:
            state: 当前工作流状态

        Returns:
            更新后的状态
        """
        print("\n" + "="*70)
        print("[DIAGNOSIS] 结果诊断节点 - Phase 3")
        print("="*70)

        state = add_log(state, "开始详细诊断")

        try:
            # 1. 获取分析结果
            ansys_result = state.get("ansys_result")

            if not ansys_result or not ansys_result.get("success"):
                print("[ERROR] 无有效的分析结果")
                state["diagnosis_result"] = {
                    "is_valid": False,
                    "problems": [{"type": "no_result", "severity": "critical"}],
                    "next_action": "error"
                }
                state["next_action"] = "error"
                return state

            analysis = ansys_result["analysis_result"]
            params = state["truss_params"]

            # 2. 计算允许值 - 修复：3D桁架使用max(span_x, span_y)
            if is_3d_truss(params):
                span_x = params.get("span_x", 0)
                span_y = params.get("span_y", 0)
                span = max(span_x, span_y) if (span_x and span_y) else params.get("span", 6000)
                print(f"\n[INFO] 3D桁架，使用最大跨度: {span}mm (span_x={span_x}, span_y={span_y})")
            else:
                span = params.get("span", 6000)
                print(f"\n[INFO] 2D桁架，跨度: {span}mm")

            max_allowed_disp = span / 250  # 规范要求 L/250

            # 3. 获取实际值
            max_stress = analysis.get("max_stress", 0)
            max_displacement = analysis.get("max_displacement", 0)

            print(f"\n[INFO] 设计参数:")
            print(f"  计算跨度: {span} mm")
            print(f"  高度: {params.get('height')} mm")
            print(f"  高跨比: {params.get('height', 0)/span:.3f}")

            print(f"\n[INFO] 分析结果:")
            print(f"  最大应力: {max_stress:.2f} MPa (允许: {self.max_allowed_stress} MPa)")
            print(f"  最大位移: {max_displacement:.2f} mm (允许: {max_allowed_disp:.2f} mm)")

            # 4. 诊断问题
            problems = []

            # 4.1 应力检查
            stress_ratio = max_stress / self.max_allowed_stress
            if stress_ratio > 1.0:
                stress_excess = (stress_ratio - 1.0) * 100  # 超限百分比
                severity = self._get_severity(stress_ratio)

                problem = {
                    "type": "stress_exceeded",
                    "description": f"应力超限 {stress_excess:.1f}%",
                    "actual_value": max_stress,
                    "allowed_value": self.max_allowed_stress,
                    "ratio": stress_ratio,
                    "excess_percentage": stress_excess,
                    "severity": severity
                }
                problems.append(problem)

                print(f"\n[WARNING] 应力超限:")
                print(f"  实际应力: {max_stress:.2f} MPa")
                print(f"  允许应力: {self.max_allowed_stress} MPa")
                print(f"  超限程度: {stress_excess:.1f}%")
                print(f"  严重性: {severity}")

            # 4.2 位移检查
            disp_ratio = max_displacement / max_allowed_disp
            if disp_ratio > 1.0:
                disp_excess = (disp_ratio - 1.0) * 100  # 超限百分比
                severity = self._get_severity(disp_ratio)

                problem = {
                    "type": "displacement_exceeded",
                    "description": f"挠度超限 {disp_excess:.1f}%",
                    "actual_value": max_displacement,
                    "allowed_value": max_allowed_disp,
                    "ratio": disp_ratio,
                    "excess_percentage": disp_excess,
                    "severity": severity
                }
                problems.append(problem)

                print(f"\n[WARNING] 挠度超限:")
                print(f"  实际位移: {max_displacement:.2f} mm")
                print(f"  允许位移: {max_allowed_disp:.2f} mm (L/250)")
                print(f"  超限程度: {disp_excess:.1f}%")
                print(f"  严重性: {severity}")

            # 4.3 GB 50017-2017 规范验证（使用独立验证器）
            print(f"\n[INFO] 执行GB 50017-2017规范验证...")
            code_issues = self.code_validator.validate_all(params, ansys_result.get("analysis_result"))

            if code_issues:
                print(f"\n[WARNING] GB 50017-2017规范检查发现 {len(code_issues)} 个问题:")
                for issue in code_issues:
                    print(f"  - {issue.get('description', 'Unknown')}")
                    if 'code_reference' in issue:
                        print(f"    依据: {issue['code_reference']}")
                    if 'severity' in issue:
                        print(f"    严重性: {issue['severity']}")

                # 将规范问题添加到总问题列表
                problems.extend(code_issues)
            else:
                print(f"[OK] GB 50017-2017规范检查全部通过")

            # 保留原有的简单高跨比检查作为备用
            height_span_ratio = params.get('height', 0) / span

            # 4.3.1 计算DQS设计质量评分
            print(f"\n[INFO] 计算设计质量评分 (DQS)...")
            dqs_result = self.dqs_scorer.calculate_dqs(params, analysis, code_issues)

            # 显示DQS评分
            print(f"\n" + "="*70)
            print(f"[DQS] 设计质量评分: {dqs_result['total_score']:.2f}/100 - {dqs_result['grade']}")
            print("="*70)
            print(f"  安全性: {dqs_result['safety_score']:.2f}/60")
            print(f"    - 强度: {dqs_result['breakdown']['safety']['strength']:.2f}/25")
            print(f"    - 刚度: {dqs_result['breakdown']['safety']['stiffness']:.2f}/25")
            print(f"    - 构造: {dqs_result['breakdown']['safety']['construction']:.2f}/10")
            print(f"  经济性: {dqs_result['economy_score']:.2f}/40")
            print(f"    - 材料利用率: {dqs_result['breakdown']['economy']['material_utilization']:.2f}/25")
            print(f"    - 用钢效率: {dqs_result['breakdown']['economy']['steel_efficiency']:.2f}/15")
            print("="*70)

            # 4.4 Phase 3.3: 过度设计检测（经济性优化）
            # 仅在无超限问题时进行过度设计检测
            has_exceeded_problems = any(
                p['type'] in ['stress_exceeded', 'displacement_exceeded']
                for p in problems
            )

            if not has_exceeded_problems:
                # 检测应力利用率是否过低
                if stress_ratio < self.over_design_threshold:
                    under_utilization = (self.target_utilization_min - stress_ratio) * 100

                    problem = {
                        "type": "over_design_strength",
                        "description": f"应力利用率过低 ({stress_ratio:.1%})",
                        "actual_utilization": stress_ratio,
                        "target_utilization": self.target_utilization_min,
                        "under_utilization_percentage": under_utilization,
                        "severity": "optimization",  # 新的严重性级别：优化建议
                        "optimization_potential": "可减小截面面积以节省材料"
                    }
                    problems.append(problem)

                    print(f"\n[OPTIMIZATION] 过度设计检测 - 应力:")
                    print(f"  当前利用率: {stress_ratio:.1%}")
                    print(f"  目标区间: {self.target_utilization_min:.0%}-{self.target_utilization_max:.0%}")
                    print(f"  优化潜力: 可减小截面面积，节省材料")

                # 检测挠度利用率是否过低
                if disp_ratio < self.over_design_threshold:
                    under_utilization = (self.target_utilization_min - disp_ratio) * 100

                    problem = {
                        "type": "over_design_stiffness",
                        "description": f"挠度利用率过低 ({disp_ratio:.1%})",
                        "actual_utilization": disp_ratio,
                        "target_utilization": self.target_utilization_min,
                        "under_utilization_percentage": under_utilization,
                        "severity": "optimization",
                        "optimization_potential": "可减小桁架高度以节省材料"
                    }
                    problems.append(problem)

                    print(f"\n[OPTIMIZATION] 过度设计检测 - 挠度:")
                    print(f"  当前利用率: {disp_ratio:.1%}")
                    print(f"  目标区间: {self.target_utilization_min:.0%}-{self.target_utilization_max:.0%}")
                    print(f"  优化潜力: 可减小桁架高度，节省材料")

            # 5. 生成诊断结果
            # Phase 3.3: 区分"不合格"和"可优化"
            # 安全性问题包括：应力超限、挠度超限、严重的规范违规（severe/critical）
            safety_problems = [
                p for p in problems
                if p['type'] in ['stress_exceeded', 'displacement_exceeded']
                or p.get('severity') in ['severe', 'critical']
            ]

            # 优化问题包括：过度设计、轻微的规范建议（minor/moderate）
            optimization_problems = [
                p for p in problems
                if p.get('severity') == 'optimization'
                or p.get('severity') in ['minor', 'moderate']
            ]

            is_valid = len(safety_problems) == 0  # 只要无安全性问题即视为合格
            has_optimization_potential = len(optimization_problems) > 0  # 有经济性优化空间

            diagnosis_result = {
                "is_valid": is_valid,
                "problems": problems,
                "problem_count": len(problems),
                "safety_problems": safety_problems,
                "optimization_problems": optimization_problems,
                "has_optimization_potential": has_optimization_potential,
                "max_stress": max_stress,
                "max_allowed_stress": self.max_allowed_stress,
                "stress_ratio": stress_ratio,
                "max_displacement": max_displacement,
                "max_allowed_displacement": max_allowed_disp,
                "displacement_ratio": disp_ratio,
                "height_span_ratio": height_span_ratio,
                # GB 50017-2017 规范验证结果
                "code_validation": {
                    "total_issues": len(code_issues),
                    "issues": code_issues,
                    "passed": len(code_issues) == 0
                },
                # Phase 3.3: 经济性评估
                "in_optimal_range": (
                    self.target_utilization_min <= stress_ratio <= self.target_utilization_max and
                    self.target_utilization_min <= disp_ratio <= self.target_utilization_max
                ),
                # DQS设计质量评分
                "dqs": dqs_result
            }

            # ===== 早停机制：在所有分支决策之前检查（修复：确保总是执行）=====
            from config import DQS_DECLINE_THRESHOLD, DQS_SHARP_DECLINE_THRESHOLD, UTILIZATION_OVER_OPTIMIZE_THRESHOLD

            # 获取优化历史
            optimization_history = state.get("optimization_history", [])

            dqs_history = []
            for hist in optimization_history:
                if "dqs" in hist.get("diagnosis", {}):
                    dqs_history.append(hist["diagnosis"]["dqs"]["total_score"])
            dqs_history.append(dqs_result["total_score"])

            # 早停检测1：DQS大幅下降（单轮下降超过阈值）
            if len(dqs_history) >= 2:
                prev_score = dqs_history[-2]
                curr_score = dqs_history[-1]
                if prev_score - curr_score > DQS_SHARP_DECLINE_THRESHOLD:
                    print(f"\n[EARLY_STOP] 检测到DQS评分大幅下降")
                    print(f"  评分变化: {prev_score:.1f} -> {curr_score:.1f} (下降{prev_score - curr_score:.1f}分)")
                    print(f"  峰值评分: {max(dqs_history):.1f}")

                    # 修复: 无论当前设计是否合格，都应该回退到DQS峰值
                    # 因为DQS大幅下降意味着上一轮的设计质量更高
                    print(f"  [ROLLBACK] 回退到DQS峰值轮次（当前设计合格={is_valid}）")

                    # 找到DQS最高的迭代
                    if optimization_history:
                        best_iter = max(
                            optimization_history,
                            key=lambda h: h.get("diagnosis", {}).get("dqs", {}).get("total_score", 0)
                        )
                        # 使用params_after（优化后的参数）
                        best_params = best_iter.get("params_after", params)
                        best_diagnosis = best_iter.get("diagnosis", {})
                        best_score = best_diagnosis.get("dqs", {}).get("total_score", 0)
                        best_is_valid = best_diagnosis.get("is_valid", False)

                        print(f"  [INFO] 回退到DQS={best_score:.1f}的设计（is_valid={best_is_valid}）")
                        state["truss_params"] = copy.deepcopy(best_params)

                        # 同时回退diagnosis_result到峰值轮次的诊断结果
                        diagnosis_result = copy.deepcopy(best_diagnosis)
                        diagnosis_result["rollback_reason"] = f"DQS大幅下降，回退到峰值{best_score:.1f}分"
                        diagnosis_result["next_action"] = "generate_cad"
                        diagnosis_result["early_stop_reason"] = "dqs_sharp_decline_rollback"
                    else:
                        print(f"  [WARNING] 无历史记录可回退，使用当前参数")
                        diagnosis_result["next_action"] = "generate_cad"
                        diagnosis_result["early_stop_reason"] = "dqs_sharp_decline"

                    state["next_action"] = "generate_cad"
                    state["early_stop_triggered"] = True

                    state["diagnosis_result"] = diagnosis_result
                    return state

            # 早停检测2：连续下降
            if len(dqs_history) >= DQS_DECLINE_THRESHOLD + 1:
                recent_scores = dqs_history[-(DQS_DECLINE_THRESHOLD + 1):]
                is_declining = all(recent_scores[i] > recent_scores[i+1] for i in range(len(recent_scores)-1))

                if is_declining:
                    print(f"\n[EARLY_STOP] 检测到DQS评分连续{DQS_DECLINE_THRESHOLD}轮下降")
                    print(f"  评分趋势: {' -> '.join([f'{s:.1f}' for s in recent_scores])}")
                    print(f"  [DECISION] 终止优化")

                    diagnosis_result["next_action"] = "generate_cad"
                    diagnosis_result["early_stop_reason"] = "dqs_declining"
                    state["next_action"] = "generate_cad"
                    state["early_stop_triggered"] = True
                    state["diagnosis_result"] = diagnosis_result
                    return state

            # ===== v2.1.2: 提前检查刚度控制型设计（优先级最高）=====
            # 在复杂决策之前，优先处理刚度控制型的过度保守设计
            control_type = self._identify_control_type(stress_ratio, disp_ratio)

            if (control_type == "stiffness_controlled" and
                dqs_result['total_score'] > 65 and
                stress_ratio < 0.40 and
                disp_ratio > 0.85 and
                is_valid):  # 必须是合格设计

                print(f"\n[STIFFNESS_CONTROLLED-PRIORITY] 检测到刚度控制型过度保守设计")
                print(f"  DQS={dqs_result['total_score']:.1f}, 应力={stress_ratio:.1%}, 挠度={disp_ratio:.1%}")
                print(f"  控制类型: {control_type}")

                # 检查是否为2D桁架且可以增加分段数
                is_3d = is_3d_truss(params)

                if not is_3d:
                    current_segments = params.get("segments", 4)

                    # 检查是否已执行过 (v2.1.2: 增强标记检查)
                    last_diagnosis = state.get("diagnosis_result", {})
                    if (not state.get("segments_increased", False) and
                        not last_diagnosis.get("segments_increased", False)):
                        if current_segments < 12:
                            # 强制设置为增加分段数优化
                            has_optimization_potential = True
                            diagnosis_result["optimization_target"] = "increase_segments"
                            diagnosis_result["suggested_segments"] = min(current_segments + 2, 12)
                            diagnosis_result["control_type"] = control_type
                            diagnosis_result["next_action"] = "optimize"
                            state["next_action"] = "optimize"

                            # v2.1.2: 双重标记确保持久化
                            state["segments_increased"] = True
                            diagnosis_result["segments_increased"] = True
                            state["consecutive_valid_count"] = 0

                            print(f"  [PRIORITY-STRATEGY] 强制触发增加分段数: {current_segments} -> {diagnosis_result['suggested_segments']}")
                            print(f"  [BYPASS] 跳过后续复杂决策，直接优化")

                            # 保存诊断结果并立即返回
                            state["diagnosis_result"] = diagnosis_result
                            state = add_log(state, f"刚度控制型优先策略：增加分段数{current_segments}->{diagnosis_result['suggested_segments']}")
                            return state
                        else:
                            print(f"  [INFO] 分段数已达上限{current_segments}，继续后续决策")
                    else:
                        print(f"  [INFO] 已执行过增加分段数策略，继续后续决策")
                else:
                    print(f"  [INFO] 3D桁架，继续后续决策")

            # 6. Phase 5修复: 震荡检测 + 死循环保护 + Phase 5.2: 优化恶化检测

            # 6.0 【Phase 5.2】优化恶化检测：如果上一轮is_valid=True但本轮is_valid=False，说明优化变差
            optimization_history = state.get("optimization_history", [])
            if len(optimization_history) >= 1:
                last_iteration = optimization_history[-1]
                last_diagnosis = last_iteration.get("diagnosis", {})
                last_was_valid = last_diagnosis.get("is_valid", False)
                last_disp_ratio = last_diagnosis.get("displacement_ratio", 0)

                # 检测恶化：上一轮合格 → 本轮不合格
                if last_was_valid and not is_valid:
                    print(f"\n[CRITICAL-优化恶化] 上一轮设计合格(挠度{last_disp_ratio*100:.1f}%) → 本轮不合格(挠度{disp_ratio*100:.1f}%)")
                    print("[CRITICAL-优化恶化] 这通常是由于过度减材导致的！")
                    print(f"[ROLLBACK] 强制回退到上一轮参数")

                    # 回退到上一轮参数（使用params_after，即优化后的参数）
                    last_params = last_iteration.get("params_after", None)
                    if last_params:
                        state["truss_params"] = copy.deepcopy(last_params)

                        # 修复：同时回退diagnosis_result到上一轮的诊断结果
                        diagnosis_result = copy.deepcopy(last_diagnosis)
                        diagnosis_result["next_action"] = "generate_cad"
                        diagnosis_result["rollback_reason"] = "优化恶化：上轮合格本轮不合格，强制回退"

                        state["next_action"] = "generate_cad"
                        state["diagnosis_result"] = diagnosis_result
                        state = add_log(state, "优化恶化检测：强制回退到上一轮")
                        return state

                # 检测挠度显著恶化（即使都不合格）：挠度利用率增加超过15%
                if last_disp_ratio > 0:
                    disp_degradation = disp_ratio - last_disp_ratio
                    if disp_degradation > 0.15:  # 挠度利用率增加超过15%
                        print(f"\n[WARNING-挠度恶化] 挠度利用率从{last_disp_ratio*100:.1f}%恶化至{disp_ratio*100:.1f}% (+{disp_degradation*100:.1f}%)")
                        print("[WARNING-挠度恶化] 建议停止减材优化")

            # 6.1 死循环保护：检查最近的action历史，防止无限analyze
            action_history = state.get("action_history", [])

            # 修复: 明确检查最近2次都是analyze（更符合实际逻辑）
            if len(action_history) >= 2:
                recent_actions = action_history[-2:]
                if all(a == "analyze" for a in recent_actions):
                    print(f"\n[CRITICAL] 检测到连续{len(recent_actions)}次重新分析，疑似死循环")
                    if is_valid:
                        print("[INFO] 当前设计已满足安全要求，强制生成图纸")
                        diagnosis_result["next_action"] = "generate_cad"
                        state["next_action"] = "generate_cad"
                    else:
                        print("[ERROR] 当前设计不满足安全要求，优化失败")
                        diagnosis_result["next_action"] = "end"
                        state["next_action"] = "end"
                        state["design_success"] = False
                    state["diagnosis_result"] = diagnosis_result
                    return state

            oscillation_info = self._detect_oscillation(state)
            oscillation_already_fixed = state.get("oscillation_fixed", False)

            if oscillation_info["has_oscillation"] and not oscillation_already_fixed:
                print(f"\n[WARNING] {oscillation_info['description']}")
                print("[INFO] 为避免无限震荡，将使用中间值并尝试一次验证")

                # 应用震荡中间值（如果当前设计不合格）
                if not is_valid:
                    for osc_param in oscillation_info["oscillating_params"]:
                        param_name = osc_param["param"]
                        suggested_value = osc_param["suggested_value"]
                        print(f"[FIX] 将{param_name}设置为中间值: {suggested_value:.0f}")

                        # 更新参数
                        if param_name == "height":
                            state["truss_params"]["height"] = suggested_value
                        elif param_name == "section.area":
                            if "section" not in state["truss_params"]:
                                state["truss_params"]["section"] = {}
                            state["truss_params"]["section"]["area"] = suggested_value

                    # 标记需要重新分析，并设置"已修复"标志防止死循环
                    diagnosis_result["next_action"] = "analyze"
                    diagnosis_result["oscillation_fixed"] = True
                    state["next_action"] = "analyze"
                    state["oscillation_fixed"] = True  # 关键：防止重复修复
                    state["oscillation_attempt_count"] = 1  # 新增：记录尝试次数

                    # 记录analyze action到历史
                    if "action_history" not in state:
                        state["action_history"] = []
                    state["action_history"].append("analyze")

                    state["diagnosis_result"] = diagnosis_result
                    state = add_log(state, f"震荡修复: 应用中间值，将重新分析一次")
                    return state
                else:
                    # 当前设计已合格，直接生成图纸
                    print("[INFO] 当前设计已合格，直接生成图纸")
                    diagnosis_result["next_action"] = "generate_cad"
                    state["next_action"] = "generate_cad"
                    state["diagnosis_result"] = diagnosis_result
                    return state
            elif oscillation_already_fixed:
                # 震荡修复后再次进入此节点
                oscillation_attempt = state.get("oscillation_attempt_count", 0)
                print(f"\n[INFO] 震荡修复后的第{oscillation_attempt}次诊断")

                if oscillation_info["has_oscillation"]:
                    # 中间值仍然导致震荡（理论上不应该发生，但需要处理）
                    print(f"[CRITICAL] 中间值设置后仍检测到震荡")
                    if is_valid:
                        print("[INFO] 当前设计已满足安全要求，直接生成图纸")
                        diagnosis_result["next_action"] = "generate_cad"
                        state["next_action"] = "generate_cad"
                    else:
                        print("[ERROR] 当前设计不满足安全要求，优化失败")
                        print(f"[INFO] 应力比: {stress_ratio:.1%}, 挠度比: {disp_ratio:.1%}")
                        diagnosis_result["next_action"] = "generate_cad"  # 修改：即使不合格也生成CAD
                        diagnosis_result["design_incomplete"] = True
                        state["next_action"] = "generate_cad"
                        state["design_incomplete"] = True
                        state["warning_summary"] = {
                            "reason": "震荡无法收敛，设计可能不满足规范",
                            "final_stress_ratio": stress_ratio,
                            "final_displacement_ratio": disp_ratio,
                            "safety_problems": safety_problems
                        }
                    state["diagnosis_result"] = diagnosis_result
                    return state
                else:
                    # 中间值设置后不再震荡
                    if not is_valid:
                        # 但设计仍不合格：中间值不满足约束
                        print(f"[WARNING] 中间值设置后不再震荡，但设计仍不合格")
                        print(f"[INFO] 应力比: {stress_ratio:.1%}, 挠度比: {disp_ratio:.1%}")
                        print(f"[INFO] 无法通过简单调整收敛，将生成CAD图纸供参考")

                        diagnosis_result["next_action"] = "generate_cad"  # 修改：生成CAD而非继续优化
                        diagnosis_result["design_incomplete"] = True
                        state["next_action"] = "generate_cad"
                        state["design_incomplete"] = True
                        state["warning_summary"] = {
                            "reason": "震荡修复后设计仍不满足规范",
                            "final_stress_ratio": stress_ratio,
                            "final_displacement_ratio": disp_ratio,
                            "safety_problems": safety_problems,
                            "recommendation": "建议手动调整参数或增加初始高度"
                        }
                        state["diagnosis_result"] = diagnosis_result
                        return state
                    else:
                        # 设计已合格：继续正常流程
                        print(f"[OK] 中间值设置后设计已合格")
                        # 继续后续正常判断逻辑
                        pass

            # 7. 确定下一步动作（Phase 5优化: 添加早停机制）
            iteration_count = state.get("iteration_count", 0)
            max_iterations = state.get("max_iterations", 12)
            consecutive_valid = state.get("consecutive_valid_count", 0)

            # 7.1 安全检查：节点执行次数（防止死循环）
            node_count = state.get("_node_execution_count", 0)
            if node_count >= 35:
                print(f"\n[CRITICAL] 节点执行次数({node_count})接近系统限制(40)")

                if is_valid:
                    # 如果当前设计已经合格，直接生成CAD
                    print("[INFO] 当前设计已满足安全要求，生成图纸")
                    diagnosis_result["next_action"] = "generate_cad"
                    state["next_action"] = "generate_cad"
                    state["diagnosis_result"] = diagnosis_result
                    return state
                else:
                    # 如果设计不合格，标记失败并终止
                    print("[CRITICAL] 当前设计不满足安全要求，优化失败")
                    print(f"[CRITICAL] 应力比: {stress_ratio:.1%}, 挠度比: {disp_ratio:.1%}")
                    print("[INFO] 终止工作流，不生成CAD图纸（设计不安全）")

                    diagnosis_result["next_action"] = "end"
                    diagnosis_result["design_failed"] = True

                    state["next_action"] = "end"
                    state["design_failed"] = True
                    state["failure_summary"] = {
                        "reason": "节点执行次数超限，优化未收敛",
                        "final_stress_ratio": stress_ratio,
                        "final_displacement_ratio": disp_ratio,
                        "node_executions": node_count,
                        "iterations_used": iteration_count,
                        "safety_problems": safety_problems
                    }
                    state["diagnosis_result"] = diagnosis_result
                    return state

            if not is_valid:
                # 情况1: 不合格（安全性问题）- 必须优化
                print(f"\n[WARNING] 设计不合格: 发现 {len(safety_problems)} 个安全性问题")

                # 重置连续满足计数
                state["consecutive_valid_count"] = 0

                # 修复：检查是否即将达到迭代上限（下一轮将是第max_iterations轮）
                if iteration_count + 1 > max_iterations:
                    # ⭐ 修改: 达到最大迭代次数但设计仍不合格 - 仍然生成CAD图纸（带警告）
                    print(f"\n[WARNING] 已达到最大迭代次数 ({max_iterations})，设计仍不合格")
                    print(f"[WARNING] 应力比: {stress_ratio:.1%}, 挠度比: {disp_ratio:.1%}")
                    print("[WARNING] 优化未完全收敛，但仍将生成CAD图纸供参考")
                    print("[INFO] 请注意：生成的设计可能不满足规范要求，建议手动调整参数")

                    # ⭐ 修改: 标记为不完美设计，但仍然生成CAD图纸
                    diagnosis_result["next_action"] = "generate_cad"
                    diagnosis_result["design_incomplete"] = True
                    diagnosis_result["warning"] = "优化未完全收敛，设计可能不满足规范要求"

                    state["next_action"] = "generate_cad"
                    state["design_incomplete"] = True
                    state["warning_summary"] = {
                        "reason": "达到最大迭代次数但设计仍不合格",
                        "final_stress_ratio": stress_ratio,
                        "final_displacement_ratio": disp_ratio,
                        "iterations_used": iteration_count,
                        "safety_problems": safety_problems,
                        "recommendation": "建议增加结构高度或截面面积"
                    }
                else:
                    print(f"\n[INFO] 当前迭代: {iteration_count + 1}/{max_iterations}")
                    print("[INFO] 将进入安全性优化流程")
                    diagnosis_result["next_action"] = "optimize"
                    state["next_action"] = "optimize"

            elif has_optimization_potential:
                # 情况2: 合格但过度设计（有经济性优化空间）
                print(f"\n[OK] 设计满足安全性要求")
                print(f"[OPTIMIZATION] 发现 {len(optimization_problems)} 个经济性优化机会")

                # 增加连续满足计数
                state["consecutive_valid_count"] = consecutive_valid + 1

                # ===== 策略B阶段2: 使用优化目标函数进行决策 =====
                decision = evaluate_optimization_objective(state, dqs_result, iteration_count)

                print(f"\n[OPTIMIZATION_OBJECTIVE] {decision['reason']}")
                print(f"[DQS] 当前: {decision['current_score']:.2f}/100 ({decision['grade']}) | 目标: {decision['target_score']:.0f}/100")
                print(f"[INFO] 紧急程度: {decision['urgency']} | 成功: {decision['success']}")

                if decision.get('note'):
                    print(f"[NOTE] {decision['note']}")
                if decision.get('warning'):
                    print(f"[WARNING] {decision['warning']}")

                # 获取优化策略建议
                strategy = get_optimization_strategy(dqs_result)
                if strategy['focus_areas']:
                    print(f"[STRATEGY] 重点关注: {', '.join(strategy['focus_areas'])}")
                    print(f"[ACTIONS] 建议措施: {'; '.join(strategy['suggested_actions'])}")

                # ===== 经济性优先补丁：检测过度保守设计 (v2.1 - 增加刚度控制型识别) =====
                # 如果DQS>65但应力利用率<40%，强制触发经济性优化
                if (decision['current_score'] > 65 and stress_ratio < 0.40 and
                    decision["continue"]):

                    # ===== 新增：识别结构控制类型 =====
                    control_type = self._identify_control_type(stress_ratio, disp_ratio)

                    print("\n[ECONOMY_PATCH] 检测到过度保守设计")
                    print(f"  DQS={decision['current_score']:.1f} > 65")
                    print(f"  应力利用率={stress_ratio:.1%} < 40%")
                    print(f"  挠度利用率={disp_ratio:.1%}")
                    print(f"  结构控制类型: {control_type}")

                    # ===== 根据控制类型决定优化策略 =====
                    if control_type == "stiffness_controlled":
                        # 刚度控制型：挠度接近上限，减材风险极高
                        print(f"  [WARNING] 刚度控制型设计，挠度{disp_ratio:.1%}已接近上限")
                        print(f"  [DECISION] 减材优化风险极高，建议接受当前设计或增加分段数")

                        # 检查是否可以增加分段数（仅2D桁架）
                        is_3d = is_3d_truss(params)

                        if not is_3d:
                            current_segments = params.get("segments", 4)

                            # v2.1.1: 检查是否已执行过增加分段数策略（避免重复触发）
                            if state.get("segments_increased", False):
                                print(f"  [INFO] 已执行过增加分段数策略（当前{current_segments}分段）")
                                print(f"  [DECISION] 不再重复执行，接受当前设计")
                                diagnosis_result["next_action"] = "generate_cad"
                                state["next_action"] = "generate_cad"
                            elif current_segments < 12 and disp_ratio > 0.85:
                                # 建议增加分段数而非减材
                                diagnosis_result["next_action"] = "optimize"
                                diagnosis_result["optimization_target"] = "increase_segments"
                                diagnosis_result["suggested_segments"] = min(current_segments + 2, 12)
                                diagnosis_result["control_type"] = control_type
                                state["next_action"] = "optimize"
                                state["consecutive_valid_count"] = 0
                                state["segments_increased"] = True  # v2.1.1: 标记已执行
                                print(f"  [STRATEGY] 建议增加分段数: {current_segments} -> {diagnosis_result['suggested_segments']}")
                            else:
                                # 分段数已达上限或挠度裕度尚可，接受当前设计
                                print(f"  [DECISION] 接受当前设计（分段数已达上限或挠度裕度不足）")
                                diagnosis_result["next_action"] = "generate_cad"
                                state["next_action"] = "generate_cad"
                        else:
                            # 3D桁架刚度控制型：接受当前设计
                            print(f"  [DECISION] 3D桁架刚度控制型，接受当前设计")
                            diagnosis_result["next_action"] = "generate_cad"
                            state["next_action"] = "generate_cad"

                    elif control_type == "strength_controlled":
                        # 强度控制型：适合减材优化
                        print(f"  [STRATEGY] 强度控制型设计，适合经济性优化（减材）")
                        diagnosis_result["next_action"] = "optimize"
                        diagnosis_result["optimization_target"] = "economy_priority"
                        diagnosis_result["target_stress_ratio"] = 0.70  # 目标应力70%
                        diagnosis_result["economy_patch_active"] = True
                        diagnosis_result["control_type"] = control_type
                        state["next_action"] = "optimize"
                        state["consecutive_valid_count"] = 0

                    else:  # balanced
                        # 平衡型：谨慎减材
                        if disp_ratio < 0.75:
                            # 挠度裕度充足，可以尝试减材
                            print(f"  [STRATEGY] 平衡型设计，挠度裕度充足，尝试经济性优化")
                            diagnosis_result["next_action"] = "optimize"
                            diagnosis_result["optimization_target"] = "economy_priority"
                            diagnosis_result["target_stress_ratio"] = 0.70
                            diagnosis_result["economy_patch_active"] = True
                            diagnosis_result["control_type"] = control_type
                            state["next_action"] = "optimize"
                            state["consecutive_valid_count"] = 0
                        else:
                            # 挠度裕度不足，接受当前设计
                            print(f"  [DECISION] 平衡型但挠度裕度不足，接受当前设计")
                            diagnosis_result["next_action"] = "generate_cad"
                            state["next_action"] = "generate_cad"

                elif decision["continue"]:
                    # 继续优化
                    state["consecutive_valid_count"] = 0  # 重置计数器
                    diagnosis_result["next_action"] = "optimize"
                    diagnosis_result["optimization_target"] = "dqs_driven"
                    diagnosis_result["target_dqs"] = decision["target_score"]
                    diagnosis_result["optimization_strategy"] = strategy
                    state["next_action"] = "optimize"
                else:
                    # 停止优化，生成图纸
                    diagnosis_result["next_action"] = "generate_cad"
                    diagnosis_result["optimization_completed"] = True
                    diagnosis_result["final_decision"] = decision
                    state["next_action"] = "generate_cad"
                    if decision.get('warning'):
                        state["design_warning"] = decision['warning']

            else:
                # 情况3: 最优设计（既安全又经济）
                print("\n[OK] 设计最优: 满足安全性且利用率在目标区间")
                print(f"  应力利用率: {stress_ratio:.1%}")
                print(f"  挠度利用率: {disp_ratio:.1%}")

                # 增加连续满足计数
                state["consecutive_valid_count"] = consecutive_valid + 1
                print(f"[INFO] 连续满足要求次数: {consecutive_valid + 1}")

                # ===== 策略B阶段2: 即使利用率合理，也使用优化目标函数决策 =====
                decision = evaluate_optimization_objective(state, dqs_result, iteration_count)

                print(f"\n[OPTIMIZATION_OBJECTIVE] {decision['reason']}")
                print(f"[DQS] 当前: {decision['current_score']:.2f}/100 ({decision['grade']}) | 目标: {decision['target_score']:.0f}/100")

                if decision.get('note'):
                    print(f"[NOTE] {decision['note']}")

                if decision["continue"]:
                    # 继续微调以追求更高质量
                    state["consecutive_valid_count"] = 0
                    diagnosis_result["next_action"] = "optimize"
                    diagnosis_result["optimization_target"] = "dqs_driven"
                    diagnosis_result["target_dqs"] = decision["target_score"]
                    state["next_action"] = "optimize"
                else:
                    # 已达到目标，生成图纸
                    diagnosis_result["next_action"] = "generate_cad"
                    diagnosis_result["optimization_completed"] = True
                    diagnosis_result["final_decision"] = decision
                    state["next_action"] = "generate_cad"

            # 8. Phase 3.3: 生成经济性评估总结（在完成优化后）
            if diagnosis_result["next_action"] == "generate_cad" and state.get("iteration_count", 0) > 0:
                self._print_economic_evaluation(state)

            # 9. 更新状态
            state["diagnosis_result"] = diagnosis_result
            state = add_log(state, f"诊断完成: 合格={is_valid}, 问题数={len(problems)}")

            # 10. 打印诊断摘要
            self._print_summary(diagnosis_result)

        except Exception as e:
            print(f"\n[ERROR] 诊断出错: {e}")

            # 使用全局错误处理器
            error_context = "Diagnosis Node Execution"
            diagnosis_error = TrussAgentError(
                message=f"结构诊断失败: {str(e)}",
                category=ErrorCategory.NODE_ERROR,
                severity=ErrorSeverity.ERROR,
                recoverable=False,
                suggestions=["检查分析结果数据完整性", "验证参数值合法性", "查看详细错误日志"],
                details={"ansys_result": state.get("ansys_result"), "params": state.get("truss_params")}
            )
            handled_result = global_error_handler.handle_error(diagnosis_error, error_context, state=state)

            state["error_message"] = str(e)
            state["error_details"] = handled_result.get("error", {})
            state["next_action"] = "error"
            state["diagnosis_result"] = {
                "is_valid": False,
                "problems": [{"type": "diagnosis_error", "description": str(e)}],
                "next_action": "error"
            }
            state = add_log(state, f"诊断出错: {e}")

        return state

    def _identify_control_type(self, stress_ratio: float, disp_ratio: float) -> str:
        """
        识别结构控制类型（v2.1新增）

        根据应力和挠度利用率判断结构是刚度控制型、强度控制型还是平衡型。

        Args:
            stress_ratio: 应力利用率 (实际应力/允许应力)
            disp_ratio: 挠度利用率 (实际挠度/允许挠度)

        Returns:
            "stiffness_controlled" - 刚度控制型（挠度接近上限，应力有裕度）
            "strength_controlled" - 强度控制型（应力接近上限，挠度有裕度）
            "balanced" - 平衡型（两者都在中等水平）

        识别标准:
            - 刚度控制: disp_ratio > 0.8 且 stress_ratio < 0.5
            - 强度控制: stress_ratio > 0.8 且 disp_ratio < 0.5
            - 平衡型: 其他情况
        """
        if disp_ratio > 0.8 and stress_ratio < 0.5:
            return "stiffness_controlled"
        elif stress_ratio > 0.8 and disp_ratio < 0.5:
            return "strength_controlled"
        else:
            return "balanced"

    def _detect_oscillation(self, state: TrussDesignState) -> dict:
        """
        检测优化过程中的参数震荡

        检测逻辑：
        1. 检查最近N轮（oscillation_check_window）的参数变化
        2. 如果关键参数（height, area）在两个值之间反复震荡
        3. 返回震荡信息和建议的中间值

        Args:
            state: 当前状态

        Returns:
            {
                "has_oscillation": bool,
                "oscillating_params": [{"param": str, "values": [v1, v2], "suggested_value": float}],
                "description": str
            }
        """
        opt_history = state.get("optimization_history", [])

        if len(opt_history) < self.oscillation_check_window:
            return {"has_oscillation": False, "oscillating_params": [], "description": ""}

        # 获取最近N轮的参数
        recent_history = opt_history[-self.oscillation_check_window:]

        # 检查关键参数
        oscillating_params = []

        # 检查height参数
        heights = []
        for entry in recent_history:
            params_after = entry.get("params_after", {})
            height = params_after.get("height")
            if height is not None:
                heights.append(height)

        if len(heights) >= self.oscillation_check_window:
            # 检查是否在两个值之间震荡
            unique_heights = list(set(heights))
            if len(unique_heights) == 2:
                h1, h2 = unique_heights
                # 检查是否交替出现
                alternating = True
                for i in range(1, len(heights)):
                    if heights[i] == heights[i-1]:
                        alternating = False
                        break

                if alternating:
                    suggested_height = (h1 + h2) / 2
                    oscillating_params.append({
                        "param": "height",
                        "values": [h1, h2],
                        "suggested_value": suggested_height
                    })

        # 检查section.area参数
        areas = []
        for entry in recent_history:
            params_after = entry.get("params_after", {})
            area = params_after.get("section", {}).get("area")
            if area is not None:
                areas.append(area)

        if len(areas) >= self.oscillation_check_window:
            unique_areas = list(set(areas))
            if len(unique_areas) == 2:
                a1, a2 = unique_areas
                alternating = True
                for i in range(1, len(areas)):
                    if areas[i] == areas[i-1]:
                        alternating = False
                        break

                if alternating:
                    suggested_area = (a1 + a2) / 2
                    oscillating_params.append({
                        "param": "section.area",
                        "values": [a1, a2],
                        "suggested_value": suggested_area
                    })

        has_oscillation = len(oscillating_params) > 0

        description = ""
        if has_oscillation:
            param_desc = []
            for osc in oscillating_params:
                param_desc.append(
                    f"{osc['param']}在{osc['values'][0]:.0f}和{osc['values'][1]:.0f}之间震荡"
                )
            description = f"检测到优化震荡: {', '.join(param_desc)}"

        return {
            "has_oscillation": has_oscillation,
            "oscillating_params": oscillating_params,
            "description": description
        }

    def _check_intelligent_early_stop(self, state: TrussDesignState, current_dqs: Dict[str, Any]) -> Tuple[bool, str]:
        """
        智能早停检测 (基于DQS)

        检测三个条件:
        1. 卓越标准: DQS >= 85分
        2. 收敛检测: 连续3次DQS变化 < 1分 (仅当DQS >= 75时启用)
        3. 震荡检测: 已在原有逻辑中处理

        Args:
            state: 当前状态
            current_dqs: 当前DQS评分结果

        Returns:
            (should_stop, reason): 是否应该停止优化及原因
        """
        current_score = current_dqs.get("total_score", 0)

        # 条件1: 卓越标准 - DQS >= 85分
        if current_score >= 85:
            return True, f"DQS达到卓越标准 ({current_score:.2f}/100 ≥ 85)"

        # 条件2: 收敛检测 - 连续3次DQS变化 < 1分
        # ⚠️ 策略B优化: 仅当DQS >= 75时才启用收敛检测，确保至少达到"良好"标准
        if current_score < 75:
            # DQS < 75时，禁用收敛检测，继续追求更高质量
            return False, ""

        opt_history = state.get("optimization_history", [])
        if len(opt_history) >= 2:
            # 获取最近3次的DQS分数
            recent_scores = []

            # 当前分数
            recent_scores.append(current_score)

            # 历史分数
            for i in range(min(2, len(opt_history))):
                hist_diagnosis = opt_history[-(i+1)].get("diagnosis", {})
                hist_dqs = hist_diagnosis.get("dqs", {})
                hist_score = hist_dqs.get("total_score", 0)
                if hist_score > 0:
                    recent_scores.append(hist_score)

            # 如果有至少3个分数，检查变化
            if len(recent_scores) >= 3:
                # 计算最大变化
                max_change = 0
                for i in range(len(recent_scores) - 1):
                    change = abs(recent_scores[i] - recent_scores[i+1])
                    max_change = max(max_change, change)

                if max_change < 1.0:
                    avg_score = sum(recent_scores) / len(recent_scores)
                    return True, f"DQS收敛 (连续3次变化<1分, 平均分:{avg_score:.2f})"

        return False, ""

    def _get_severity(self, ratio: float) -> str:
        """
        根据超限比例判断严重性

        Args:
            ratio: 实际值/允许值

        Returns:
            严重性级别: minor/moderate/severe/critical
        """
        if ratio <= 1.0:
            return "none"
        elif ratio <= 1.1:
            return "minor"  # 超限 <= 10%
        elif ratio <= 1.3:
            return "moderate"  # 超限 10-30%
        elif ratio <= 1.5:
            return "severe"  # 超限 30-50%
        else:
            return "critical"  # 超限 > 50%

    def _print_economic_evaluation(self, state: TrussDesignState) -> None:
        """
        打印经济性评估总结（Phase 3.3）

        在优化完成后，对比初始设计和最终设计，评估材料节省和经济效益

        Args:
            state: 当前状态
        """
        try:
            print("\n" + "="*70)
            print("[ECONOMIC EVALUATION] 经济性评估总结")
            print("="*70)

            # 获取优化历史
            opt_history = state.get("optimization_history", [])
            if not opt_history:
                print("\n[INFO] 无优化历史，跳过经济性评估")
                return

            # 获取初始参数和最终参数
            initial_params = opt_history[0].get("params_before", {})
            final_params = state.get("truss_params", {})

            # 提取关键参数
            initial_area = initial_params.get("section", {}).get("area", 0)
            final_area = final_params.get("section", {}).get("area", 0)
            initial_height = initial_params.get("height", 0)
            final_height = final_params.get("height", 0)
            span = final_params.get("span", 0)

            print(f"\n优化迭代次数: {state.get('iteration_count', 0)} 次")
            print(f"\n参数变化对比:")
            print("-"*70)

            # 1. 截面面积变化
            if initial_area > 0:
                area_change_ratio = (final_area / initial_area - 1) * 100
                area_saved_ratio = (1 - final_area / initial_area) * 100 if final_area < initial_area else 0

                print(f"\n截面面积:")
                print(f"  初始值: {initial_area:.0f} mm^2")
                print(f"  最终值: {final_area:.0f} mm^2")
                print(f"  变化率: {area_change_ratio:+.1f}%")

                if final_area < initial_area:
                    print(f"  [SAVING] 节省: {area_saved_ratio:.1f}%")
                elif final_area > initial_area:
                    print(f"  [INCREASE] 增加（安全性优化）")
                else:
                    print(f"  [UNCHANGED] 未变化")

            # 2. 桁架高度变化
            if initial_height > 0:
                height_change_ratio = (final_height / initial_height - 1) * 100
                height_saved_ratio = (1 - final_height / initial_height) * 100 if final_height < initial_height else 0

                print(f"\n桁架高度:")
                print(f"  初始值: {initial_height:.0f} mm")
                print(f"  最终值: {final_height:.0f} mm")
                print(f"  变化率: {height_change_ratio:+.1f}%")

                if final_height < initial_height:
                    print(f"  [SAVING] 节省: {height_saved_ratio:.1f}%")
                elif final_height > initial_height:
                    print(f"  [INCREASE] 增加（刚度优化）")
                else:
                    print(f"  [UNCHANGED] 未变化")

            # 3. 综合材料节省估算
            print(f"\n" + "-"*70)
            print("综合经济性评估:")
            print("-"*70)

            if initial_area > 0 and initial_height > 0:
                # 估算材料用量（简化：面积 × 长度，其中长度与跨度和高度相关）
                # 这里用截面积和高度的乘积作为材料用量的近似指标
                initial_material_index = initial_area * initial_height
                final_material_index = final_area * final_height
                material_saved_ratio = (1 - final_material_index / initial_material_index) * 100

                print(f"\n材料用量指数:")
                print(f"  初始: {initial_material_index/1e6:.2f} (相对值)")
                print(f"  最终: {final_material_index/1e6:.2f} (相对值)")

                if material_saved_ratio > 0:
                    print(f"\n[SUCCESS] 总体材料节省: {material_saved_ratio:.1f}%")
                    print(f"[INFO] 通过 {state.get('iteration_count', 0)} 次优化迭代实现")
                elif material_saved_ratio < -5:
                    print(f"\n[INFO] 材料增加: {-material_saved_ratio:.1f}%")
                    print(f"[INFO] 为满足安全性要求而增强设计")
                else:
                    print(f"\n[INFO] 材料用量基本持平")

            # 4. 优化类型统计
            print(f"\n" + "-"*70)
            print("优化操作统计:")
            print("-"*70)

            increase_count = 0
            decrease_count = 0

            for entry in opt_history:
                for adj in entry.get("adjustments", []):
                    direction = adj.get("optimization_direction", "increase")
                    if direction == "decrease":
                        decrease_count += 1
                    else:
                        increase_count += 1

            print(f"\n安全性优化（增材）: {increase_count} 次")
            print(f"经济性优化（减材）: {decrease_count} 次")

            if decrease_count > 0:
                print(f"\n[INFO] 系统成功识别并优化了过度设计")
            if increase_count > 0:
                print(f"[INFO] 系统确保了结构安全性")

            # 5. 最终利用率
            diagnosis = state.get("diagnosis_result", {})
            stress_ratio = diagnosis.get("stress_ratio", 0)
            disp_ratio = diagnosis.get("displacement_ratio", 0)

            print(f"\n" + "-"*70)
            print("最终设计状态:")
            print("-"*70)
            print(f"\n应力利用率: {stress_ratio:.1%}")
            print(f"挠度利用率: {disp_ratio:.1%}")

            # 判断是否在最优区间
            in_optimal = (self.target_utilization_min <= stress_ratio <= self.target_utilization_max and
                         self.target_utilization_min <= disp_ratio <= self.target_utilization_max)

            if in_optimal:
                print(f"\n[OPTIMAL] 设计达到最优状态（利用率在目标区间 {self.target_utilization_min:.0%}-{self.target_utilization_max:.0%}）")
            elif stress_ratio < self.over_design_threshold or disp_ratio < self.over_design_threshold:
                print(f"\n[INFO] 设计仍较保守（可进一步优化，但已达最大迭代次数）")
            else:
                print(f"\n[OK] 设计合理（接近目标利用率）")

            print("="*70)

        except Exception as e:
            print(f"\n[WARNING] 经济性评估出错: {e}")
            import traceback
            traceback.print_exc()

    def _print_summary(self, diagnosis: Dict[str, Any]) -> None:
        """
        打印诊断摘要

        Args:
            diagnosis: 诊断结果
        """
        print("\n" + "="*70)
        print("[SUMMARY] 诊断摘要")
        print("="*70)

        if diagnosis["is_valid"]:
            print("\n状态: [OK] 设计合格")
            print(f"  应力利用率: {diagnosis['stress_ratio']:.1%}")
            print(f"  挠度利用率: {diagnosis['displacement_ratio']:.1%}")
        else:
            print("\n状态: [FAIL] 设计不合格")
            print(f"\n发现问题: {diagnosis['problem_count']} 个")

            for i, problem in enumerate(diagnosis['problems'], 1):
                print(f"\n问题 {i}: {problem['description']}")
                print(f"  类型: {problem['type']}")
                print(f"  严重性: {problem['severity']}")

                if 'actual_value' in problem and 'allowed_value' in problem:
                    print(f"  实际值: {problem['actual_value']:.2f}")
                    print(f"  允许值: {problem['allowed_value']:.2f}")

                if 'excess_percentage' in problem:
                    print(f"  超限: {problem['excess_percentage']:.1f}%")

        # 显示DQS评分摘要
        if "dqs" in diagnosis:
            dqs = diagnosis["dqs"]
            print(f"\n设计质量评分 (DQS): {dqs['total_score']:.2f}/100 - {dqs['grade']}")

        print(f"\n下一步动作: {diagnosis['next_action']}")
        print("="*70)


# 创建单例实例
diagnosis_node_instance = DiagnosisNode()


def diagnosis_node(state: TrussDesignState) -> TrussDesignState:
    """
    诊断节点的包装函数

    Args:
        state: 当前状态

    Returns:
        更新后的状态
    """
    return diagnosis_node_instance.diagnose(state)
