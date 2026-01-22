"""
优化目标函数模块 - 策略B阶段2

基于DQS的优化决策逻辑，提供明确的优化目标和停止条件。

设计等级:
  A级 (85-100): 优秀设计 - 立即停止
  B级 (75-84):  良好设计 - 继续追求优秀，或在迭代上限时接受
  C级 (60-74):  基本合格 - 继续优化，迭代上限时带警告
  D级 (0-59):   不合格   - 强制继续优化

作者: Claude Code
日期: 2025-12-01
"""

from typing import Dict, Any, Tuple


class OptimizationObjective:
    """基于DQS的优化目标函数"""

    def __init__(self,
                 target_excellent: float = 85.0,
                 target_good: float = 75.0,
                 target_acceptable: float = 60.0,
                 safety_threshold: float = 30.0):
        """
        初始化优化目标函数

        Args:
            target_excellent: 优秀设计阈值 (A级)
            target_good: 良好设计阈值 (B级)
            target_acceptable: 基本合格阈值 (C级)
            safety_threshold: 安全底线阈值
        """
        self.target_excellent = target_excellent
        self.target_good = target_good
        self.target_acceptable = target_acceptable
        self.safety_threshold = safety_threshold

    def evaluate(self,
                 state: Dict[str, Any],
                 dqs: Dict[str, Any],
                 iteration_count: int) -> Dict[str, Any]:
        """
        基于DQS的优化决策

        Args:
            state: 当前状态
            dqs: DQS评分结果
            iteration_count: 当前迭代次数

        Returns:
            决策结果字典:
            {
                "continue": bool,           # 是否继续优化
                "reason": str,              # 决策原因
                "target_score": float,      # 目标分数
                "current_score": float,     # 当前分数
                "grade": str,               # 当前等级
                "success": bool,            # 是否成功
                "urgency": str,             # 紧急程度 (critical/high/medium/low)
                "warning": str (可选),      # 警告信息
                "note": str (可选)          # 备注信息
            }
        """
        max_iterations = state.get("max_iterations", 10)
        current_score = dqs.get("total_score", 0)
        safety_score = dqs.get("safety_score", 0)
        grade = dqs.get("grade", "D")

        # ===== 硬约束1: 安全性底线 =====
        if safety_score < self.safety_threshold:
            return {
                "continue": True,
                "reason": f"安全性不足 (安全分{safety_score:.1f}/60 < {self.safety_threshold})",
                "target_score": self.target_excellent,
                "current_score": current_score,
                "grade": grade,
                "success": False,
                "urgency": "critical",
                "note": "必须优先解决安全问题"
            }

        # ===== 目标1: 达到优秀设计标准 (DQS ≥ 85) =====
        if current_score >= self.target_excellent:
            return {
                "continue": False,
                "reason": f"达到优秀设计标准 (DQS={current_score:.1f} ≥ {self.target_excellent})",
                "target_score": self.target_excellent,
                "current_score": current_score,
                "grade": grade,
                "success": True,
                "urgency": "low",
                "note": "A级设计，符合行业最佳实践"
            }

        # ===== 硬约束2: 迭代上限检查 =====
        if iteration_count >= max_iterations:
            # 达到良好标准 (75-84分)
            if current_score >= self.target_good:
                return {
                    "continue": False,
                    "reason": f"达到良好设计标准 (DQS={current_score:.1f}，目标{self.target_excellent})",
                    "target_score": self.target_excellent,
                    "current_score": current_score,
                    "grade": grade,
                    "success": True,
                    "urgency": "low",
                    "note": "B级设计，未达优秀标准，但已是良好设计"
                }

            # 基本合格 (60-74分)
            elif current_score >= self.target_acceptable:
                return {
                    "continue": False,
                    "reason": f"达到最大迭代次数 (DQS={current_score:.1f})",
                    "target_score": self.target_excellent,
                    "current_score": current_score,
                    "grade": grade,
                    "success": True,
                    "urgency": "medium",
                    "warning": "C级设计，建议手动检查并考虑调整参数以进一步优化"
                }

            # 不合格 (< 60分)
            else:
                return {
                    "continue": False,
                    "reason": f"达到最大迭代次数但DQS不足 (DQS={current_score:.1f})",
                    "target_score": self.target_excellent,
                    "current_score": current_score,
                    "grade": grade,
                    "success": False,
                    "urgency": "high",
                    "warning": "D级设计质量不足，强烈建议调整初始参数（跨度、高度、荷载）后重新设计"
                }

        # ===== 继续优化 =====
        # 确定当前优化阶段和紧急程度
        if current_score >= self.target_good:
            # 75-84分，接近优秀
            urgency = "low"
            phase = "追求卓越"
        elif current_score >= self.target_acceptable:
            # 60-74分，需要改进
            urgency = "medium"
            phase = "质量改进"
        else:
            # < 60分，质量不足
            urgency = "high"
            phase = "基础优化"

        return {
            "continue": True,
            "reason": f"{phase}: 继续优化以提高DQS (当前{current_score:.1f} → 目标{self.target_excellent})",
            "target_score": self.target_excellent,
            "current_score": current_score,
            "grade": grade,
            "success": False,
            "urgency": urgency,
            "note": f"距离优秀标准还差{self.target_excellent - current_score:.1f}分"
        }

    def get_optimization_strategy(self, dqs: Dict[str, Any]) -> Dict[str, Any]:
        """
        根据DQS分数分布，给出优化策略建议

        Args:
            dqs: DQS评分结果

        Returns:
            优化策略字典
        """
        safety_score = dqs.get("safety_score", 0)
        economy_score = dqs.get("economy_score", 0)

        strength_score = dqs.get("strength_score", 0)
        stiffness_score = dqs.get("stiffness_score", 0)
        construction_score = dqs.get("construction_score", 0)

        utilization_score = dqs.get("utilization_score", 0)
        efficiency_score = dqs.get("efficiency_score", 0)

        strategy = {
            "focus_areas": [],
            "suggested_actions": [],
            "priority": "medium"
        }

        # 安全性问题优先
        if safety_score < 50:
            strategy["priority"] = "critical"
            if strength_score < 15:
                strategy["focus_areas"].append("强度不足")
                strategy["suggested_actions"].append("增大截面积或提高材料强度")
            if stiffness_score < 15:
                strategy["focus_areas"].append("刚度不足")
                strategy["suggested_actions"].append("增加高度或采用更密集的网格")
            if construction_score < 5:
                strategy["focus_areas"].append("构造问题")
                strategy["suggested_actions"].append("优化高跨比或调整支撑方式")

        # 经济性优化
        elif economy_score < 30:
            strategy["priority"] = "high"
            if utilization_score < 15:
                strategy["focus_areas"].append("材料利用率偏低")
                strategy["suggested_actions"].append("适当减小截面积以提高利用率至75-90%")
            if efficiency_score < 10:
                strategy["focus_areas"].append("用钢效率不佳")
                strategy["suggested_actions"].append("优化结构形式或网格布置")

        # 精细优化
        else:
            strategy["priority"] = "medium"
            strategy["focus_areas"].append("整体平衡")
            strategy["suggested_actions"].append("微调参数以平衡安全性与经济性")

        return strategy


# 全局实例
optimization_objective = OptimizationObjective()


def evaluate_optimization_objective(state: Dict[str, Any],
                                    dqs: Dict[str, Any],
                                    iteration_count: int) -> Dict[str, Any]:
    """
    便捷函数：基于DQS的优化决策

    Args:
        state: 当前状态
        dqs: DQS评分结果
        iteration_count: 当前迭代次数

    Returns:
        决策结果字典
    """
    return optimization_objective.evaluate(state, dqs, iteration_count)


def get_optimization_strategy(dqs: Dict[str, Any]) -> Dict[str, Any]:
    """
    便捷函数：获取优化策略建议

    Args:
        dqs: DQS评分结果

    Returns:
        优化策略字典
    """
    return optimization_objective.get_optimization_strategy(dqs)
