"""
LangGraph Workflow Definition

"""
import sys
from pathlib import Path
from typing import Callable, Dict, Any

#
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from langgraph.graph import StateGraph, END
from workflows.state import TrussDesignState
from agents.nodes import nodes
from agents.nlu_node import nlu_node
from agents.parameter_validation_node import parameter_validation_node  # 参数验证节点
from agents.diagnosis_node import diagnosis_node
# from agents.optimization_node import optimization_node  # 传统优化节点（已替换为混合优化）
from agents.hybrid_optimization_node import hybrid_optimization_node  # 混合优化节点（LLM + 传统算法）
from utils.error_handler import (
    global_error_handler,
    TrussAgentError,
    ErrorCategory,
    ErrorSeverity
)


def safe_node_wrapper(node_func: Callable, node_name: str) -> Callable:
    """
    节点安全包装器 - 捕获节点执行中的所有异常

    功能：
    1. 捕获节点执行中的未处理异常
    2. 使用全局错误处理器记录错误
    3. 确保工作流能够优雅降级
    4. 设置错误状态并终止工作流

    Args:
        node_func: 原始节点函数
        node_name: 节点名称（用于日志）

    Returns:
        包装后的安全节点函数
    """
    def wrapped_node(state: TrussDesignState) -> TrussDesignState:
        try:
            print(f"\n[安全包装器] 执行节点: {node_name}")
            result = node_func(state)

            # 检查节点是否返回了错误状态
            if result.get("error"):
                print(f"[安全包装器] 节点 {node_name} 返回错误状态")

            return result

        except KeyboardInterrupt:
            # 用户中断 - 特殊处理
            print(f"\n[安全包装器] 用户中断节点: {node_name}")

            if not isinstance(state, dict):
                state = {"truss_params": {}, "logs": []}

            state["error"] = "用户中断执行"
            state["next_action"] = "error"
            state["interrupted"] = True

            logs = state.get("logs", [])
            logs.append(f"[中断] 用户在节点 {node_name} 中断执行")
            state["logs"] = logs

            raise  # 重新抛出，让外层处理

        except Exception as e:
            # 未预期的异常 - 全局捕获
            print(f"\n[安全包装器] 节点 {node_name} 发生未处理异常: {e}")

            # 创建工作流级错误
            workflow_error = TrussAgentError(
                message=f"工作流节点 {node_name} 执行失败: {str(e)}",
                category=ErrorCategory.WORKFLOW_ERROR,
                severity=ErrorSeverity.CRITICAL,
                recoverable=False,
                suggestions=[
                    f"检查节点 {node_name} 的输入参数",
                    "查看详细错误日志",
                    "验证前置节点的输出",
                    "检查系统资源状态"
                ],
                details={
                    "node_name": node_name,
                    "state_keys": list(state.keys()) if isinstance(state, dict) else [],
                    "exception_type": type(e).__name__
                }
            )

            # 使用全局错误处理器
            handled_result = global_error_handler.handle_error(
                workflow_error,
                f"Workflow Node: {node_name}",
                state=state
            )

            # 确保state是字典
            if not isinstance(state, dict):
                state = {"truss_params": {}, "logs": []}

            # 更新状态
            state["error"] = f"节点 {node_name} 执行失败: {str(e)}"
            state["error_details"] = handled_result.get("error", {})
            state["next_action"] = "error"
            state["failed_node"] = node_name

            # 添加日志
            logs = state.get("logs", [])
            logs.append(f"[错误] 节点 {node_name} 执行失败")
            state["logs"] = logs

            return state

    return wrapped_node


def create_truss_design_workflow() -> StateGraph:
    """
    

    
    START
      |
    [Ansys]
      |
    []
      |
    [CAD]
      |
    END

    Returns:
        
    """

    print("\n" + "="*70)
    print(" LangGraph")
    print("="*70)

    # 
    workflow = StateGraph(TrussDesignState)

    #
    print("\n添加节点（带安全包装器）:")
    print("  - nlu - 自然语言理解 (Phase 2)")
    workflow.add_node("nlu", safe_node_wrapper(nlu_node, "nlu"))

    print("  - parameter_validation - 参数合理性验证")
    workflow.add_node("parameter_validation", safe_node_wrapper(parameter_validation_node, "parameter_validation"))

    print("  - ansys_analysis - Ansys有限元分析")
    workflow.add_node("ansys_analysis", safe_node_wrapper(nodes.ansys_analysis_node, "ansys_analysis"))

    print("  - result_validation - 结果验证 (Phase 1-2)")
    workflow.add_node("result_validation", safe_node_wrapper(nodes.result_validation_node, "result_validation"))

    print("  - diagnosis - 结果诊断 (Phase 3.1)")
    workflow.add_node("diagnosis", safe_node_wrapper(diagnosis_node, "diagnosis"))

    print("  - optimization - 混合优化（LLM+算法，Phase 3.4）")
    workflow.add_node("optimization", safe_node_wrapper(hybrid_optimization_node, "optimization"))

    print("  - cad_generation - CAD图纸生成")
    workflow.add_node("cad_generation", safe_node_wrapper(nodes.cad_generation_node, "cad_generation"))

    #
    print("\n:")

    # START -> (nlu or ansys_analysis)
    def route_start(state: TrussDesignState) -> str:
        """START: next_action"""
        next_action = state.get("next_action", "analyze")
        if next_action == "nlu":
            print("  START -> nlu (Phase 2)")
            return "nlu"
        else:
            print("  START -> ansys_analysis (Phase 1)")
            return "ansys_analysis"

    print("  START -> [] ()")
    workflow.set_conditional_entry_point(
        route_start,
        {
            "nlu": "nlu",
            "ansys_analysis": "ansys_analysis"
        }
    )

    # nlu -> next_action
    print("  nlu -> []")
    workflow.add_conditional_edges(
        "nlu",
        nodes.route_next_step,
        {
            "validate_parameters": "parameter_validation",
            "analyze": "ansys_analysis",
            "error": END
        }
    )

    # parameter_validation -> next_action
    print("  parameter_validation -> []")
    workflow.add_conditional_edges(
        "parameter_validation",
        nodes.route_next_step,
        {
            "analyze": "ansys_analysis",
            "error": END
        }
    )

    # ansys_analysis -> next_action
    print("  ansys_analysis -> []")
    workflow.add_conditional_edges(
        "ansys_analysis",
        nodes.route_next_step,
        {
            "validate": "result_validation",
            "diagnose": "diagnosis",
            "error": END
        }
    )

    # result_validation -> next_action (Phase 1-2)
    print("  result_validation -> []")
    workflow.add_conditional_edges(
        "result_validation",
        nodes.route_next_step,
        {
            "generate_cad": "cad_generation",
            "error": END
        }
    )

    # diagnosis -> next_action (Phase 3)
    print("  diagnosis -> []")
    workflow.add_conditional_edges(
        "diagnosis",
        nodes.route_next_step,
        {
            "optimize": "optimization",  # Phase 3.2
            "analyze": "ansys_analysis",  # Phase 5修复: 震荡检测后重新分析
            "generate_cad": "cad_generation",
            "end": END,  # 安全终止：设计失败
            "error": END
        }
    )

    # optimization -> next_action (Phase 3.2)
    print("  optimization -> []")
    workflow.add_conditional_edges(
        "optimization",
        nodes.route_next_step,
        {
            "analyze": "ansys_analysis",  # 重新分析（形成循环）
            "generate_cad": "cad_generation",
            "error": END
        }
    )

    # cad_generation -> next_action
    print("  cad_generation -> []")
    workflow.add_conditional_edges(
        "cad_generation",
        nodes.route_next_step,
        {
            "finish": END,
            "error": END
        }
    )

    # 
    print("\n...")
    compiled_workflow = workflow.compile()

    print("[OK] ")
    print("="*70)

    return compiled_workflow


def visualize_workflow():
    """可视化工作流结构（文本形式）"""
    print("\n" + "="*70)
    print("[WORKFLOW] 工作流结构可视化")
    print("="*70)
    print("""
START
  |
  v
[1] Ansys Analysis Node
  - 读取桁架参数
  - 生成APDL脚本
  - 执行结构分析
  - 返回应力、位移等结果
  |
  v
[条件路由]
  |
  +-- 成功 --> [2] Validation Node
  |              - 检查应力
  |              - 检查位移
  |              - 诊断问题
  |              |
  |              v
  |            [条件路由]
  |              |
  |              +-- 合格/不合格 --> [3] CAD Generation Node
  |                                    - 连接AutoCAD
  |                                    - 生成国标图纸
  |                                    - 保存DWG文件
  |                                    |
  |                                    v
  |                                  [条件路由]
  |                                    |
  |                                    +-- 成功 --> END
  |                                    |
  |                                    +-- 失败 --> END
  |
  +-- 失败 --> END

说明:
- Phase 1: 线性流程，即使验证不通过也会继续生成CAD
- Phase 3: 将在验证不通过时进入优化循环
    """)
    print("="*70)


if __name__ == "__main__":
    # 
    print("")

    try:
        workflow = create_truss_design_workflow()
        print("\n[OK] ")

        # 
        visualize_workflow()

    except Exception as e:
        print(f"\n[ERROR] : {e}")
        import traceback
        traceback.print_exc()
