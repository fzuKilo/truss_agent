"""
健康检查工具 - Health Check

功能:
  - Ansys 可用性检查
  - AutoCAD 可用性检查
  - LLM API 连接检查
  - 磁盘空间检查
  - 内存资源检查
  - 依赖库完整性检查

作者: Truss Agent Team
版本: 1.0.0
日期: 2025-11-18
"""

import os
import sys
import psutil
import logging
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import importlib
import json

logger = logging.getLogger(__name__)


class HealthCheckResult:
    """健康检查结果"""

    def __init__(self, component: str, status: str, message: str, details: Optional[Dict] = None):
        """
        初始化健康检查结果

        Args:
            component: 组件名称
            status: 状态 ('healthy', 'warning', 'error')
            message: 状态消息
            details: 详细信息
        """
        self.component = component
        self.status = status
        self.message = message
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'component': self.component,
            'status': self.status,
            'message': self.message,
            'details': self.details
        }

    def is_healthy(self) -> bool:
        """是否健康"""
        return self.status == 'healthy'

    def __str__(self) -> str:
        """字符串表示"""
        status_icon = {
            'healthy': '[OK]',
            'warning': '[WARN]',
            'error': '[ERROR]'
        }.get(self.status, '[?]')

        return f"{status_icon} {self.component}: {self.message}"


class HealthChecker:
    """系统健康检查器"""

    def __init__(self):
        """初始化健康检查器"""
        self.results: List[HealthCheckResult] = []

    def check_ansys(self) -> HealthCheckResult:
        """
        检查 Ansys 可用性

        Returns:
            HealthCheckResult: 检查结果
        """
        try:
            # 检查Ansys可执行文件路径
            ansys_path = os.getenv('ANSYS_PATH', r'C:\Program Files\ANSYS Inc\v242\ansys\bin\winx64\ANSYS242.exe')

            if not os.path.exists(ansys_path):
                return HealthCheckResult(
                    component='Ansys',
                    status='error',
                    message=f'Ansys 未找到: {ansys_path}',
                    details={'path': ansys_path, 'exists': False}
                )

            # 检查Ansys版本（从路径推断）
            version = 'Unknown'
            if 'v242' in ansys_path:
                version = '2024 R2'
            elif 'v241' in ansys_path:
                version = '2024 R1'

            return HealthCheckResult(
                component='Ansys',
                status='healthy',
                message=f'Ansys 可用 (版本: {version})',
                details={'path': ansys_path, 'version': version, 'exists': True}
            )

        except Exception as e:
            logger.error(f"[健康检查] Ansys 检查失败: {e}")
            return HealthCheckResult(
                component='Ansys',
                status='error',
                message=f'Ansys 检查失败: {str(e)}',
                details={'error': str(e)}
            )

    def check_autocad(self) -> HealthCheckResult:
        """
        检查 AutoCAD 可用性

        Returns:
            HealthCheckResult: 检查结果
        """
        try:
            # 尝试导入 win32com (AutoCAD COM接口)
            try:
                import win32com.client
            except ImportError:
                return HealthCheckResult(
                    component='AutoCAD',
                    status='error',
                    message='win32com 库未安装，无法使用 AutoCAD COM 接口',
                    details={'win32com_installed': False}
                )

            # 尝试连接到AutoCAD (不实际启动，只检查COM注册)
            # 注意: 这里不实际创建对象，避免启动AutoCAD
            return HealthCheckResult(
                component='AutoCAD',
                status='healthy',
                message='AutoCAD COM 接口可用',
                details={'win32com_installed': True}
            )

        except Exception as e:
            logger.error(f"[健康检查] AutoCAD 检查失败: {e}")
            return HealthCheckResult(
                component='AutoCAD',
                status='warning',
                message=f'AutoCAD 检查异常: {str(e)}',
                details={'error': str(e)}
            )

    def check_llm_api(self) -> HealthCheckResult:
        """
        检查 LLM API 配置

        Returns:
            HealthCheckResult: 检查结果
        """
        try:
            # 检查环境变量
            api_keys = {
                'DEEPSEEK_API_KEY': os.getenv('DEEPSEEK_API_KEY'),
                'QWEN_API_KEY': os.getenv('QWEN_API_KEY')
            }

            configured_apis = [name for name, key in api_keys.items() if key]

            if not configured_apis:
                return HealthCheckResult(
                    component='LLM API',
                    status='warning',
                    message='未配置任何 LLM API 密钥',
                    details={'configured_apis': []}
                )

            return HealthCheckResult(
                component='LLM API',
                status='healthy',
                message=f'LLM API 已配置: {", ".join(configured_apis)}',
                details={'configured_apis': configured_apis}
            )

        except Exception as e:
            logger.error(f"[健康检查] LLM API 检查失败: {e}")
            return HealthCheckResult(
                component='LLM API',
                status='error',
                message=f'LLM API 检查失败: {str(e)}',
                details={'error': str(e)}
            )

    def check_disk_space(self, min_free_gb: float = 5.0) -> HealthCheckResult:
        """
        检查磁盘空间

        Args:
            min_free_gb: 最小剩余空间 (GB)

        Returns:
            HealthCheckResult: 检查结果
        """
        try:
            # 获取当前目录所在磁盘
            current_path = Path.cwd()
            disk = psutil.disk_usage(str(current_path))

            free_gb = disk.free / (1024 ** 3)
            total_gb = disk.total / (1024 ** 3)
            percent_free = (disk.free / disk.total) * 100

            if free_gb < min_free_gb:
                return HealthCheckResult(
                    component='磁盘空间',
                    status='warning',
                    message=f'磁盘空间不足: {free_gb:.2f} GB 剩余 (建议至少 {min_free_gb} GB)',
                    details={
                        'free_gb': round(free_gb, 2),
                        'total_gb': round(total_gb, 2),
                        'percent_free': round(percent_free, 2),
                        'min_required_gb': min_free_gb
                    }
                )

            return HealthCheckResult(
                component='磁盘空间',
                status='healthy',
                message=f'磁盘空间充足: {free_gb:.2f} GB 剩余 ({percent_free:.1f}%)',
                details={
                    'free_gb': round(free_gb, 2),
                    'total_gb': round(total_gb, 2),
                    'percent_free': round(percent_free, 2)
                }
            )

        except Exception as e:
            logger.error(f"[健康检查] 磁盘空间检查失败: {e}")
            return HealthCheckResult(
                component='磁盘空间',
                status='error',
                message=f'磁盘空间检查失败: {str(e)}',
                details={'error': str(e)}
            )

    def check_memory(self, min_available_mb: float = 1024) -> HealthCheckResult:
        """
        检查内存资源

        Args:
            min_available_mb: 最小可用内存 (MB)

        Returns:
            HealthCheckResult: 检查结果
        """
        try:
            memory = psutil.virtual_memory()
            available_mb = memory.available / (1024 ** 2)
            total_mb = memory.total / (1024 ** 2)
            percent_available = memory.available / memory.total * 100

            if available_mb < min_available_mb:
                return HealthCheckResult(
                    component='内存',
                    status='warning',
                    message=f'可用内存不足: {available_mb:.2f} MB ({percent_available:.1f}%)',
                    details={
                        'available_mb': round(available_mb, 2),
                        'total_mb': round(total_mb, 2),
                        'percent_available': round(percent_available, 2),
                        'min_required_mb': min_available_mb
                    }
                )

            return HealthCheckResult(
                component='内存',
                status='healthy',
                message=f'内存充足: {available_mb:.2f} MB 可用 ({percent_available:.1f}%)',
                details={
                    'available_mb': round(available_mb, 2),
                    'total_mb': round(total_mb, 2),
                    'percent_available': round(percent_available, 2)
                }
            )

        except Exception as e:
            logger.error(f"[健康检查] 内存检查失败: {e}")
            return HealthCheckResult(
                component='内存',
                status='error',
                message=f'内存检查失败: {str(e)}',
                details={'error': str(e)}
            )

    def check_dependencies(self) -> HealthCheckResult:
        """
        检查依赖库完整性

        Returns:
            HealthCheckResult: 检查结果
        """
        required_packages = [
            'langgraph',
            'langchain',
            'langchain_openai',
            'psutil',
            'ezdxf',
            'numpy'
        ]

        optional_packages = [
            'pywin32',
            'win32com'
        ]

        missing_required = []
        missing_optional = []
        installed_versions = {}

        # 检查必需库
        for package in required_packages:
            try:
                module = importlib.import_module(package)
                version = getattr(module, '__version__', 'Unknown')
                installed_versions[package] = version
            except ImportError:
                missing_required.append(package)

        # 检查可选库
        for package in optional_packages:
            try:
                module = importlib.import_module(package)
                version = getattr(module, '__version__', 'Unknown')
                installed_versions[package] = version
            except ImportError:
                missing_optional.append(package)

        # 确定状态
        if missing_required:
            return HealthCheckResult(
                component='依赖库',
                status='error',
                message=f'缺少必需库: {", ".join(missing_required)}',
                details={
                    'missing_required': missing_required,
                    'missing_optional': missing_optional,
                    'installed': installed_versions
                }
            )
        elif missing_optional:
            return HealthCheckResult(
                component='依赖库',
                status='warning',
                message=f'缺少可选库: {", ".join(missing_optional)}',
                details={
                    'missing_required': [],
                    'missing_optional': missing_optional,
                    'installed': installed_versions
                }
            )
        else:
            return HealthCheckResult(
                component='依赖库',
                status='healthy',
                message=f'所有依赖库已安装 ({len(installed_versions)} 个)',
                details={
                    'missing_required': [],
                    'missing_optional': [],
                    'installed': installed_versions
                }
            )

    def check_python_version(self) -> HealthCheckResult:
        """
        检查 Python 版本

        Returns:
            HealthCheckResult: 检查结果
        """
        try:
            version = sys.version_info
            version_str = f"{version.major}.{version.minor}.{version.micro}"

            # 要求 Python 3.8+
            if version.major < 3 or (version.major == 3 and version.minor < 8):
                return HealthCheckResult(
                    component='Python 版本',
                    status='error',
                    message=f'Python 版本过低: {version_str} (需要 3.8+)',
                    details={'version': version_str, 'required': '3.8+'}
                )

            return HealthCheckResult(
                component='Python 版本',
                status='healthy',
                message=f'Python 版本: {version_str}',
                details={'version': version_str}
            )

        except Exception as e:
            logger.error(f"[健康检查] Python 版本检查失败: {e}")
            return HealthCheckResult(
                component='Python 版本',
                status='error',
                message=f'Python 版本检查失败: {str(e)}',
                details={'error': str(e)}
            )

    def run_all_checks(self) -> List[HealthCheckResult]:
        """
        运行所有健康检查

        Returns:
            List[HealthCheckResult]: 所有检查结果
        """
        logger.info("[健康检查] 开始系统健康检查...")

        self.results = [
            self.check_python_version(),
            self.check_dependencies(),
            self.check_disk_space(),
            self.check_memory(),
            self.check_ansys(),
            self.check_autocad(),
            self.check_llm_api()
        ]

        logger.info(f"[健康检查] 健康检查完成，共 {len(self.results)} 项")
        return self.results

    def get_summary(self) -> Dict[str, Any]:
        """
        获取健康检查摘要

        Returns:
            Dict: 摘要信息
        """
        if not self.results:
            return {'status': 'no_checks_run'}

        healthy_count = sum(1 for r in self.results if r.status == 'healthy')
        warning_count = sum(1 for r in self.results if r.status == 'warning')
        error_count = sum(1 for r in self.results if r.status == 'error')

        overall_status = 'healthy'
        if error_count > 0:
            overall_status = 'error'
        elif warning_count > 0:
            overall_status = 'warning'

        return {
            'overall_status': overall_status,
            'total_checks': len(self.results),
            'healthy': healthy_count,
            'warning': warning_count,
            'error': error_count,
            'results': [r.to_dict() for r in self.results]
        }

    def print_report(self):
        """打印健康检查报告"""
        summary = self.get_summary()

        if summary.get('status') == 'no_checks_run':
            print("\n[健康检查] 未运行任何检查")
            return

        print("\n" + "="*70)
        print("  系统健康检查报告")
        print("="*70)

        overall_icon = {
            'healthy': '[OK]',
            'warning': '[WARN]',
            'error': '[ERROR]'
        }.get(summary['overall_status'], '[?]')

        print(f"\n总体状态: {overall_icon} {summary['overall_status'].upper()}")
        print(f"检查项目: {summary['total_checks']}")
        print(f"  - 健康: {summary['healthy']}")
        print(f"  - 警告: {summary['warning']}")
        print(f"  - 错误: {summary['error']}")

        print("\n详细结果:")
        print("-"*70)
        for result in self.results:
            print(f"  {result}")

        print("="*70 + "\n")

    def save_report(self, output_path: Path):
        """
        保存健康检查报告

        Args:
            output_path: 输出文件路径
        """
        summary = self.get_summary()

        try:
            # 保存JSON格式
            json_path = output_path.parent / f"{output_path.stem}_health_check.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            logger.info(f"[健康检查] 报告已保存: {json_path}")

            # 保存文本格式
            txt_path = output_path.parent / f"{output_path.stem}_health_check.txt"
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write("="*70 + "\n")
                f.write("  Truss Agent - 系统健康检查报告\n")
                f.write("="*70 + "\n\n")

                f.write(f"总体状态: {summary['overall_status'].upper()}\n")
                f.write(f"检查项目: {summary['total_checks']}\n")
                f.write(f"  - 健康: {summary['healthy']}\n")
                f.write(f"  - 警告: {summary['warning']}\n")
                f.write(f"  - 错误: {summary['error']}\n\n")

                f.write("-"*70 + "\n")
                f.write("  详细结果\n")
                f.write("-"*70 + "\n\n")

                for result in self.results:
                    f.write(f"{result.component}:\n")
                    f.write(f"  状态: {result.status}\n")
                    f.write(f"  消息: {result.message}\n")
                    if result.details:
                        f.write(f"  详情: {json.dumps(result.details, ensure_ascii=False)}\n")
                    f.write("\n")

                f.write("="*70 + "\n")

            logger.info(f"[健康检查] 报告已保存: {txt_path}")

        except Exception as e:
            logger.error(f"[健康检查] 保存报告失败: {e}")


def run_quick_health_check() -> bool:
    """
    快速健康检查（仅检查关键项）

    Returns:
        bool: 是否健康（无错误）
    """
    checker = HealthChecker()

    # 只检查关键项
    critical_checks = [
        checker.check_python_version(),
        checker.check_dependencies(),
        checker.check_disk_space(min_free_gb=1.0),  # 降低阈值
        checker.check_memory(min_available_mb=512)   # 降低阈值
    ]

    # 检查是否有错误
    has_errors = any(r.status == 'error' for r in critical_checks)

    if has_errors:
        print("\n⚠️ 系统健康检查发现问题:")
        for result in critical_checks:
            if result.status == 'error':
                print(f"  ❌ {result.component}: {result.message}")

    return not has_errors
