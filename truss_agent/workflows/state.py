"""
State Schema for Truss Design Workflow
定义LangGraph工作流的状态结构
"""
from typing import TypedDict, Optional, Dict, Any, List
from typing_extensions import Annotated


class TrussDesignState(TypedDict):
    """
    桁架设计工作流状态

    这个状态会在整个工作流中传递，每个节点可以读取和更新状态
    """

    # ========== 输入参数 ==========
    user_query: Optional[str]
    """
    用户自然语言输入（Phase 2新增）
    例如："设计一个跨度24米的厂房桁架，承受屋面荷载3kN/m^2"
    """

    truss_params: Dict[str, Any]
    """
    桁架参数字典 (支持2D和3D桁架 - Phase 5扩展)

    2D桁架参数:
    {
        "truss_type": "simple/plane/bridge/roof",
        "span": 6000,  # mm
        "height": 1500,  # mm
        "segments": 4,
        "width": 1000,  # mm
        "material": {...},
        "section": {...},
        "loads": {...}
    }

    3D桁架参数 (Phase 5新增):
    {
        "truss_type": "space/grid/tower",  # 空间桁架类型
        "span_x": 24000,  # mm, x方向跨度
        "span_y": 12000,  # mm, y方向跨度
        "height": 4000,  # mm, 桁架高度
        "segments_x": 8,  # x方向分段数
        "segments_y": 4,  # y方向分段数
        "grid_pattern": "orthogonal/diagonal/two-way",  # 网格模式
        "support_type": "four_corner/perimeter/column",  # 支撑类型
        "width": 1000,  # mm (预留，3D中可能不使用)
        "material": {...},
        "section": {...},
        "loads": {...}
    }

    向后兼容说明:
    - 如果span_y为None或不存在，则为2D桁架，使用span
    - 如果span_y存在且为正数，则为3D桁架，使用span_x和span_y
    """

    parsed_input: Optional[Dict[str, Any]]
    """
    NLU解析结果（Phase 2新增）
    {
        "parameters": {...},
        "confidence": 0.95,
        "missing_info": [],
        "user_intent": "design"
    }
    """

    # ========== Ansys分析结果 ==========
    ansys_result: Optional[Dict[str, Any]]
    """
    Ansys分析结果
    {
        "success": True/False,
        "apdl_file": "path/to/file.txt",
        "validation_passed": True/False,
        "analysis_result": {
            "max_stress": 30.5,
            "max_displacement": 2.5,
            "stress_ratio": 0.142,
            "displacement_ratio": 0.104,
            "is_valid": True/False
        },
        "error": None
    }
    """

    # ========== 验证结果 ==========
    validation_result: Optional[Dict[str, Any]]
    """
    验证结果
    {
        "is_valid": True/False,
        "issues": ["应力超限", "挠度过大"],
        "recommendations": ["增大截面", "提高桁架高度"]
    }
    """

    # ========== 诊断结果 (Phase 3新增) ==========
    diagnosis_result: Optional[Dict[str, Any]]
    """
    详细诊断结果（Phase 3新增）
    {
        "is_valid": True/False,
        "problems": [
            {
                "type": "stress_exceeded/displacement_exceeded",
                "description": "应力超限 20%",
                "actual_value": 258.0,
                "allowed_value": 215.0,
                "ratio": 1.2,
                "excess_percentage": 20.0,
                "severity": "moderate"
            }
        ],
        "problem_count": 1,
        "max_stress": 258.0,
        "max_allowed_stress": 215.0,
        "stress_ratio": 1.2,
        "max_displacement": 30.5,
        "max_allowed_displacement": 24.0,
        "displacement_ratio": 1.27,
        "height_span_ratio": 0.125,
        "next_action": "optimize/generate_cad"
    }
    """

    # ========== CAD生成结果 ==========
    cad_result: Optional[Dict[str, Any]]
    """
    CAD生成结果
    {
        "success": True/False,
        "dwg_files": ["path1.dwg", "path2.dwg"],
        "save_folder": "path/to/folder",
        "error": None
    }
    """

    cad_output_dir: Optional[str]
    """
    CAD文件输出目录（可选）
    如果指定，CAD文件将输出到此目录而不是默认的output/cad
    """

    # ========== 控制流 ==========
    next_action: str
    """
    下一步动作
    - "nlu": 自然语言理解 (Phase 2)
    - "analyze": 执行Ansys分析
    - "validate": 验证分析结果 (Phase 1-2)
    - "diagnose": 详细诊断 (Phase 3)
    - "optimize": 参数优化 (Phase 3)
    - "generate_cad": 生成CAD图纸
    - "finish": 完成
    - "error": 错误终止
    """

    # ========== 迭代控制（预留给Phase 3优化循环） ==========
    iteration_count: int
    """当前迭代次数（优化循环使用）"""

    max_iterations: int
    """最大迭代次数"""

    optimization_history: List[Dict[str, Any]]
    """优化历史记录（预留）"""

    # ========== 早停机制 (Phase 5优化) ==========
    consecutive_valid_count: int
    """连续满足规范要求的次数（用于早停）"""

    # ========== 错误信息 ==========
    error_message: Optional[str]
    """错误信息"""

    # ========== 日志信息 ==========
    logs: List[str]
    """执行日志"""


def create_initial_state(
    truss_params: Dict[str, Any] = None,
    user_query: str = None,
    cad_output_dir: str = None
) -> TrussDesignState:
    """
    创建初始状态

    支持两种模式：
    1. 直接提供结构化参数（Phase 1模式）
    2. 提供自然语言输入（Phase 2模式）

    Args:
        truss_params: 桁架参数（可选）
        user_query: 用户自然语言输入（可选）
        cad_output_dir: CAD文件输出目录（可选）

    Returns:
        初始化的状态字典
    """
    from config import MAX_ITERATIONS

    # 确定初始动作
    if user_query:
        next_action = "nlu"  # 有自然语言输入，先执行NLU
        truss_params = truss_params or {}
    else:
        next_action = "analyze"  # 直接分析（Phase 1模式）
        truss_params = truss_params or {}

    return TrussDesignState(
        user_query=user_query,
        truss_params=truss_params,
        parsed_input=None,
        ansys_result=None,
        validation_result=None,
        diagnosis_result=None,
        cad_result=None,
        cad_output_dir=cad_output_dir,
        next_action=next_action,
        iteration_count=0,
        max_iterations=MAX_ITERATIONS,  # 修复: 使用config中的统一配置
        consecutive_valid_count=0,  # Phase 5优化: 早停机制
        optimization_history=[],
        error_message=None,
        logs=[]
    )


def add_log(state: TrussDesignState, message: str) -> TrussDesignState:
    """
    添加日志消息

    Args:
        state: 当前状态
        message: 日志消息

    Returns:
        更新后的状态
    """
    state["logs"].append(message)
    return state


def is_3d_truss(truss_params: Dict[str, Any]) -> bool:
    """
    判断是否为3D桁架 (Phase 5新增)

    判断逻辑:
    1. 如果span_y存在且不为None且大于0，则为3D桁架
    2. 如果truss_type为space/grid/tower，则为3D桁架
    3. 否则为2D桁架

    Args:
        truss_params: 桁架参数字典

    Returns:
        True: 3D桁架
        False: 2D桁架
    """
    if not truss_params:
        return False

    # 方法1: 检查span_y参数
    span_y = truss_params.get("span_y")
    if span_y is not None and span_y > 0:
        return True

    # 方法2: 检查桁架类型
    truss_type = truss_params.get("truss_type", "").lower()
    if truss_type in ["space", "grid", "tower", "space_truss", "网架", "空间桁架"]:
        return True

    return False


def get_effective_span(truss_params: Dict[str, Any], direction: str = "x") -> float:
    """
    获取有效跨度 (支持2D和3D) (Phase 5新增)

    Args:
        truss_params: 桁架参数字典
        direction: "x" 或 "y" (仅3D桁架使用)

    Returns:
        有效跨度 (mm)
    """
    if is_3d_truss(truss_params):
        # 3D桁架
        if direction == "x":
            return truss_params.get("span_x", truss_params.get("span", 0))
        elif direction == "y":
            return truss_params.get("span_y", 0)
    else:
        # 2D桁架
        return truss_params.get("span", 0)


def get_effective_segments(truss_params: Dict[str, Any], direction: str = "x") -> int:
    """
    获取有效分段数 (支持2D和3D) (Phase 5新增)

    Args:
        truss_params: 桁架参数字典
        direction: "x" 或 "y" (仅3D桁架使用)

    Returns:
        有效分段数
    """
    if is_3d_truss(truss_params):
        # 3D桁架
        if direction == "x":
            return truss_params.get("segments_x", truss_params.get("segments", 4))
        elif direction == "y":
            return truss_params.get("segments_y", 4)
    else:
        # 2D桁架
        return truss_params.get("segments", 4)
