"""
性能监控工具 - Performance Monitor

功能:
  - 各阶段耗时统计
  - 资源使用监控 (CPU/内存/磁盘)
  - 性能指标记录
  - 性能报告生成

作者: Truss Agent Team
版本: 1.0.0
日期: 2025-11-18
"""

import time
import psutil
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """性能监控器"""

    def __init__(self):
        """初始化性能监控器"""
        self.timers: Dict[str, float] = {}  # 计时器
        self.durations: Dict[str, float] = {}  # 持续时间
        self.metrics: Dict[str, Any] = {}  # 性能指标
        self.start_time = time.time()
        self.process = psutil.Process()

    def start_timer(self, name: str):
        """
        启动计时器

        Args:
            name: 计时器名称 (例如: 'nlu', 'ansys_analysis', 'optimization')
        """
        self.timers[name] = time.time()
        logger.debug(f"[性能监控] 启动计时器: {name}")

    def stop_timer(self, name: str) -> float:
        """
        停止计时器并记录持续时间

        Args:
            name: 计时器名称

        Returns:
            float: 持续时间（秒）
        """
        if name not in self.timers:
            logger.warning(f"[性能监控] 计时器 '{name}' 未启动")
            return 0.0

        duration = time.time() - self.timers[name]
        self.durations[name] = duration
        logger.info(f"[性能监控] {name} 耗时: {duration:.2f}s")
        return duration

    def record_metric(self, name: str, value: Any):
        """
        记录性能指标

        Args:
            name: 指标名称
            value: 指标值
        """
        self.metrics[name] = value
        logger.debug(f"[性能监控] 记录指标: {name} = {value}")

    def get_system_metrics(self) -> Dict[str, Any]:
        """
        获取系统资源指标

        Returns:
            Dict: 系统指标 (CPU/内存/磁盘使用率)
        """
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=0.1)

            # 内存使用情况
            memory = psutil.virtual_memory()
            memory_used_mb = memory.used / (1024 * 1024)
            memory_total_mb = memory.total / (1024 * 1024)
            memory_percent = memory.percent

            # 进程内存使用
            process_memory = self.process.memory_info()
            process_memory_mb = process_memory.rss / (1024 * 1024)

            # 磁盘使用情况
            disk = psutil.disk_usage('/')
            disk_used_gb = disk.used / (1024 * 1024 * 1024)
            disk_total_gb = disk.total / (1024 * 1024 * 1024)
            disk_percent = disk.percent

            metrics = {
                'cpu_percent': round(cpu_percent, 2),
                'memory_used_mb': round(memory_used_mb, 2),
                'memory_total_mb': round(memory_total_mb, 2),
                'memory_percent': round(memory_percent, 2),
                'process_memory_mb': round(process_memory_mb, 2),
                'disk_used_gb': round(disk_used_gb, 2),
                'disk_total_gb': round(disk_total_gb, 2),
                'disk_percent': round(disk_percent, 2),
                'timestamp': datetime.now().isoformat()
            }

            return metrics

        except Exception as e:
            logger.error(f"[性能监控] 获取系统指标失败: {e}")
            return {}

    def get_performance_summary(self) -> Dict[str, Any]:
        """
        获取性能摘要

        Returns:
            Dict: 性能摘要信息
        """
        total_time = time.time() - self.start_time
        system_metrics = self.get_system_metrics()

        summary = {
            'total_time_seconds': round(total_time, 2),
            'stage_durations': {k: round(v, 2) for k, v in self.durations.items()},
            'system_metrics': system_metrics,
            'custom_metrics': self.metrics,
            'timestamp': datetime.now().isoformat()
        }

        return summary

    def print_summary(self):
        """打印性能摘要"""
        summary = self.get_performance_summary()

        print("\n" + "="*70)
        print("  性能监控摘要")
        print("="*70)

        print(f"\n总耗时: {summary['total_time_seconds']:.2f} 秒")

        print("\n各阶段耗时:")
        for stage, duration in summary['stage_durations'].items():
            print(f"  - {stage}: {duration:.2f}s")

        print("\n系统资源:")
        metrics = summary['system_metrics']
        if metrics:
            print(f"  - CPU使用率: {metrics.get('cpu_percent', 'N/A')}%")
            print(f"  - 内存使用: {metrics.get('memory_used_mb', 'N/A')} MB / "
                  f"{metrics.get('memory_total_mb', 'N/A')} MB "
                  f"({metrics.get('memory_percent', 'N/A')}%)")
            print(f"  - 进程内存: {metrics.get('process_memory_mb', 'N/A')} MB")
            print(f"  - 磁盘使用: {metrics.get('disk_used_gb', 'N/A')} GB / "
                  f"{metrics.get('disk_total_gb', 'N/A')} GB "
                  f"({metrics.get('disk_percent', 'N/A')}%)")

        if summary['custom_metrics']:
            print("\n自定义指标:")
            for name, value in summary['custom_metrics'].items():
                print(f"  - {name}: {value}")

        print("="*70 + "\n")

    def save_report(self, output_path: Path):
        """
        保存性能报告到文件

        Args:
            output_path: 输出文件路径
        """
        summary = self.get_performance_summary()

        try:
            # 保存JSON格式
            json_path = output_path.parent / f"{output_path.stem}_performance.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            logger.info(f"[性能监控] 性能报告已保存: {json_path}")

            # 保存文本格式
            txt_path = output_path.parent / f"{output_path.stem}_performance.txt"
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write("="*70 + "\n")
                f.write("  Truss Agent - 性能监控报告\n")
                f.write("="*70 + "\n")
                f.write(f"\n生成时间: {summary['timestamp']}\n")
                f.write(f"总耗时: {summary['total_time_seconds']:.2f} 秒\n")

                f.write("\n" + "-"*70 + "\n")
                f.write("  各阶段耗时统计\n")
                f.write("-"*70 + "\n")

                for stage, duration in summary['stage_durations'].items():
                    percentage = (duration / summary['total_time_seconds'] * 100) if summary['total_time_seconds'] > 0 else 0
                    f.write(f"{stage:30s}: {duration:8.2f}s ({percentage:5.1f}%)\n")

                f.write("\n" + "-"*70 + "\n")
                f.write("  系统资源使用\n")
                f.write("-"*70 + "\n")

                metrics = summary['system_metrics']
                if metrics:
                    f.write(f"CPU使用率: {metrics.get('cpu_percent', 'N/A')}%\n")
                    f.write(f"内存使用: {metrics.get('memory_used_mb', 'N/A')} MB / "
                           f"{metrics.get('memory_total_mb', 'N/A')} MB "
                           f"({metrics.get('memory_percent', 'N/A')}%)\n")
                    f.write(f"进程内存: {metrics.get('process_memory_mb', 'N/A')} MB\n")
                    f.write(f"磁盘使用: {metrics.get('disk_used_gb', 'N/A')} GB / "
                           f"{metrics.get('disk_total_gb', 'N/A')} GB "
                           f"({metrics.get('disk_percent', 'N/A')}%)\n")

                if summary['custom_metrics']:
                    f.write("\n" + "-"*70 + "\n")
                    f.write("  自定义指标\n")
                    f.write("-"*70 + "\n")
                    for name, value in summary['custom_metrics'].items():
                        f.write(f"{name}: {value}\n")

                f.write("\n" + "="*70 + "\n")

            logger.info(f"[性能监控] 性能报告已保存: {txt_path}")

        except Exception as e:
            logger.error(f"[性能监控] 保存性能报告失败: {e}")


class WorkflowPerformanceTracker:
    """工作流性能追踪器"""

    def __init__(self):
        """初始化工作流性能追踪器"""
        self.monitor = PerformanceMonitor()
        self.node_executions: List[Dict[str, Any]] = []
        self.current_node: Optional[str] = None

    def start_node(self, node_name: str):
        """
        开始追踪节点执行

        Args:
            node_name: 节点名称
        """
        self.current_node = node_name
        self.monitor.start_timer(f"node_{node_name}")
        logger.info(f"[工作流性能] 开始执行节点: {node_name}")

    def end_node(self, node_name: str, success: bool = True):
        """
        结束节点执行追踪

        Args:
            node_name: 节点名称
            success: 是否成功
        """
        duration = self.monitor.stop_timer(f"node_{node_name}")

        execution = {
            'node_name': node_name,
            'duration_seconds': round(duration, 2),
            'success': success,
            'timestamp': datetime.now().isoformat()
        }

        self.node_executions.append(execution)
        logger.info(f"[工作流性能] 节点执行完成: {node_name} ({duration:.2f}s)")

        self.current_node = None

    def get_node_statistics(self) -> Dict[str, Any]:
        """
        获取节点执行统计

        Returns:
            Dict: 节点统计信息
        """
        if not self.node_executions:
            return {}

        total_time = sum(e['duration_seconds'] for e in self.node_executions)
        successful_nodes = [e for e in self.node_executions if e['success']]
        failed_nodes = [e for e in self.node_executions if not e['success']]

        # 按节点类型汇总
        node_summary = {}
        for execution in self.node_executions:
            node_name = execution['node_name']
            if node_name not in node_summary:
                node_summary[node_name] = {
                    'count': 0,
                    'total_time': 0.0,
                    'avg_time': 0.0,
                    'max_time': 0.0,
                    'min_time': float('inf')
                }

            summary = node_summary[node_name]
            summary['count'] += 1
            summary['total_time'] += execution['duration_seconds']
            summary['max_time'] = max(summary['max_time'], execution['duration_seconds'])
            summary['min_time'] = min(summary['min_time'], execution['duration_seconds'])
            summary['avg_time'] = summary['total_time'] / summary['count']

        return {
            'total_nodes_executed': len(self.node_executions),
            'successful_nodes': len(successful_nodes),
            'failed_nodes': len(failed_nodes),
            'total_execution_time': round(total_time, 2),
            'node_summary': {k: {
                'count': v['count'],
                'total_time': round(v['total_time'], 2),
                'avg_time': round(v['avg_time'], 2),
                'max_time': round(v['max_time'], 2),
                'min_time': round(v['min_time'], 2)
            } for k, v in node_summary.items()},
            'executions': self.node_executions
        }

    def print_statistics(self):
        """打印节点统计信息"""
        stats = self.get_node_statistics()

        if not stats:
            print("\n[工作流性能] 暂无节点执行记录")
            return

        print("\n" + "="*70)
        print("  工作流节点执行统计")
        print("="*70)

        print(f"\n总节点执行次数: {stats['total_nodes_executed']}")
        print(f"成功: {stats['successful_nodes']}, 失败: {stats['failed_nodes']}")
        print(f"总执行时间: {stats['total_execution_time']:.2f}s")

        print("\n各节点统计:")
        print(f"{'节点名称':<30s} {'执行次数':<10s} {'总耗时':<12s} {'平均耗时':<12s} {'最大耗时':<12s}")
        print("-"*70)

        for node_name, summary in stats['node_summary'].items():
            print(f"{node_name:<30s} "
                  f"{summary['count']:<10d} "
                  f"{summary['total_time']:<12.2f}s "
                  f"{summary['avg_time']:<12.2f}s "
                  f"{summary['max_time']:<12.2f}s")

        print("="*70 + "\n")


# 全局性能监控器实例
_global_monitor: Optional[PerformanceMonitor] = None


def get_global_monitor() -> PerformanceMonitor:
    """
    获取全局性能监控器实例

    Returns:
        PerformanceMonitor: 全局监控器
    """
    global _global_monitor
    if _global_monitor is None:
        _global_monitor = PerformanceMonitor()
    return _global_monitor


def reset_global_monitor():
    """重置全局性能监控器"""
    global _global_monitor
    _global_monitor = None
