"""
Progress Tracker - 进度展示优化
Phase 4B.1: 对话式交互增强

功能:
1. 实时进度跟踪
2. 可视化进度条
3. 阶段性状态报告
4. 时间估算
"""
import time
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from enum import Enum


class PhaseStatus(Enum):
    """阶段状态枚举"""
    PENDING = "pending"      # 等待中
    RUNNING = "running"      # 进行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"        # 失败
    SKIPPED = "skipped"      # 跳过


class WorkflowPhase:
    """工作流阶段定义"""
    def __init__(self, name: str, description: str, weight: float = 1.0):
        """
        初始化阶段

        Args:
            name: 阶段名称
            description: 阶段描述
            weight: 权重 (用于进度计算)
        """
        self.name = name
        self.description = description
        self.weight = weight
        self.status = PhaseStatus.PENDING
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.substeps: List[str] = []
        self.current_substep: Optional[str] = None

    def start(self):
        """开始阶段"""
        self.status = PhaseStatus.RUNNING
        self.start_time = time.time()

    def complete(self):
        """完成阶段"""
        self.status = PhaseStatus.COMPLETED
        self.end_time = time.time()

    def fail(self):
        """标记失败"""
        self.status = PhaseStatus.FAILED
        self.end_time = time.time()

    def skip(self):
        """跳过阶段"""
        self.status = PhaseStatus.SKIPPED

    def get_duration(self) -> Optional[float]:
        """获取持续时间（秒）"""
        if self.start_time is None:
            return None
        end = self.end_time or time.time()
        return end - self.start_time

    def add_substep(self, substep: str):
        """添加子步骤"""
        self.substeps.append(substep)
        self.current_substep = substep


class ProgressTracker:
    """
    进度跟踪器

    跟踪整个工作流的进度，提供可视化展示
    """

    def __init__(self):
        """初始化进度跟踪器"""
        self.phases: List[WorkflowPhase] = []
        self.current_phase: Optional[WorkflowPhase] = None
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None

        # 初始化标准工作流阶段
        self._init_default_phases()

    def _init_default_phases(self):
        """初始化默认阶段"""
        default_phases = [
            ("START", "工作流启动", 0.05),
            ("NLU", "自然语言理解", 0.1),
            ("ANALYSIS", "结构分析", 0.2),
            ("VALIDATION", "结果验证", 0.1),
            ("DIAGNOSIS", "结构诊断", 0.15),
            ("OPTIMIZATION", "参数优化", 0.25),
            ("CAD", "CAD图纸生成", 0.1),
            ("FINISH", "完成", 0.05)
        ]

        for name, desc, weight in default_phases:
            self.phases.append(WorkflowPhase(name, desc, weight))

    def start(self):
        """开始跟踪"""
        self.start_time = time.time()
        print(self._get_header())

    def start_phase(self, phase_name: str, substep: Optional[str] = None):
        """
        开始一个阶段

        Args:
            phase_name: 阶段名称
            substep: 子步骤描述
        """
        # 找到对应阶段
        phase = None
        for p in self.phases:
            if p.name == phase_name:
                phase = p
                break

        if phase is None:
            print(f"[WARNING] Unknown phase: {phase_name}")
            return

        # 完成当前阶段
        if self.current_phase and self.current_phase.status == PhaseStatus.RUNNING:
            self.current_phase.complete()

        # 开始新阶段
        phase.start()
        self.current_phase = phase

        if substep:
            phase.add_substep(substep)

        # 打印进度
        self._print_progress()

    def update_substep(self, substep: str):
        """
        更新当前阶段的子步骤

        Args:
            substep: 子步骤描述
        """
        if self.current_phase:
            self.current_phase.add_substep(substep)
            self._print_substep(substep)

    def complete_phase(self, phase_name: str):
        """
        完成一个阶段

        Args:
            phase_name: 阶段名称
        """
        for p in self.phases:
            if p.name == phase_name:
                p.complete()
                self._print_phase_complete(p)
                break

    def fail_phase(self, phase_name: str, error: str):
        """
        标记阶段失败

        Args:
            phase_name: 阶段名称
            error: 错误信息
        """
        for p in self.phases:
            if p.name == phase_name:
                p.fail()
                self._print_phase_failed(p, error)
                break

    def finish(self, success: bool = True):
        """
        完成跟踪

        Args:
            success: 是否成功
        """
        self.end_time = time.time()

        # 完成当前阶段
        if self.current_phase and self.current_phase.status == PhaseStatus.RUNNING:
            if success:
                self.current_phase.complete()
            else:
                self.current_phase.fail()

        self._print_summary(success)

    def get_progress(self) -> float:
        """
        获取总进度百分比

        Returns:
            进度百分比 (0-100)
        """
        total_weight = sum(p.weight for p in self.phases)
        completed_weight = sum(
            p.weight for p in self.phases
            if p.status == PhaseStatus.COMPLETED
        )

        # 加上当前运行阶段的部分进度
        if self.current_phase and self.current_phase.status == PhaseStatus.RUNNING:
            completed_weight += self.current_phase.weight * 0.5

        return (completed_weight / total_weight) * 100 if total_weight > 0 else 0

    def get_eta(self) -> Optional[str]:
        """
        估算剩余时间

        Returns:
            剩余时间字符串
        """
        if self.start_time is None:
            return None

        progress = self.get_progress()
        if progress <= 0:
            return None

        elapsed = time.time() - self.start_time
        estimated_total = elapsed / (progress / 100)
        remaining = estimated_total - elapsed

        if remaining < 0:
            return "即将完成"

        return self._format_duration(remaining)

    def _get_header(self) -> str:
        """获取header"""
        return f"""
{"="*70}
  桁架设计工作流
  开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{"="*70}
"""

    def _print_progress(self):
        """打印当前进度"""
        if self.current_phase is None:
            return

        progress = self.get_progress()
        eta = self.get_eta() or "计算中..."

        # 进度条
        bar_length = 40
        filled = int(bar_length * progress / 100)
        bar = "[" + "=" * filled + ">" + " " * (bar_length - filled - 1) + "]"

        print(f"\n{bar} {progress:.1f}%")
        print(f"[{self.current_phase.name}] {self.current_phase.description}")
        print(f"预计剩余时间: {eta}")

    def _print_substep(self, substep: str):
        """打印子步骤"""
        print(f"  -> {substep}")

    def _print_phase_complete(self, phase: WorkflowPhase):
        """打印阶段完成"""
        duration = phase.get_duration()
        duration_str = self._format_duration(duration) if duration else "N/A"
        print(f"[OK] {phase.name} 完成 (耗时: {duration_str})")

    def _print_phase_failed(self, phase: WorkflowPhase, error: str):
        """打印阶段失败"""
        print(f"[FAIL] {phase.name} 失败: {error}")

    def _print_summary(self, success: bool):
        """打印总结"""
        total_time = self.end_time - self.start_time if self.start_time and self.end_time else 0

        print("\n" + "="*70)
        print("  工作流完成" if success else "  工作流失败")
        print("="*70)

        print("\n[阶段统计]")
        for phase in self.phases:
            status_icon = self._get_status_icon(phase.status)
            duration = phase.get_duration()
            duration_str = self._format_duration(duration) if duration else "-"

            print(f"  {status_icon} {phase.name:15s} {phase.description:20s} {duration_str}")

        print(f"\n[总耗时] {self._format_duration(total_time)}")
        print(f"[完成时间] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)

    def _get_status_icon(self, status: PhaseStatus) -> str:
        """获取状态图标"""
        icons = {
            PhaseStatus.PENDING: "[ ]",
            PhaseStatus.RUNNING: "[>]",
            PhaseStatus.COMPLETED: "[OK]",
            PhaseStatus.FAILED: "[FAIL]",
            PhaseStatus.SKIPPED: "[--]"
        }
        return icons.get(status, "[?]")

    def _format_duration(self, seconds: float) -> str:
        """格式化时长"""
        if seconds < 60:
            return f"{seconds:.1f}秒"
        elif seconds < 3600:
            minutes = seconds / 60
            return f"{minutes:.1f}分钟"
        else:
            hours = seconds / 3600
            return f"{hours:.1f}小时"


# 全局进度跟踪器实例（单例模式）
_global_tracker: Optional[ProgressTracker] = None


def get_progress_tracker() -> ProgressTracker:
    """
    获取全局进度跟踪器

    Returns:
        进度跟踪器实例
    """
    global _global_tracker
    if _global_tracker is None:
        _global_tracker = ProgressTracker()
    return _global_tracker


def reset_progress_tracker():
    """重置全局进度跟踪器"""
    global _global_tracker
    _global_tracker = None
