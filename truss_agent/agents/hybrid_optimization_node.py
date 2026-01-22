"""
Hybrid Optimization Node - 混合优化节点
结合LLM智能优化和传统算法的可靠性
"""
import sys
from pathlib import Path
from typing import Dict, Any, List
import copy
import json

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.state import TrussDesignState, add_log


class HybridOptimizationNode:
    """混合优化节点 - LLM优先 + 传统算法兜底"""

    def __init__(self, enable_llm=True, llm_timeout=10):
        """
        初始化混合优化节点

        Args:
            enable_llm: 是否启用LLM优化
            llm_timeout: LLM调用超时时间（秒）
        """
        self.enable_llm = enable_llm
        self.llm_timeout = llm_timeout

        # 传统算法配置
        self.max_adjustment_ratio = 1.0
        self.min_adjustment_ratio = 0.05
        self.target_utilization_min = 0.75
        self.target_utilization_max = 0.90

        # 统计信息
        self.stats = {
            "llm_success": 0,
            "llm_failed": 0,
            "traditional_used": 0
        }

        print("[OK] 混合优化节点初始化完成")
        print(f"[INFO] LLM优化: {'启用' if enable_llm else '禁用'}")
        print(f"[INFO] LLM超时: {llm_timeout}秒")
        print("[P0-ENHANCEMENT] 3D高跨比约束感知已激活")

    def optimize(self, state: TrussDesignState) -> TrussDesignState:
        """
        混合优化主流程

        流程：
        1. 尝试LLM优化（如果启用）
        2. 验证LLM建议
        3. 失败则回退到传统算法
        """
        print("\n" + "="*70)
        print("[HYBRID OPTIMIZATION] 混合优化节点")
        print("="*70)

        state = add_log(state, "开始混合优化")

        try:
            diagnosis = state.get("diagnosis_result")
            if not diagnosis:
                print("[ERROR] 无诊断结果")
                state["error_message"] = "缺少诊断结果"
                state["next_action"] = "error"
                return state

            # 检查是否需要优化
            is_valid = diagnosis.get("is_valid")
            has_optimization_potential = diagnosis.get("has_optimization_potential", False)

            if is_valid and not has_optimization_potential:
                print("[INFO] 设计已达最优，无需优化")
                state["next_action"] = "generate_cad"
                return state

            current_params = state["truss_params"]
            iteration_count = state.get("iteration_count", 0)

            print(f"\n[INFO] 当前迭代: {iteration_count + 1}/{state.get('max_iterations', 8)}")

            # 创建历史记录 (v2.1.2: 添加DQS记录)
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

            adjustments = []
            optimization_method = "unknown"

            # ===== 新增：增加分段数策略（v2.1 - 针对刚度控制型设计）=====
            optimization_target = diagnosis.get("optimization_target", "dqs_driven")
            if optimization_target == "increase_segments":
                print("\n[INCREASE_SEGMENTS] 检测到增加分段数优化模式")
                suggested_segments = diagnosis.get("suggested_segments", 6)
                current_segments = current_params.get("segments", 4)

                print(f"  当前分段数: {current_segments}")
                print(f"  建议分段数: {suggested_segments}")
                print(f"  原因: 刚度控制型设计，增加分段数可显著改善挠度")

                adjustments = [{
                    "parameter": "segments",
                    "reason": f"刚度控制型设计：增加分段数从{current_segments}到{suggested_segments}改善挠度",
                    "severity": "stiffness_optimization",
                    "adjustment_type": "set",
                    "adjustment_value": suggested_segments,
                    "adjustment_ratio": (suggested_segments / current_segments) - 1,
                    "optimization_direction": "increase"
                }]
                optimization_method = "increase_segments"

                print(f"[OK] 增加分段数优化方案生成完成")

            # ===== 经济性优先模式检测（v2.0 - 考虑挠度安全裕度）=====
            elif optimization_target == "economy_priority":
                print("\n[ECONOMY_PRIORITY] 检测到经济性优先优化模式")
                target_stress_ratio = diagnosis.get("target_stress_ratio", 0.70)
                current_stress_ratio = diagnosis.get("stress_ratio", 0)
                current_displacement_ratio = diagnosis.get("displacement_ratio", 0)
                current_area = current_params.get("section", {}).get("area", 2000)

                print(f"  当前应力利用率: {current_stress_ratio*100:.1f}%")
                print(f"  当前挠度利用率: {current_displacement_ratio*100:.1f}%")
                print(f"  目标应力利用率: {target_stress_ratio*100:.1f}%")

                if current_stress_ratio > 0 and current_stress_ratio < target_stress_ratio:
                    # ===== 智能减材计算：同时考虑应力和挠度约束 =====

                    # 1. 基于应力目标计算理想减材比例
                    stress_based_factor = current_stress_ratio / target_stress_ratio

                    # 2. 基于挠度安全裕度计算允许的最大减材比例
                    # 挠度与截面积的关系较弱（主要受高度影响），但仍需留安全裕度
                    # 安全策略：确保减材后挠度不超过90%
                    DEFLECTION_SAFETY_LIMIT = 0.90  # 挠度安全上限90%

                    if current_displacement_ratio >= DEFLECTION_SAFETY_LIMIT:
                        # 挠度已达安全上限，禁止减材
                        print(f"[SAFETY_BLOCK] 挠度利用率{current_displacement_ratio*100:.1f}% >= 安全上限{DEFLECTION_SAFETY_LIMIT*100:.0f}%")
                        print(f"[SAFETY_BLOCK] 禁止减材优化，避免挠度超限")
                        state["next_action"] = "generate_cad"
                        return state

                    # 计算挠度允许的减材裕度（保守估计：截面积减小10%会使挠度增加约5%）
                    deflection_headroom = DEFLECTION_SAFETY_LIMIT - current_displacement_ratio  # 剩余挠度裕度
                    max_reduction_by_deflection = deflection_headroom / 0.5  # 0.5 = 挠度对截面积变化的敏感系数（保守估计）
                    max_reduction_by_deflection = min(max_reduction_by_deflection, 0.15)  # 最多减15%

                    deflection_based_factor = 1.0 - max_reduction_by_deflection

                    print(f"  [计算] 应力目标允许减材至: {stress_based_factor*100:.1f}%（{(1-stress_based_factor)*100:.1f}%减幅）")
                    print(f"  [计算] 挠度安全允许减材至: {deflection_based_factor*100:.1f}%（{(1-deflection_based_factor)*100:.1f}%减幅）")

                    # 3. 取两者中更保守的方案（较大的因子 = 较小的减幅）
                    safe_reduction_factor = max(stress_based_factor, deflection_based_factor)

                    # 4. 再应用全局减材上限（单次最多减15%）
                    GLOBAL_MAX_REDUCTION = 0.15
                    final_reduction_factor = max(safe_reduction_factor, 1.0 - GLOBAL_MAX_REDUCTION)

                    new_area = current_area * final_reduction_factor
                    adjustment_ratio = (new_area / current_area) - 1

                    print(f"  [最终方案] 截面积调整: {current_area:.0f} -> {new_area:.0f} mm^2 ({adjustment_ratio*100:+.1f}%)")

                    # 5. 安全检查：如果减幅小于3%，认为优化空间不足，直接结束
                    if abs(adjustment_ratio) < 0.03:
                        print(f"[INFO] 减材幅度{abs(adjustment_ratio)*100:.1f}% < 3%，优化空间不足，停止优化")
                        state["next_action"] = "generate_cad"
                        return state

                    adjustments = [{
                        "parameter": "section.area",
                        "reason": f"经济性优先（安全减材）：应力{current_stress_ratio*100:.1f}%→目标{target_stress_ratio*100:.1f}%，挠度裕度限制{(1-deflection_based_factor)*100:.1f}%",
                        "severity": "economy_optimization",
                        "adjustment_type": "multiply",
                        "adjustment_value": new_area / current_area,
                        "adjustment_ratio": adjustment_ratio,
                        "optimization_direction": "decrease"
                    }]
                    optimization_method = "economy_priority"

                    print(f"[OK] 经济性优先优化方案生成完成（已考虑挠度安全约束）")
                else:
                    print(f"[INFO] 当前应力利用率{current_stress_ratio*100:.1f}%已达标或超过目标，跳过经济性优化")
                    state["next_action"] = "generate_cad"
                    return state

            # 尝试LLM优化（仅当未使用经济性优先模式时）
            if not adjustments and self.enable_llm:
                print("\n[LLM优化] 尝试使用DeepSeek优化...")

                llm_result = self._try_llm_optimization(state)

                if llm_result["success"]:
                    # Phase 5.2: 传递挠度利用率给验证函数
                    params_with_context = current_params.copy()
                    params_with_context["_current_displacement_ratio"] = diagnosis.get("displacement_ratio", 0)

                    # 验证LLM建议
                    if self._validate_llm_suggestion(llm_result["adjustments"], params_with_context):
                        adjustments = self._convert_llm_to_adjustments(llm_result["adjustments"])
                        optimization_method = "llm"
                        self.stats["llm_success"] += 1

                        print(f"[OK] 采用LLM优化建议")
                        # 安全打印策略（避免特殊字符编码问题）
                        strategy = llm_result.get('strategy', 'N/A')
                        try:
                            print(f"[INFO] 策略: {strategy}")
                        except UnicodeEncodeError as e:
                            # 修复: 记录原始错误供调试，并使用更鲁棒的转换方式
                            import logging
                            logger = logging.getLogger(__name__)
                            logger.debug(f"Unicode编码错误: {e}, 原始策略: {repr(strategy)}")

                            # 使用ASCII安全编码
                            safe_strategy = strategy.encode('ascii', 'replace').decode('ascii')
                            print(f"[INFO] 策略: {safe_strategy}")
                            print(f"[DEBUG] 原始策略包含特殊Unicode字符，已转换显示")

                        # 保存LLM原始响应
                        history_entry["llm_response"] = llm_result.get("raw_response", "")
                    else:
                        print("[WARNING] LLM建议验证失败，回退到传统算法")
                        self.stats["llm_failed"] += 1
                else:
                    print(f"[WARNING] LLM调用失败: {llm_result.get('error', 'unknown')}")
                    self.stats["llm_failed"] += 1

            # 回退到传统算法
            if not adjustments:
                print("\n[传统算法] 使用规则引擎优化...")
                problems = diagnosis.get("problems", [])
                adjustments = self._traditional_optimization(problems, current_params, diagnosis)
                optimization_method = "traditional"
                self.stats["traditional_used"] += 1

            if not adjustments:
                print("[WARNING] 无法生成优化方案")
                state["next_action"] = "generate_cad"
                return state

            # 应用调整
            new_params = self._apply_adjustments(current_params, adjustments)

            # 打印调整摘要
            self._print_adjustment_summary(current_params, new_params, adjustments, optimization_method)

            # 更新状态
            history_entry["params_after"] = copy.deepcopy(new_params)
            history_entry["adjustments"] = adjustments
            history_entry["optimization_method"] = optimization_method

            state["truss_params"] = new_params
            state["iteration_count"] = iteration_count + 1
            state["optimization_history"].append(history_entry)
            state["next_action"] = "analyze"

            state = add_log(state, f"优化完成: 迭代{iteration_count + 1} ({optimization_method})")

            print(f"\n[OK] 参数优化完成（方法: {optimization_method}）")
            print(f"[STATS] LLM成功:{self.stats['llm_success']} | LLM失败:{self.stats['llm_failed']} | 传统算法:{self.stats['traditional_used']}")

        except Exception as e:
            print(f"\n[ERROR] 优化出错: {e}")
            state["error_message"] = str(e)
            state["next_action"] = "error"
            state = add_log(state, f"优化出错: {e}")
            import traceback
            traceback.print_exc()

        return state

    def _build_optimization_prompt(self, diagnosis, current_params):
        """构建LLM优化提示词"""

        # 格式化问题列表
        problems_text = ""
        for i, problem in enumerate(diagnosis.get("problems", []), 1):
            ptype = problem.get("type", "unknown")
            desc = problem.get("description", "")
            problems_text += f"  {i}. {ptype}: {desc}\n"

        # 检测是否为3D桁架 (Phase 5)
        from workflows.state import is_3d_truss
        is_3d = is_3d_truss(current_params)

        # 【Phase 5.2 安全阈值检查】挠度利用率安全阈值
        displacement_ratio = diagnosis.get('displacement_ratio', 0)
        stress_ratio = diagnosis.get('stress_ratio', 0)
        DEFLECTION_SAFETY_THRESHOLD = 0.85  # 85%

        # ⭐ 新增：应力利用率保护检查
        STRESS_PROTECTION_THRESHOLD = 0.50  # 50% (从40%提升到50%，更严格)
        stress_protection_warning = ""

        # 修复：移除displacement_ratio<1.5的限制，只要应力利用率低就警告
        if stress_ratio > 0 and stress_ratio < STRESS_PROTECTION_THRESHOLD:
            # 应力利用率过低，禁止增加高度（无论挠度多少）
            stress_protection_warning = f"""
【严重警告 - 应力利用率保护机制】
当前应力利用率: {stress_ratio*100:.1f}% << {STRESS_PROTECTION_THRESHOLD*100:.0f}% (保护阈值)
当前挠度利用率: {displacement_ratio*100:.1f}%

⚠️ **经济性风险**: 应力利用率过低说明强度严重过剩，材料浪费严重！

🚫 **禁止的操作**:
  - **绝对禁止增加height参数**！
  - 理由：增加高度会进一步降低应力利用率，恶化经济性
  - 示例：应力30% → 增加height → 应力降至20% → DQS分数大幅下降 ❌

✅ **允许的操作** (优先级排序):
  1. **保持height不变，增大section.area** (推荐) ⭐⭐⭐⭐⭐
     - 既能改善挠度，又能保持应力利用率
     - 建议幅度：+50%~+100% (根据挠度超限程度)

  2. **增加segments_x/y** (如果是3D桁架) ⭐⭐⭐⭐
     - 网格细化对挠度改善显著
     - 不影响应力利用率

  3. **如果挠度超限>150%（严重超限）**
     - 可以适度增加height（最多+20%）
     - 但必须同时增大section.area以平衡应力利用率

❌ 错误示例:
  应力{stress_ratio*100:.1f}%, 挠度{displacement_ratio*100:.1f}% → 增加height +30%
  → 应力降至{stress_ratio*0.77*100:.1f}%, 经济性恶化 ❌

✅ 正确示例:
  应力{stress_ratio*100:.1f}%, 挠度{displacement_ratio*100:.1f}% → 增大section.area +75%
  → 应力保持{stress_ratio*100:.1f}%, 挠度改善 ✅
"""

        # 判断是否允许减材
        allow_reduction = displacement_ratio < DEFLECTION_SAFETY_THRESHOLD
        reduction_warning = ""

        if not allow_reduction:
            reduction_warning = f"""
【严重警告 - 禁止减材优化】
当前挠度利用率: {displacement_ratio*100:.1f}% >= 安全阈值 {DEFLECTION_SAFETY_THRESHOLD*100:.0f}%
**绝对禁止**进行任何减材优化（降低height/section.area）！
任何减材操作都会导致挠度超限，造成设计失败。
本轮优化策略：
  - 如果已满足要求(is_valid=true)，直接停止优化，不要减材
  - 如果挠度超限，必须增材（增加height或section.area或segments）
"""
        elif displacement_ratio >= 0.75:
            # 75%-85%之间，允许减材但必须极度谨慎
            reduction_warning = f"""
【警告 - 减材优化风险极高】
当前挠度利用率: {displacement_ratio*100:.1f}% (接近安全阈值{DEFLECTION_SAFETY_THRESHOLD*100:.0f}%)
如果进行减材优化，必须：
  1. 减材幅度严格限制在 -5% 以内
  2. 优先调整section.area，不要调整height
  3. 减材后挠度利用率不得超过 90%
"""

        # 【P0优化 - 方案A】检测3D桁架高跨比约束冲突
        height_span_constraint_warning = ""
        if is_3d:
            height = current_params.get('height', 0)
            span_x = current_params.get('span_x', 24000)
            span_y = current_params.get('span_y', 12000)
            span = max(span_x, span_y)
            current_height_span_ratio = height / span if span > 0 else 0

            # 3D桁架硬约束上限
            HARD_MAX_RATIO_3D = 0.15

            # 检查是否接近或达到硬约束上限
            if current_height_span_ratio >= HARD_MAX_RATIO_3D * 0.95:  # 95%接近上限
                # 检查是否存在挠度超限问题
                problems = diagnosis.get('problems', [])
                has_displacement_problem = any(p.get('type') == 'displacement_exceeded' for p in problems)

                if has_displacement_problem:
                    height_span_constraint_warning = f"""
【严重约束冲突警告 - 3D桁架高跨比已达上限】
当前高跨比: {current_height_span_ratio:.3f} (硬约束上限: {HARD_MAX_RATIO_3D})
当前高度: {height:.0f} mm, 有效跨度: {span:.0f} mm

⚠️ **关键冲突**: 同时存在以下两个问题:
  1. 挠度超限 (需要增加刚度)
  2. 高跨比已达上限 (不能再增加高度)

🚫 **绝对禁止的操作**:
  - 禁止建议增加height参数！(会被硬约束强制限制，导致死循环)
  - 禁止建议减小span参数！(跨度是设计要求，不可变)

✅ **唯一有效的优化策略** (按优先级执行):

  策略1: 网格细化 (最有效 - 推荐) ⭐⭐⭐⭐⭐
    - 增加segments_x: {current_params.get('segments_x', 8)} → {current_params.get('segments_x', 8) + 4}
    - 增加segments_y: {current_params.get('segments_y', 4)} → {current_params.get('segments_y', 4) + 2}
    - 理由: 挠度 ∝ L⁴，节点数翻倍可使挠度降至1/16
    - confidence建议: 0.9 (极高)

  策略2: 改变网格形式 (辅助 - 如果策略1不足) ⭐⭐⭐⭐
    - grid_pattern: "orthogonal" → "diagonal" 或 "star"
    - 刚度提升: diagonal(+30-50%), star(+50-70%)
    - confidence建议: 0.85

  策略3: 增大截面面积 (辅助) ⭐⭐⭐
    - section.area 增加 15-25%
    - 理由: 辅助提升整体刚度
    - confidence建议: 0.8

示例正确建议:
{{
    "adjustments": [
        {{"parameter": "segments_x", "current_value": {current_params.get('segments_x', 8)}, "suggested_value": {current_params.get('segments_x', 8) + 4}, "reason": "高跨比达上限，网格细化改善挠度", "confidence": 0.9}},
        {{"parameter": "segments_y", "current_value": {current_params.get('segments_y', 4)}, "suggested_value": {current_params.get('segments_y', 4) + 2}, "reason": "配合X向细化", "confidence": 0.9}},
        {{"parameter": "section.area", "current_value": {current_params.get('section', {}).get('area', 2000)}, "suggested_value": {int(current_params.get('section', {}).get('area', 2000) * 1.2)}, "reason": "辅助增强刚度", "confidence": 0.8}}
    ],
    "strategy": "高跨比约束下的网格细化策略",
    "expected_improvement": "通过网格细化显著降低挠度"
}}

❌ 错误示例 (会被拒绝):
  - {{"parameter": "height", ...}}  ← 违反约束，会导致死循环
"""

        # 构建参数描述
        if is_3d:
            params_desc = f"""- 桁架类型: {current_params.get('truss_type', 'N/A')} (3D空间桁架)
- X方向跨度: {current_params.get('span_x', 0)} mm
- Y方向跨度: {current_params.get('span_y', 0)} mm
- 高度: {current_params.get('height', 0)} mm
- X方向分段: {current_params.get('segments_x', 0)}
- Y方向分段: {current_params.get('segments_y', 0)}
- 截面面积: {current_params.get('section', {}).get('area', 0)} mm^2"""
        else:
            params_desc = f"""- 桁架类型: {current_params.get('truss_type', 'N/A')} (2D平面桁架)
- 跨度: {current_params.get('span', 0)} mm
- 高度: {current_params.get('height', 0)} mm
- 截面面积: {current_params.get('section', {}).get('area', 0)} mm^2"""

        prompt = f"""你是一位资深结构工程师，正在优化桁架结构设计。

【当前设计参数】
{params_desc}

【诊断结果】
问题数量: {len(diagnosis.get('problems', []))}
{problems_text}

应力利用率: {diagnosis.get('stress_ratio', 0)*100:.1f}%
挠度利用率: {diagnosis.get('displacement_ratio', 0)*100:.1f}%

{stress_protection_warning}

{height_span_constraint_warning}

{reduction_warning}

【工程约束】
1. 应力不得超过215 MPa (GB 50017-2017 Q235钢)
2. 挠度不得超过跨度/250
3. 2D桁架高跨比建议: 0.1-0.2之间
4. 3D桁架高跨比建议: 0.05-0.10之间 (推荐 1/15)
5. 3D桁架长宽比建议: <= 2.0
6. 单次调整幅度约束：
   - 增材优化（解决超限）：+20% ~ +100%
   - 减材优化（经济性优化）：-5% ~ -15% (严格限制，避免震荡)
   - 高度参数对刚度影响极大，减材时尤其谨慎，建议幅度 -5% ~ -10%

【任务】
请给出优化建议，严格按以下JSON格式返回（不要添加任何其他文字）：

{{
    "adjustments": [
        {{
            "parameter": "height",
            "current_value": {current_params.get('height', 0)},
            "suggested_value": <新值，必须是具体数字>,
            "reason": "<调整原因>",
            "confidence": <0-1之间的置信度>
        }}
    ],
    "strategy": "<优化策略总结>",
    "expected_improvement": "<预期改进效果>"
}}

注意：
- 2D桁架parameter可选: "height", "section.area"
- 3D桁架parameter可选: "height", "section.area", "segments_x", "segments_y", "grid_pattern"
- segments_x/y必须是整数（建议范围: 4-40，上限已提升至40）
- grid_pattern可选值: "orthogonal"(正交), "diagonal"(正放四角锥), "star"(星形)
- suggested_value必须是正数
- 如果有多个问题，可以在adjustments数组中添加多个调整
- confidence < 0.5的建议将被拒绝

【参数影响分析】
- 高度(height) → 主要影响挠度（刚度 ∝ height³，影响非常大）
- 截面面积(section.area) → 主要影响应力（强度 ∝ area，影响线性）
- 节点数(segments_x/y) → 影响挠度（挠度 ∝ L⁴，L为节间距，影响极大）
  * 节点数翻倍 → 节间距减半 → 挠度降为1/16
  * 这是改善挠度最有效的手段之一
- 网格形式(grid_pattern) → 影响整体刚度
  * orthogonal(正交): 刚度基准
  * diagonal(正放四角锥): 刚度提升30-50%
  * star(星形): 刚度提升50-70%

【优化策略指导 - 按优先级执行】

情况A：挠度严重超限 + 高跨比已达上限（3D桁架常见）
  → **最优策略：网格细化 + 改变网格形式**
  → 具体：
     1. 增加segments_x/y（如8→12，4→6）
     2. 如仍不足，改变grid_pattern（orthogonal → diagonal）
     3. 辅助增大section.area（10-20%）
  → 理由：高度受硬约束限制，网格细化对挠度改善最显著（L⁴关系）
  → 示例：挠度比2.5，高跨比0.15（上限）→ segments_x:8→12, segments_y:4→6

情况B：挠度超限 + 高跨比正常
  → **优先增加高度** 20-50%，截面面积保持不变或微调(±5%)
  → 理由：高度对挠度影响是三次方关系，是控制挠度的最有效手段
  → 示例：挠度比2.6，应力比1.01，高跨比0.12 → 增加height +30%

情况C：应力超限 + 挠度接近合格（挠度比 < 1.2）
  → **优先增加截面面积** 20-50%，高度保持不变或微调(±5%)
  → 理由：截面面积直接影响应力，避免不必要的高度调整
  → 示例：应力比1.5，挠度比0.9 → 增加section.area +40%

情况D：两者都严重超限（应力比 > 1.5 且 挠度比 > 1.5）
  → **同时增加**，但高度优先：height +30-50%, section.area +20-30%
  → 如高度受限，采用：segments_x/y增加 + section.area增加
  → 理由：需要全面加强结构

情况E：两者都略微超限（应力比 < 1.5 且 挠度比 < 1.5）
  → 根据超限程度分配调整：超限更严重的参数调整幅度更大
  → 示例：应力比1.2，挠度比1.4 → 增加height +25%, section.area +15%

情况F：过度设计（利用率 < 60%）

  **核心原则：目标是让利用率接近75-90%，不是继续降低！**

  → **正确理解**：
    * 应力利用率10% = 材料浪费90%，需要减小截面积
    * 挠度利用率50% = 高度过大，可以适当降低
    * 目标：让利用率提升到75-90%区间（最优经济性）

  → **减材操作指南**：
    1. **优先减截面积**：section.area减小5-8%
       * 影响：应力利用率上升（变好）
       * 副作用：挠度略微增大

    2. **谨慎减高度**：height最多减5%
       * 影响：挠度利用率上升（刚度降低）
       * 警告：高度影响是三次方关系，减5%→刚度降14%

    3. **禁止同时大幅减材**：
       * ❌ 同时减section.area和height超过10%
       * ✓ 单次只调整一个参数，或多个参数总幅度<10%

  → **正确示例**：
    * 应力利用率10%，挠度利用率50% → 减section.area -8%
      理由：应力太低，减小截面让利用率提升到~22%

    * 应力利用率20%，挠度利用率30% → 减section.area -5%
      理由：都偏低，小幅减材提升经济性

  → **错误示例（切勿模仿）**：
    * ❌ 应力利用率20% → 增大section.area +50%
      错误：应力已经很低，增大截面只会更浪费

    * ❌ 应力利用率10% → 增大section.area +100%
      错误：严重背离优化目标，应该减材而不是增材

    * ❌ 挠度利用率50% → 增大height +30%
      错误：挠度已经很低，增高只会更浪费

  → **何时停止优化**：
    * 利用率已在60-95%区间 → 接受当前设计
    * DQS评分>60且连续2轮合格 → 接受当前设计
    * 利用率<5%且继续增材 → 错误方向，应该减材

【关键约束 - Phase 5.1 震荡修复加强】
1. 单次调整幅度：
   - 增材优化：+20%~+100% (解决超限问题)
   - 减材优化：-5%~-10% (严格限制，Phase 5.1从-15%收紧到-10%)
2. 高度参数特殊约束（影响最大）：
   - 增材：+20%~+50%
   - 减材：**最多-8%** (Phase 5.1从-10%收紧到-8%)
3. 震荡避免机制：
   - 如果上一轮刚增材，本轮减材幅度应≤5%
   - 如果上一轮刚满足要求，本轮减材幅度应≤8%
4. 优先级：安全性 >> 经济性，宁可过度设计，不可欠安全
"""
        return prompt

    def _try_llm_optimization(self, state, max_retries=1):
        """尝试LLM优化"""
        try:
            from utils.llm_client import LLMClient

            diagnosis = state["diagnosis_result"]
            current_params = state["truss_params"]

            prompt = self._build_optimization_prompt(diagnosis, current_params)

            llm_client = LLMClient()

            for attempt in range(max_retries):
                try:
                    result = llm_client.chat(
                        messages=[
                            {"role": "system", "content": "你是结构工程优化专家，必须严格按JSON格式返回优化建议。"},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.1,  # Phase 5.2: 从0.3降低到0.1以提高决策一致性
                        max_tokens=1000,
                        max_retries=1,
                        retry_delay=1.0
                    )

                    if not result["success"]:
                        continue

                    # 解析JSON
                    llm_output = result["content"].strip()

                    # 提取JSON（处理markdown代码块）
                    if "```json" in llm_output:
                        llm_output = llm_output.split("```json")[1].split("```")[0].strip()
                    elif "```" in llm_output:
                        llm_output = llm_output.split("```")[1].split("```")[0].strip()

                    suggestion = json.loads(llm_output)

                    return {
                        "success": True,
                        "adjustments": suggestion.get("adjustments", []),
                        "strategy": suggestion.get("strategy", ""),
                        "expected_improvement": suggestion.get("expected_improvement", ""),
                        "raw_response": result["content"]
                    }

                except json.JSONDecodeError as e:
                    print(f"[WARNING] JSON解析失败 (尝试{attempt+1}/{max_retries}): {e}")
                    if attempt == max_retries - 1:
                        return {"success": False, "error": f"JSON解析失败: {e}"}
                    continue

            return {"success": False, "error": "达到最大重试次数"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _validate_llm_suggestion(self, adjustments, current_params):
        """验证LLM建议的合理性 (Phase 5: 支持3D参数, Phase 5.2: 挠度安全检查, P0: 高跨比约束冲突检测)"""

        if not adjustments or len(adjustments) == 0:
            print("[INVALID] 无调整建议")
            return False

        # 检测是否为3D桁架
        from workflows.state import is_3d_truss
        is_3d = is_3d_truss(current_params)

        # 【Phase 5.2】获取当前挠度利用率进行安全检查
        # 需要从state中获取，这里通过diagnosis_result传递
        # 但validate方法没有直接访问state，需要增加参数传递
        # 为了不破坏现有接口，我们在这里通过current_params的特殊字段传递
        displacement_ratio = current_params.get("_current_displacement_ratio", 0)

        # 允许的参数列表
        if is_3d:
            allowed_params = ["height", "section.area", "segments_x", "segments_y", "grid_pattern"]
        else:
            allowed_params = ["height", "section.area"]

        allowed_grid_patterns = ["orthogonal", "diagonal", "star", "chequer"]

        # 【Phase 5.2】挠度安全阈值
        DEFLECTION_SAFETY_THRESHOLD = 0.85

        # 【P0优化 - 方案B】预先计算3D桁架高跨比约束
        height_span_limit_violated = False
        if is_3d:
            current_height = current_params.get('height', 0)
            span_x = current_params.get('span_x', 24000)
            span_y = current_params.get('span_y', 12000)
            span = max(span_x, span_y)
            HARD_MAX_RATIO_3D = 0.15

            # 检查所有涉及height的建议
            for adj in adjustments:
                if adj.get("parameter") == "height":
                    suggested_height = adj.get("suggested_value", 0)
                    if span > 0:
                        projected_ratio = suggested_height / span
                        # 检查是否会超过硬约束（留5%安全裕度）
                        if projected_ratio > HARD_MAX_RATIO_3D * 0.95:
                            height_span_limit_violated = True
                            print(f"[INVALID-P0约束冲突] 3D桁架height建议{suggested_height:.0f}mm会导致高跨比{projected_ratio:.3f}超过硬约束上限{HARD_MAX_RATIO_3D}")
                            print(f"[INVALID-P0约束冲突] 当前跨度{span:.0f}mm，建议最大高度{span * HARD_MAX_RATIO_3D:.0f}mm")
                            print(f"[INVALID-P0约束冲突] 推荐策略：使用segments_x/y网格细化代替增加高度")
                            return False

        for adj in adjustments:
            param = adj.get("parameter")
            current = adj.get("current_value", 0)
            suggested = adj.get("suggested_value", 0)
            confidence = adj.get("confidence", 0)

            # 检查1：参数名
            if param not in allowed_params:
                print(f"[INVALID] 非法参数: {param} (允许: {allowed_params})")
                return False

            # 检查2：grid_pattern的特殊验证
            if param == "grid_pattern":
                if not isinstance(suggested, str) or suggested not in allowed_grid_patterns:
                    print(f"[INVALID] grid_pattern必须是: {allowed_grid_patterns}，当前: {suggested}")
                    return False
                # grid_pattern不需要后续的数值检查
                continue

            # 检查3：正数值
            if suggested <= 0:
                print(f"[INVALID] 非正数: {suggested}")
                return False

            # 检查4：调整幅度（-50% ~ +100%）+ Phase 5.2 减材安全检查
            if current > 0:
                ratio = (suggested / current - 1)
                if ratio < -0.5 or ratio > 1.0:
                    print(f"[INVALID] 调整幅度超出范围: {ratio*100:.1f}% (允许: -50% ~ +100%)")
                    return False

                # 【Phase 5.2】减材安全检查
                if ratio < 0:  # 减材操作
                    # 检查参数类型：height和section.area会影响刚度
                    if param in ["height", "section.area"]:
                        # 检查挠度利用率
                        if displacement_ratio >= DEFLECTION_SAFETY_THRESHOLD:
                            print(f"[INVALID-安全] 挠度利用率{displacement_ratio*100:.1f}% >= {DEFLECTION_SAFETY_THRESHOLD*100:.0f}%，禁止减材优化")
                            print(f"[INVALID-安全] 尝试将{param}从{current}降低到{suggested}（{ratio*100:.1f}%）会导致挠度超限")
                            return False
                        elif displacement_ratio >= 0.75:
                            # 75%-85%之间：允许但严格限制幅度
                            if param == "height" and ratio < -0.05:
                                print(f"[INVALID-安全] 挠度利用率{displacement_ratio*100:.1f}%接近阈值，height减材幅度不得超过-5%（当前{ratio*100:.1f}%）")
                                return False
                            elif param == "section.area" and ratio < -0.08:
                                print(f"[INVALID-安全] 挠度利用率{displacement_ratio*100:.1f}%接近阈值，section.area减材幅度不得超过-8%（当前{ratio*100:.1f}%）")
                                return False

            # 检查5：分段数必须是整数且>= 2
            if param in ["segments_x", "segments_y"]:
                if not isinstance(suggested, int) or suggested < 2 or suggested > 20:
                    print(f"[INVALID] {param}必须是整数且在2-20之间: {suggested}")
                    return False

            # 检查6：置信度
            if confidence < 0.5:
                print(f"[LOW CONFIDENCE] 置信度不足: {confidence:.2f} < 0.5")
                return False

        return True

    def _convert_llm_to_adjustments(self, llm_adjustments):
        """将LLM格式转换为内部格式 (支持grid_pattern等特殊参数)"""
        adjustments = []

        for adj in llm_adjustments:
            param = adj.get("parameter")
            current = adj.get("current_value", 0)
            suggested = adj.get("suggested_value", 0)

            # 特殊处理: grid_pattern是字符串，不是数值
            if param == "grid_pattern":
                adjustments.append({
                    "parameter": param,
                    "reason": adj.get("reason", "LLM建议改变网格形式"),
                    "severity": "llm",
                    "adjustment_type": "set",
                    "adjustment_value": suggested,  # 字符串值
                    "adjustment_ratio": 0,  # 不适用
                    "optimization_direction": "change",
                    "confidence": adj.get("confidence", 0.8)
                })
            # segments_x/y使用set类型
            elif param in ["segments_x", "segments_y"]:
                adjustments.append({
                    "parameter": param,
                    "reason": adj.get("reason", "LLM建议"),
                    "severity": "llm",
                    "adjustment_type": "set",
                    "adjustment_value": int(suggested),
                    "adjustment_ratio": (suggested / current - 1) if current > 0 else 0,
                    "optimization_direction": "increase" if suggested > current else "decrease",
                    "confidence": adj.get("confidence", 0.8)
                })
            # 常规数值参数
            elif current > 0 and suggested > 0:
                adjustment_value = suggested / current
                adjustment_ratio = adjustment_value - 1

                adjustments.append({
                    "parameter": param,
                    "reason": adj.get("reason", "LLM建议"),
                    "severity": "llm",
                    "adjustment_type": "multiply",
                    "adjustment_value": adjustment_value,
                    "adjustment_ratio": adjustment_ratio,
                    "optimization_direction": "increase" if adjustment_ratio > 0 else "decrease",
                    "confidence": adj.get("confidence", 0.8)
                })

        return adjustments

    def _traditional_optimization(self, problems, current_params, diagnosis=None):
        """传统规则引擎优化（兜底方案）(Phase 5: 支持3D参数)

        Args:
            problems: 诊断发现的问题列表
            current_params: 当前参数
            diagnosis: 完整的诊断结果（可选，用于高级决策）
        """
        adjustments = []

        # 检测是否为3D桁架
        from workflows.state import is_3d_truss
        is_3d = is_3d_truss(current_params)

        # 获取当前应力和挠度利用率（用于智能决策）
        stress_ratio = diagnosis.get("stress_ratio", 0) if diagnosis else 0
        displacement_ratio = diagnosis.get("displacement_ratio", 0) if diagnosis else 0

        print(f"\n{'='*70}")
        print(f"[TRADITIONAL-DEBUG] _traditional_optimization called")
        print(f"[TRADITIONAL-DEBUG] problems count: {len(problems)}")
        print(f"[TRADITIONAL-DEBUG] diagnosis object: {'exists' if diagnosis else 'none'}")
        print(f"[TRADITIONAL-STATUS] stress_ratio={stress_ratio*100:.1f}%, displacement_ratio={displacement_ratio*100:.1f}%")
        print(f"{'='*70}\n")

        # 检查是否有高跨比问题
        height_span_problem = None
        for problem in problems:
            if problem.get("type") == "height_span_ratio_out_of_range":
                height_span_problem = problem
                break

        for problem in problems:
            problem_type = problem.get("type")
            severity = problem.get("severity", "minor")

            if problem_type == "stress_exceeded":
                excess_percentage = problem.get("excess_percentage", 0)
                adjustment_ratio = self._calculate_adjustment_ratio(excess_percentage, severity)

                adjustments.append({
                    "parameter": "section.area",
                    "reason": f"应力超限 {excess_percentage:.1f}%",
                    "severity": severity,
                    "adjustment_type": "multiply",
                    "adjustment_value": 1 + adjustment_ratio,
                    "adjustment_ratio": adjustment_ratio,
                    "optimization_direction": "increase"
                })

            elif problem_type == "displacement_exceeded":
                excess_percentage = problem.get("excess_percentage", 0)
                adjustment_ratio = self._calculate_adjustment_ratio(excess_percentage, severity)

                # 关键修复：如果存在高跨比偏高问题，不能盲目增加高度
                if height_span_problem:
                    actual_ratio = height_span_problem.get("actual_value", 0)
                    recommended_max = height_span_problem.get("recommended_max", 0.2)

                    if actual_ratio > recommended_max:
                        # 高跨比已经偏高，采用多重策略
                        print(f"[传统算法-智能决策] 检测到高跨比{actual_ratio:.3f}偏高，采用组合策略")

                        # 策略1: 对于3D桁架，优先增加节点数（网格细化）
                        if is_3d:
                            segments_x = current_params.get("segments_x", 8)
                            segments_y = current_params.get("segments_y", 4)

                            # 根据挠度超限程度决定增加幅度
                            if excess_percentage > 100:
                                # 严重超限：大幅增加节点数
                                increment_x = 4
                                increment_y = 2
                            elif excess_percentage > 50:
                                # 中度超限：中等增加
                                increment_x = 2
                                increment_y = 2
                            else:
                                # 轻度超限：小幅增加
                                increment_x = 2
                                increment_y = 1

                            # ⭐ 修复: 提高最大节点数限制
                            new_segments_x = min(segments_x + increment_x, 24)
                            new_segments_y = min(segments_y + increment_y, 24)

                            if new_segments_x > segments_x:
                                print(f"[网格细化策略] segments_x: {segments_x} -> {new_segments_x}")
                                adjustments.append({
                                    "parameter": "segments_x",
                                    "reason": f"挠度超限{excess_percentage:.1f}%，增加X方向节点数以改善刚度",
                                    "severity": severity,
                                    "adjustment_type": "set",
                                    "adjustment_value": new_segments_x,
                                    "adjustment_ratio": (new_segments_x / segments_x) - 1,
                                    "optimization_direction": "increase"
                                })

                            if new_segments_y > segments_y:
                                print(f"[网格细化策略] segments_y: {segments_y} -> {new_segments_y}")
                                adjustments.append({
                                    "parameter": "segments_y",
                                    "reason": f"挠度超限{excess_percentage:.1f}%，增加Y方向节点数以改善刚度",
                                    "severity": severity,
                                    "adjustment_type": "set",
                                    "adjustment_value": new_segments_y,
                                    "adjustment_ratio": (new_segments_y / segments_y) - 1,
                                    "optimization_direction": "increase"
                                })

                        # 策略2: 增大截面面积作为辅助
                        # ⭐ 应力保护: 如果应力利用率低,不应增大截面积
                        if stress_ratio > 0 and stress_ratio < 0.50:
                            print(f"[PROTECTION] stress={stress_ratio*100:.1f}% < 50%, skip area increase in high h/s ratio case")
                            # 应力利用率低时,只细化网格,不增大截面
                        else:
                            # ⭐ 修复: 根据挠度超限程度动态调整增材幅度
                            if excess_percentage > 100:
                                area_multiplier = 2.5  # 严重超限：增加150%
                            elif excess_percentage > 50:
                                area_multiplier = 2.0  # 中度超限：增加100%
                            else:
                                area_multiplier = 1.75  # 轻度超限：增加75%

                            print(f"[Auxiliary strategy] Increase area (multiplier: {area_multiplier:.2f})")
                            adjustments.append({
                                "parameter": "section.area",
                                "reason": f"Displacement excess {excess_percentage:.1f}% (auxiliary: increase area)",
                                "severity": severity,
                                "adjustment_type": "multiply",
                                "adjustment_value": area_multiplier,
                                "adjustment_ratio": area_multiplier - 1,
                                "optimization_direction": "increase"
                            })
                        continue  # 跳过高度调整

                # ⭐ 新增：应力利用率保护机制（移到外层，无论是否有高跨比问题都检查）
                # 如果应力利用率已经很低，禁止增加高度（会进一步降低应力利用率）
                # 修复：移除displacement_ratio<1.5的限制，只要应力利用率低就保护
                # Check stress protection condition
                print(f"[TRADITIONAL-DEBUG] Check protection: stress_ratio={stress_ratio:.3f} (threshold=0.50)")

                # Critical protection logic - must execute even if print fails
                try:
                    if stress_ratio > 0 and stress_ratio < 0.50:
                        # Stress utilization <50%, should NOT increase height
                        print(f"\n{'='*70}")
                        print(f"[PROTECTION-TRIGGERED] stress={stress_ratio*100:.1f}% < 50%, prevent height increase")
                        print(f"[PROTECTION] displacement excess={excess_percentage:.1f}%, but prioritize stress")
                        print(f"[PROTECTION] strategy: increase area instead of height")
                        print(f"{'='*70}\n")

                        # Alternative strategy: increase cross-section area
                        if excess_percentage > 50:
                            area_multiplier = 2.0
                        elif excess_percentage > 20:
                            area_multiplier = 1.75
                        else:
                            area_multiplier = 1.5

                        adjustments.append({
                            "parameter": "section.area",
                            "reason": f"Displacement excess {excess_percentage:.1f}% (low stress, protection activated)",
                            "severity": severity,
                            "adjustment_type": "multiply",
                            "adjustment_value": area_multiplier,
                            "adjustment_ratio": area_multiplier - 1,
                            "optimization_direction": "increase"
                        })
                        continue  # Skip height adjustment
                    else:
                        print(f"[TRADITIONAL-DEBUG] Protection not triggered: stress_ratio={stress_ratio:.3f} >= 0.50")
                except Exception as e:
                    # Even if logging fails, protection logic must execute
                    print(f"[ERROR] Protection print failed: {e}, but logic continues")
                    if stress_ratio > 0 and stress_ratio < 0.50:
                        if excess_percentage > 50:
                            area_multiplier = 2.0
                        elif excess_percentage > 20:
                            area_multiplier = 1.75
                        else:
                            area_multiplier = 1.5
                        adjustments.append({
                            "parameter": "section.area",
                            "reason": f"Protection: low stress {stress_ratio*100:.1f}%, increase area",
                            "severity": severity,
                            "adjustment_type": "multiply",
                            "adjustment_value": area_multiplier,
                            "adjustment_ratio": area_multiplier - 1,
                            "optimization_direction": "increase"
                        })
                        continue

                # Normal case: increase height
                print(f"[TRADITIONAL-DEBUG] Normal flow: increase height to improve displacement")
                adjustments.append({
                    "parameter": "height",
                    "reason": f"Displacement excess {excess_percentage:.1f}%",
                    "severity": severity,
                    "adjustment_type": "multiply",
                    "adjustment_value": 1 + adjustment_ratio,
                    "adjustment_ratio": adjustment_ratio,
                    "optimization_direction": "increase"
                })

            elif problem_type == "height_span_ratio_out_of_range":
                # 处理高跨比问题
                actual_ratio = problem.get("actual_value", 0)
                recommended_min = problem.get("recommended_min", 0.1)
                recommended_max = problem.get("recommended_max", 0.2)

                if actual_ratio > recommended_max:
                    # 高跨比偏高：需要降低高度或增大跨度（但跨度固定，所以只能降低高度）
                    # 计算需要降低的比例
                    target_ratio = recommended_max  # 目标：降至上限
                    reduction_ratio = 1.0 - (target_ratio / actual_ratio)
                    reduction_ratio = min(reduction_ratio, 0.3)  # 最多降低30%

                    print(f"[传统算法] 高跨比{actual_ratio:.3f}超过建议上限{recommended_max}，降低高度{reduction_ratio*100:.1f}%")

                    adjustments.append({
                        "parameter": "height",
                        "reason": f"高跨比{actual_ratio:.3f}偏高，超过GB 50017建议上限{recommended_max}",
                        "severity": severity,
                        "adjustment_type": "multiply",
                        "adjustment_value": 1 - reduction_ratio,
                        "adjustment_ratio": -reduction_ratio,
                        "optimization_direction": "decrease"
                    })

                elif actual_ratio < recommended_min:
                    # ⭐ 新增：应力利用率保护
                    # 如果应力利用率已经很低，不应再增加高度
                    if stress_ratio > 0 and stress_ratio < 0.50:
                        print(f"[传统算法-保护] ⚠️ 高跨比偏低，但应力利用率仅{stress_ratio*100:.1f}%")
                        print(f"[传统算法-保护] 跳过高度调整（避免应力利用率进一步降低）")
                        # 高跨比偏低是minor问题，在应力利用率低的情况下可以忽略
                        continue

                    # 正常情况：高跨比偏低且应力利用率正常，可以增加高度
                    target_ratio = recommended_min
                    increase_ratio = (target_ratio / actual_ratio) - 1.0
                    increase_ratio = min(increase_ratio, 0.5)  # 最多增加50%

                    print(f"[传统算法] 高跨比{actual_ratio:.3f}低于建议下限{recommended_min}，增加高度{increase_ratio*100:.1f}%")

                    adjustments.append({
                        "parameter": "height",
                        "reason": f"高跨比{actual_ratio:.3f}偏低，低于GB 50017建议下限{recommended_min}",
                        "severity": "minor",
                        "adjustment_type": "multiply",
                        "adjustment_value": 1 + increase_ratio,
                        "adjustment_ratio": increase_ratio,
                        "optimization_direction": "increase"
                    })

            elif problem_type == "aspect_ratio_exceeded":
                # Phase 5: 处理3D桁架长宽比问题
                if is_3d:
                    actual_ratio = problem.get("current_value", 0)
                    limit = problem.get("limit", 2.0)

                    # 长宽比超限：需要调整分段数使结构更均匀
                    # 策略：增加短边方向的分段数，减少长边方向的分段数
                    span_x = current_params.get("span_x", 24000)
                    span_y = current_params.get("span_y", 12000)
                    segments_x = current_params.get("segments_x", 8)
                    segments_y = current_params.get("segments_y", 4)

                    if span_x > span_y:
                        # X方向较长，增加Y方向分段，减少X方向分段
                        if segments_y < 8:  # 限制最大分段数
                            new_segments_y = min(segments_y + 2, 8)
                            adjustment_ratio_y = (new_segments_y / segments_y) - 1

                            adjustments.append({
                                "parameter": "segments_y",
                                "reason": f"3D桁架长宽比{actual_ratio:.2f}超限，增加短边分段以改善结构均匀性",
                                "severity": severity,
                                "adjustment_type": "set",
                                "adjustment_value": new_segments_y,
                                "adjustment_ratio": adjustment_ratio_y,
                                "optimization_direction": "increase"
                            })
                    else:
                        # Y方向较长，增加X方向分段，减少Y方向分段
                        if segments_x < 12:
                            new_segments_x = min(segments_x + 2, 12)
                            adjustment_ratio_x = (new_segments_x / segments_x) - 1

                            adjustments.append({
                                "parameter": "segments_x",
                                "reason": f"3D桁架长宽比{actual_ratio:.2f}超限，增加短边分段以改善结构均匀性",
                                "severity": severity,
                                "adjustment_type": "set",
                                "adjustment_value": new_segments_x,
                                "adjustment_ratio": adjustment_ratio_x,
                                "optimization_direction": "increase"
                            })

        return adjustments

    def _calculate_adjustment_ratio(self, excess_percentage, severity):
        """计算调整幅度"""
        if excess_percentage > 300:
            return 1.0  # +100%
        elif excess_percentage > 100:
            return 0.75  # +75%
        elif excess_percentage > 20:
            return 0.5  # +50%
        else:
            return 0.15  # +15%

    def _apply_adjustments(self, current_params, adjustments):
        """应用调整（带高跨比硬约束保护）(Phase 5: 支持3D参数)"""
        # ⭐ 使用深拷贝保留所有原始参数
        new_params = copy.deepcopy(current_params)

        # 检测是否为3D桁架
        from workflows.state import is_3d_truss
        is_3d = is_3d_truss(current_params)

        for adj in adjustments:
            param = adj["parameter"]
            adj_type = adj.get("adjustment_type", "multiply")
            adj_value = adj["adjustment_value"]

            if param == "height":
                new_params["height"] = current_params["height"] * adj_value
            elif param == "section.area":
                if "section" not in new_params:
                    new_params["section"] = {}
                new_params["section"]["area"] = current_params.get("section", {}).get("area", 2000) * adj_value
            elif param == "segments":
                # v2.1: 2D桁架分段数参数
                if adj_type == "set":
                    new_params["segments"] = int(adj_value)
                else:
                    new_params["segments"] = int(current_params.get("segments", 4) * adj_value)
            elif param == "segments_x":
                # Phase 5: 3D参数
                if adj_type == "set":
                    new_params["segments_x"] = int(adj_value)
                else:
                    new_params["segments_x"] = int(current_params.get("segments_x", 8) * adj_value)
            elif param == "segments_y":
                # Phase 5: 3D参数
                if adj_type == "set":
                    new_params["segments_y"] = int(adj_value)
                else:
                    new_params["segments_y"] = int(current_params.get("segments_y", 4) * adj_value)
            elif param == "grid_pattern":
                # Phase 5: 网格形式参数
                new_params["grid_pattern"] = adj_value

        # ⭐ 新增: 显式验证关键参数未丢失
        critical_params = ["loads", "material", "bc_type", "support_type", "truss_type"]
        for key in critical_params:
            if key in current_params and (key not in new_params or new_params[key] is None):
                print(f"[WARNING] 参数 {key} 丢失或为空，正在恢复...")
                new_params[key] = current_params[key]

        # ⭐ 特别验证荷载值
        if "loads" in new_params:
            vertical_load = new_params.get("loads", {}).get("vertical_load", 0)
            if vertical_load == 0 or vertical_load is None:
                print("[ERROR] 荷载为0或None，检测到参数丢失!")
                if "loads" in current_params and current_params["loads"].get("vertical_load", 0) > 0:
                    new_params["loads"] = copy.deepcopy(current_params["loads"])
                    print(f"[FIX] 恢复荷载: {new_params['loads']['vertical_load']} N")
        elif "loads" in current_params:
            # loads字段完全丢失
            print("[ERROR] loads字段完全丢失，正在恢复...")
            new_params["loads"] = copy.deepcopy(current_params["loads"])
            print(f"[FIX] 恢复荷载: {new_params['loads']['vertical_load']} N")

        # ========== 高跨比硬约束检查（最后防线）==========
        height = new_params.get("height", 6000)

        if is_3d:
            # 3D桁架：使用max(span_x, span_y)
            span_x = new_params.get("span_x", 24000)
            span_y = new_params.get("span_y", 12000)
            span = max(span_x, span_y)
            # 3D桁架硬约束范围：0.04 - 0.15
            HARD_MIN_RATIO = 0.04
            HARD_MAX_RATIO = 0.15
        else:
            # 2D桁架
            span = new_params.get("span", 24000)
            # 2D桁架硬约束范围：0.08 - 0.25
            HARD_MIN_RATIO = 0.08
            HARD_MAX_RATIO = 0.25

        height_span_ratio = height / span if span > 0 else 0

        if height_span_ratio > HARD_MAX_RATIO:
            # 强制限制高度
            old_height = height
            new_params["height"] = span * HARD_MAX_RATIO
            truss_type = "3D" if is_3d else "2D"
            print(f"\n[硬约束保护-{truss_type}] 高跨比{height_span_ratio:.3f}超过硬约束上限{HARD_MAX_RATIO}")
            print(f"[硬约束保护] 强制限制高度: {old_height:.0f}mm -> {new_params['height']:.0f}mm")
            print(f"[硬约束保护] 新高跨比: {HARD_MAX_RATIO:.3f}")

        elif height_span_ratio < HARD_MIN_RATIO:
            # 强制增加高度
            old_height = height
            new_params["height"] = span * HARD_MIN_RATIO
            truss_type = "3D" if is_3d else "2D"
            print(f"\n[硬约束保护-{truss_type}] 高跨比{height_span_ratio:.3f}低于硬约束下限{HARD_MIN_RATIO}")
            print(f"[硬约束保护] 强制增加高度: {old_height:.0f}mm -> {new_params['height']:.0f}mm")
            print(f"[硬约束保护] 新高跨比: {HARD_MIN_RATIO:.3f}")

        return new_params

    def _print_adjustment_summary(self, old_params, new_params, adjustments, method):
        """打印调整摘要 (Phase 5: 支持3D参数)"""
        print(f"\n{'='*70}")
        print(f"  参数调整摘要 (方法: {method.upper()})")
        print(f"{'='*70}")

        for adj in adjustments:
            param = adj["parameter"]
            reason = adj["reason"]
            # 处理reason中可能的特殊字符(包括所有上标字符)
            safe_reason = (reason
                          .replace('²', '^2')
                          .replace('³', '^3')
                          .replace('⁴', '^4')
                          .replace('⁵', '^5')
                          .replace('⁶', '^6')
                          .replace('⁷', '^7')
                          .replace('⁸', '^8')
                          .replace('⁹', '^9'))
            ratio = adj["adjustment_ratio"] * 100

            try:
                if param == "height":
                    old_val = old_params.get("height", 0)
                    new_val = new_params.get("height", 0)
                    print(f"[{param}] {old_val:.1f} -> {new_val:.1f} mm ({ratio:+.1f}%) | {safe_reason}")
                elif param == "section.area":
                    old_val = old_params.get("section", {}).get("area", 0)
                    new_val = new_params.get("section", {}).get("area", 0)
                    # 使用^2代替²避免编码问题
                    print(f"[{param}] {old_val:.1f} -> {new_val:.1f} mm^2 ({ratio:+.1f}%) | {safe_reason}")
                elif param == "segments":
                    # v2.1: 2D桁架分段数
                    old_val = old_params.get("segments", 0)
                    new_val = new_params.get("segments", 0)
                    print(f"[{param}] {old_val} -> {new_val} ({ratio:+.1f}%) | {safe_reason}")
                elif param == "segments_x":
                    # Phase 5: 3D参数
                    old_val = old_params.get("segments_x", 0)
                    new_val = new_params.get("segments_x", 0)
                    print(f"[{param}] {old_val} -> {new_val} ({ratio:+.1f}%) | {safe_reason}")
                elif param == "segments_y":
                    # Phase 5: 3D参数
                    old_val = old_params.get("segments_y", 0)
                    new_val = new_params.get("segments_y", 0)
                    print(f"[{param}] {old_val} -> {new_val} ({ratio:+.1f}%) | {safe_reason}")
                elif param == "grid_pattern":
                    # Phase 5: 网格形式参数
                    old_val = old_params.get("grid_pattern", "orthogonal")
                    new_val = new_params.get("grid_pattern", "orthogonal")
                    print(f"[{param}] {old_val} -> {new_val} | {safe_reason}")
            except UnicodeEncodeError:
                # 最终兜底: 使用ASCII安全的输出
                print(f"[{param}] adjustment: {ratio:+.1f}% (encoding issue with reason text)")


# 创建节点实例
hybrid_optimization_node = HybridOptimizationNode(
    enable_llm=True,  # 启用LLM优化
    llm_timeout=10    # 10秒超时
).optimize
