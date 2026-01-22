"""
统一错误处理模块
提供三级错误处理架构：工具级 -> 节点级 -> 工作流级
"""
import sys
import traceback
from pathlib import Path
from typing import Dict, Any, Optional, Callable, List
from enum import Enum
import json
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class ErrorSeverity(Enum):
    """错误严重程度"""
    INFO = "info"           # 信息，不影响执行
    WARNING = "warning"     # 警告，可继续但需注意
    ERROR = "error"         # 错误，当前操作失败
    CRITICAL = "critical"   # 严重，工作流中断


class ErrorCategory(Enum):
    """错误分类"""
    TOOL_ERROR = "tool_error"               # 工具级错误（Ansys、CAD）
    NODE_ERROR = "node_error"               # 节点级错误（NLU、诊断、优化）
    WORKFLOW_ERROR = "workflow_error"       # 工作流级错误（LangGraph）
    VALIDATION_ERROR = "validation_error"   # 参数验证错误
    NETWORK_ERROR = "network_error"         # 网络/API错误（LLM调用）
    FILE_ERROR = "file_error"               # 文件I/O错误
    UNKNOWN_ERROR = "unknown_error"         # 未知错误


class TrussAgentError(Exception):
    """桁架Agent基础异常类"""

    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.UNKNOWN_ERROR,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        details: Optional[Dict[str, Any]] = None,
        recoverable: bool = False,
        suggestions: Optional[List[str]] = None
    ):
        """
        初始化异常

        Args:
            message: 错误消息
            category: 错误分类
            severity: 严重程度
            details: 详细信息
            recoverable: 是否可恢复
            suggestions: 修复建议
        """
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.details = details or {}
        self.recoverable = recoverable
        self.suggestions = suggestions or []
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "message": self.message,
            "category": self.category.value,
            "severity": self.severity.value,
            "details": self.details,
            "recoverable": self.recoverable,
            "suggestions": self.suggestions,
            "timestamp": self.timestamp
        }

    def __str__(self) -> str:
        """字符串表示"""
        return f"[{self.severity.value.upper()}] {self.category.value}: {self.message}"


class AnsysError(TrussAgentError):
    """Ansys分析错误"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message=message,
            category=ErrorCategory.TOOL_ERROR,
            **kwargs
        )


class CADError(TrussAgentError):
    """CAD生成错误"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message=message,
            category=ErrorCategory.TOOL_ERROR,
            **kwargs
        )


class NLUError(TrussAgentError):
    """自然语言理解错误"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message=message,
            category=ErrorCategory.NODE_ERROR,
            **kwargs
        )


class OptimizationError(TrussAgentError):
    """优化节点错误"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message=message,
            category=ErrorCategory.NODE_ERROR,
            **kwargs
        )


class AnsysErrorParser:
    """Ansys错误智能解析器"""

    # 常见APDL错误模式和建议
    ERROR_PATTERNS = {
        "keyopt": {
            "keywords": ["keyopt", "key option"],
            "suggestions": [
                "检查KEYOPT命令语法",
                "确认单元类型支持该选项",
                "查看Ansys单元手册确认KEYOPT选项"
            ]
        },
        "element": {
            "keywords": ["element", "elem", "etype"],
            "suggestions": [
                "检查单元类型定义(ET命令)",
                "确认节点顺序正确",
                "验证单元材料属性已定义"
            ]
        },
        "material": {
            "keywords": ["material", "mp", "mpdata"],
            "suggestions": [
                "检查材料属性定义(MP命令)",
                "确认材料编号正确",
                "验证弹性模量和泊松比在合理范围"
            ]
        },
        "node": {
            "keywords": ["node", "nsel"],
            "suggestions": [
                "检查节点编号重复",
                "确认节点坐标格式正确",
                "验证节点是否已创建"
            ]
        },
        "solve": {
            "keywords": ["solve", "solution", "convergence"],
            "suggestions": [
                "检查边界条件是否完整",
                "确认荷载施加正确",
                "尝试调整求解器参数",
                "检查结构是否存在刚体位移"
            ]
        },
        "file": {
            "keywords": ["file", "path", "directory"],
            "suggestions": [
                "检查文件路径是否存在",
                "确认文件权限",
                "验证文件名中无特殊字符"
            ]
        },
        "license": {
            "keywords": ["license", "产品", "许可"],
            "suggestions": [
                "检查Ansys许可证是否有效",
                "确认许可证服务器连接",
                "验证产品功能模块授权"
            ]
        }
    }

    @classmethod
    def parse_ansys_error(cls, error_message: str, apdl_file: Optional[str] = None) -> Dict[str, Any]:
        """
        解析Ansys错误消息

        Args:
            error_message: 错误消息
            apdl_file: APDL文件路径(可选)

        Returns:
            解析结果字典,包含error_type, suggestions, details
        """
        error_message_lower = error_message.lower()

        # 匹配错误类型
        matched_type = None
        for error_type, pattern in cls.ERROR_PATTERNS.items():
            if any(keyword in error_message_lower for keyword in pattern["keywords"]):
                matched_type = error_type
                break

        if not matched_type:
            matched_type = "unknown"
            suggestions = [
                "查看完整的Ansys错误日志",
                "检查APDL脚本语法",
                "确认Ansys版本兼容性"
            ]
        else:
            suggestions = cls.ERROR_PATTERNS[matched_type]["suggestions"]

        result = {
            "error_type": matched_type,
            "suggestions": suggestions,
            "details": {
                "original_message": error_message
            }
        }

        # 如果提供了APDL文件,添加到详情
        if apdl_file:
            result["details"]["apdl_file"] = apdl_file

        return result


class ErrorHandler:
    """统一错误处理器"""

    def __init__(self, enable_logging: bool = True, log_file: Optional[Path] = None):
        """
        初始化错误处理器

        Args:
            enable_logging: 是否启用日志记录
            log_file: 日志文件路径
        """
        self.enable_logging = enable_logging
        self.log_file = log_file or PROJECT_ROOT / "output" / "error.log"
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        # 错误历史记录
        self.error_history: List[Dict[str, Any]] = []

        # Ansys错误解析器
        self.ansys_parser = AnsysErrorParser()

    def handle_error(
        self,
        error: Exception,
        context: str = "",
        fallback: Optional[Callable] = None,
        state: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        统一错误处理入口

        Args:
            error: 异常对象
            context: 错误上下文描述
            fallback: 回退函数
            state: 当前状态（用于保存）

        Returns:
            错误处理结果字典
        """
        # 1. 转换为TrussAgentError
        if isinstance(error, TrussAgentError):
            truss_error = error
        else:
            truss_error = self._convert_exception(error, context)

        # 2. 记录错误
        error_dict = truss_error.to_dict()
        error_dict["context"] = context
        error_dict["traceback"] = traceback.format_exc()
        self.error_history.append(error_dict)

        # 3. 打印错误信息
        self._print_error(truss_error, context)

        # 4. 写入日志
        if self.enable_logging:
            self._log_error(error_dict)

        # 5. 保存状态（如果严重）
        if state and truss_error.severity in [ErrorSeverity.ERROR, ErrorSeverity.CRITICAL]:
            self._save_state(state, error_dict)

        # 6. 尝试恢复
        result = {
            "success": False,
            "error": error_dict,
            "recovered": False
        }

        if truss_error.recoverable and fallback:
            try:
                print(f"[RECOVERY] 尝试使用回退方案...")
                fallback_result = fallback()
                result["success"] = True
                result["recovered"] = True
                result["fallback_result"] = fallback_result
                print(f"[OK] 回退方案执行成功")
            except Exception as e:
                print(f"[ERROR] 回退方案失败: {e}")
                result["fallback_error"] = str(e)

        return result

    def _convert_exception(self, error: Exception, context: str) -> TrussAgentError:
        """将普通异常转换为TrussAgentError"""
        error_message = str(error)
        error_type = type(error).__name__
        details = {"original_type": error_type, "context": context}

        # 根据错误类型和上下文判断分类
        if "ansys" in context.lower() or "apdl" in context.lower():
            category = ErrorCategory.TOOL_ERROR
            # 使用智能解析器分析Ansys错误
            parsed = self.ansys_parser.parse_ansys_error(error_message)
            suggestions = parsed["suggestions"]
            details.update(parsed["details"])
            details["ansys_error_type"] = parsed["error_type"]
        elif "cad" in context.lower() or "autocad" in context.lower():
            category = ErrorCategory.TOOL_ERROR
            suggestions = ["检查AutoCAD安装", "确认COM接口可用", "重启AutoCAD", "查看COM错误日志"]
        elif "llm" in context.lower() or "deepseek" in context.lower() or "nlu" in context.lower():
            category = ErrorCategory.NETWORK_ERROR
            suggestions = ["检查API密钥", "验证网络连接", "查看API余额", "尝试重新调用"]
        elif "file" in error_type.lower() or "io" in error_type.lower():
            category = ErrorCategory.FILE_ERROR
            suggestions = ["检查文件路径", "验证文件权限", "确保磁盘空间充足"]
        else:
            category = ErrorCategory.UNKNOWN_ERROR
            suggestions = ["查看完整错误堆栈", "检查系统环境", "联系技术支持"]

        return TrussAgentError(
            message=f"{error_type}: {error_message}",
            category=category,
            severity=ErrorSeverity.ERROR,
            details=details,
            recoverable=False,
            suggestions=suggestions
        )

    def _print_error(self, error: TrussAgentError, context: str):
        """打印错误信息到控制台"""
        print("\n" + "=" * 70)
        print(f"[ERROR] {error.category.value.upper()}")
        print("=" * 70)
        if context:
            print(f"Context: {context}")
        print(f"Message: {error.message}")
        print(f"Severity: {error.severity.value}")
        print(f"Recoverable: {'Yes' if error.recoverable else 'No'}")

        if error.details:
            print("\nDetails:")
            for key, value in error.details.items():
                print(f"  {key}: {value}")

        if error.suggestions:
            print("\nSuggestions:")
            for i, suggestion in enumerate(error.suggestions, 1):
                print(f"  {i}. {suggestion}")

        print("=" * 70 + "\n")

    def _log_error(self, error_dict: Dict[str, Any]):
        """写入错误日志"""
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(error_dict, ensure_ascii=False, indent=2))
                f.write("\n" + "=" * 70 + "\n")
        except Exception as e:
            print(f"[WARNING] 日志写入失败: {e}")

    def _save_state(self, state: Dict[str, Any], error_dict: Dict[str, Any]):
        """保存错误时的状态"""
        try:
            state_file = self.log_file.parent / f"error_state_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            state_data = {
                "state": state,
                "error": error_dict,
                "timestamp": datetime.now().isoformat()
            }
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state_data, f, ensure_ascii=False, indent=2)
            print(f"[INFO] 状态已保存到: {state_file}")
        except Exception as e:
            print(f"[WARNING] 状态保存失败: {e}")

    def get_error_summary(self) -> Dict[str, Any]:
        """获取错误统计摘要"""
        if not self.error_history:
            return {"total_errors": 0}

        summary = {
            "total_errors": len(self.error_history),
            "by_category": {},
            "by_severity": {},
            "recoverable_count": 0,
            "recent_errors": self.error_history[-5:]  # 最近5个错误
        }

        for error in self.error_history:
            # 按分类统计
            category = error.get("category", "unknown")
            summary["by_category"][category] = summary["by_category"].get(category, 0) + 1

            # 按严重程度统计
            severity = error.get("severity", "unknown")
            summary["by_severity"][severity] = summary["by_severity"].get(severity, 0) + 1

            # 可恢复计数
            if error.get("recoverable", False):
                summary["recoverable_count"] += 1

        return summary


# 全局错误处理器实例
global_error_handler = ErrorHandler()


def handle_tool_error(func: Callable) -> Callable:
    """工具级错误处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            context = f"Tool: {func.__name__}"
            result = global_error_handler.handle_error(e, context)
            return result
    return wrapper


def handle_node_error(func: Callable) -> Callable:
    """节点级错误处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            context = f"Node: {func.__name__}"
            # 节点错误尝试返回安全状态
            state = kwargs.get("state", args[0] if args else {})
            if isinstance(state, dict):
                state["next_action"] = "error"
                state["error"] = str(e)
            result = global_error_handler.handle_error(e, context, state=state)
            return state if isinstance(state, dict) else result
    return wrapper


if __name__ == "__main__":
    # 测试错误处理器
    print("Testing Error Handler...")

    # 测试1: 基本错误
    try:
        raise ValueError("Test error")
    except Exception as e:
        result = global_error_handler.handle_error(e, "Test context 1")
        print(f"Result: {result['success']}")

    # 测试2: TrussAgentError
    try:
        raise AnsysError(
            "Ansys analysis failed",
            severity=ErrorSeverity.ERROR,
            recoverable=True,
            suggestions=["Check APDL script", "Verify Ansys installation"]
        )
    except Exception as e:
        result = global_error_handler.handle_error(e, "Test context 2")
        print(f"Result: {result['success']}")

    # 测试3: 错误摘要
    summary = global_error_handler.get_error_summary()
    print(f"\nError Summary:")
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    print("\n[OK] Error handler test completed!")
