"""
NLU (Natural Language Understanding) 节点
自然语言理解 - 将用户输入转换为结构化参数
"""
import sys
from pathlib import Path
from typing import Dict, Any

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.state import TrussDesignState
from workflows.prompts import (
    SYSTEM_PROMPT,
    PARSE_USER_INPUT_PROMPT,
    build_few_shot_prompt,
    format_confirmation_message
)
from utils.llm_client import LLMClient
from utils.parameter_validator import LLMOutputParser
from utils.error_handler import global_error_handler, NLUError, ErrorSeverity


def nlu_node(state: TrussDesignState) -> TrussDesignState:
    """
    NLU节点 - 解析用户自然语言输入

    功能：
    1. 获取用户输入
    2. 调用LLM解析参数
    3. 验证和填充默认值
    4. 更新状态

    Args:
        state: 当前状态

    Returns:
        更新后的状态
    """
    print("\n" + "="*70)
    print("[NLU Node] 自然语言理解")
    print("="*70)

    # 确保状态对象有效
    if state is None:
        print("[ERROR] 状态对象为None")
        return {
            "error": "状态对象无效",
            "next_action": "error",
            "truss_params": {},
            "logs": []
        }

    try:
        # 1. 获取用户输入
        user_query = state.get("user_query", "")
        if not user_query:
            print("[ERROR] 用户输入为空")
            state["error"] = "用户输入为空"
            state["next_action"] = "error"
            return state

        import logging
        logger = logging.getLogger(__name__)

        print(f"\n用户输入: {user_query}")
        logger.debug(f"输入长度: {len(user_query)} 字符")

        # 2. 创建 LLM 客户端
        print("\n初始化 LLM 客户端...")
        llm_client = LLMClient()

        # 3. 构建提示词（使用 Few-shot）
        print("构建 Few-shot 提示词...")
        # 使用Few-shot示例提高3D桁架解析准确性（Phase 5）
        full_prompt = build_few_shot_prompt(user_query)

        # 4. 调用 LLM 解析
        print("调用 LLM 解析参数...")
        result = llm_client.parse_user_input(
            user_input=user_query,
            system_prompt=SYSTEM_PROMPT,
            parse_prompt=full_prompt  # 使用包含Few-shot示例的完整prompt
        )

        # 5. 检查调用是否成功
        if not result['success']:
            error_msg = f"LLM调用失败: {result['error']}"
            print(f"[ERROR] {error_msg}")

            # 使用错误处理器记录
            nlu_error = NLUError(
                message=error_msg,
                severity=ErrorSeverity.ERROR,
                recoverable=True,
                suggestions=["检查API密钥配置", "验证网络连接", "查看API余额", "检查模型可用性"],
                details={"llm_result": result, "user_query": user_query}
            )
            global_error_handler.handle_error(nlu_error, "NLU - LLM Call", state=state)

            state["error"] = error_msg
            state["next_action"] = "error"
            return state

        llm_output = result['content']
        print(f"\n[OK] LLM 响应成功")
        print(f"使用 tokens: {result['usage']['total_tokens']}")
        # 安全打印LLM输出（处理特殊字符）
        try:
            print(f"LLM 输出:\n{llm_output[:200]}...")
        except UnicodeEncodeError:
            safe_output = llm_output[:200].replace('²', '^2').replace('³', '^3')
            print(f"LLM 输出:\n{safe_output}...")
        logger.debug(f"完整输出长度: {len(llm_output)} 字符")

        # 6. 解析 LLM 输出
        print("\n解析 LLM 输出...")
        parser = LLMOutputParser()

        try:
            parsed = parser.parse_json_output(llm_output)
            print(f"[OK] JSON 解析成功")
            print(f"  桁架类型: {parsed.parameters.truss_type}")
            print(f"  跨度: {parsed.parameters.span}mm")
            print(f"  高度: {parsed.parameters.height}mm" if parsed.parameters.height else "  高度: 未指定（将自动计算）")
            print(f"  节间数: {parsed.parameters.segments}")
            print(f"  荷载: {parsed.parameters.vertical_load}N")
            print(f"  置信度: {parsed.confidence}")
            logger.debug(f"缺失信息: {parsed.missing_info if parsed.missing_info else '无'}")

            # 7. 验证和填充参数
            print("\n验证和填充参数...")
            filled_params, warnings = parser.validate_and_fill(parsed)

            print(f"[OK] 参数验证完成")
            print(f"  高度: {filled_params['height']}mm")
            print(f"  节间数: {filled_params['segments']}")
            # vertical_load现在在loads字典中
            load_value = filled_params.get('loads', {}).get('vertical_load', 0)
            print(f"  荷载: {load_value}N")

            if warnings:
                print(f"\n警告信息:")
                for warning in warnings:
                    print(f"  - {warning}")

            # 8. 更新状态
            state["truss_params"] = filled_params
            state["parsed_input"] = {
                "parameters": parsed.parameters.dict(),
                "confidence": parsed.confidence,
                "missing_info": parsed.missing_info,
                "user_intent": parsed.user_intent
            }
            state["next_action"] = "validate_parameters"  # 下一步：参数合理性验证

            # 添加日志
            logs = state.get("logs", [])
            # 判断2D/3D并生成相应的日志
            from workflows.state import is_3d_truss
            if is_3d_truss(filled_params):
                span_x = filled_params.get('span_x', 0)
                span_y = filled_params.get('span_y', 0)
                logs.append(f"NLU解析完成: 跨度={span_x}x{span_y}mm (3D), 类型={filled_params['truss_type']}")
            else:
                logs.append(f"NLU解析完成: 跨度={filled_params.get('span', 0)}mm (2D), 类型={filled_params['truss_type']}")
            state["logs"] = logs

            print("\n[OK] NLU节点执行成功")
            print("下一步: 参数合理性验证")

        except ValueError as e:
            # 安全打印错误信息（处理特殊字符）
            error_msg = str(e)
            try:
                print(f"[ERROR] JSON 解析失败: {error_msg}")
            except UnicodeEncodeError:
                safe_error = error_msg.replace('²', '^2').replace('³', '^3')
                print(f"[ERROR] JSON 解析失败: {safe_error}")

            # 使用错误处理器记录
            nlu_error = NLUError(
                message=f"参数解析失败: {error_msg}",
                severity=ErrorSeverity.ERROR,
                recoverable=True,
                suggestions=["检查LLM输出格式", "验证JSON结构", "检查必需字段"],
                details={"llm_output": llm_output[:500], "parse_error": error_msg}
            )
            global_error_handler.handle_error(nlu_error, "NLU - JSON Parse", state=state)

            state["error"] = f"参数解析失败: {error_msg}"
            state["next_action"] = "error"

    except Exception as e:
        print(f"[ERROR] NLU节点执行失败: {e}")

        # 使用全局错误处理器
        error_context = "NLU Node Execution"
        handled_result = global_error_handler.handle_error(e, error_context, state=state)

        # 确保状态对象存在
        if not isinstance(state, dict):
            state = {}

        state["error"] = f"NLU节点错误: {str(e)}"
        state["error_details"] = handled_result.get("error", {})
        state["next_action"] = "error"

        # 确保基本字段存在
        if "truss_params" not in state:
            state["truss_params"] = {}
        if "logs" not in state:
            state["logs"] = []

    # 最后的安全检查：确保next_action总是有值
    if "next_action" not in state or state["next_action"] is None:
        print("[WARNING] next_action未设置，强制设置为error")
        state["next_action"] = "error"

    return state


# 测试代码
if __name__ == "__main__":
    from workflows.state import create_initial_state

    print("="*70)
    print("NLU Node 测试")
    print("="*70)

    # 测试用例
    test_cases = [
        "设计一个跨度24米的厂房桁架，承受屋面荷载3kN/m^2",
        "20米跨度的仓库桁架",
        "桥梁桁架，30m跨度，100kN荷载"
    ]

    for i, test_input in enumerate(test_cases, 1):
        print(f"\n{'='*70}")
        print(f"测试用例 {i}: {test_input}")
        print('='*70)

        # 创建初始状态
        state = create_initial_state({})
        state["user_query"] = test_input

        # 执行 NLU 节点
        result_state = nlu_node(state)

        # 显示结果
        if result_state.get("error"):
            print(f"\n[ERROR] {result_state['error']}")
        else:
            print(f"\n[SUCCESS] 解析成功")
            params = result_state.get("truss_params", {})
            print(f"  跨度: {params.get('span')}mm")
            print(f"  高度: {params.get('height')}mm")
            print(f"  荷载: {params.get('vertical_load')}N")

        print("\n" + "="*70)

    print("\n[COMPLETE] 测试完成")
