"""
Interactive Dialog Node - 智能参数询问节点
Phase 4B.1: 对话式交互增强

功能:
1. 检测缺失或低置信度参数
2. 智能询问用户补充信息
3. 多轮对话支持
4. 参数确认机制
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.state import TrussDesignState


class InteractiveDialogManager:
    """
    交互式对话管理器

    负责管理多轮对话流程,智能询问缺失参数
    """

    def __init__(self):
        """初始化对话管理器"""
        self.required_params = {
            "truss_type": "桁架类型 (plane/space/simple)",
            "span": "跨度 (单位: mm)",
            "height": "高度 (单位: mm, 可选, 默认为跨度的1/4)",
            "segments": "节间数 (可选, 默认根据跨度计算)",
            "vertical_load": "竖向荷载 (单位: N, 或提供荷载面积+荷载标准值)",
            "material": "材料类型 (默认: steel Q235)"
        }

        self.confidence_threshold = 0.7  # 低于此阈值需要确认

    def check_missing_params(self, parsed_input: Dict[str, Any]) -> List[str]:
        """
        检查缺失的必需参数

        Args:
            parsed_input: NLU解析结果

        Returns:
            缺失参数列表
        """
        params = parsed_input.get("parameters", {})
        confidence = parsed_input.get("confidence", 1.0)

        missing = []

        # 检查关键参数
        if not params.get("truss_type"):
            missing.append("truss_type")

        if not params.get("span") or params.get("span", 0) <= 0:
            missing.append("span")

        # 检查荷载
        if not params.get("vertical_load"):
            # 检查是否有备选计算方法
            if not (params.get("load_value") and params.get("load_area")):
                missing.append("vertical_load")

        return missing

    def check_low_confidence_params(
        self,
        parsed_input: Dict[str, Any]
    ) -> List[Tuple[str, Any, float]]:
        """
        检查低置信度参数

        Args:
            parsed_input: NLU解析结果

        Returns:
            低置信度参数列表 [(param_name, value, confidence), ...]
        """
        confidence = parsed_input.get("confidence", 1.0)
        params = parsed_input.get("parameters", {})

        low_confidence = []

        # 全局置信度低于阈值，需要确认所有参数
        if confidence < self.confidence_threshold:
            for key in ["truss_type", "span", "height"]:
                if key in params and params[key]:
                    low_confidence.append((key, params[key], confidence))

        return low_confidence

    def generate_question(
        self,
        param_name: str,
        current_value: Optional[Any] = None
    ) -> str:
        """
        生成询问问题

        Args:
            param_name: 参数名
            current_value: 当前值 (如果有)

        Returns:
            问题文本
        """
        param_desc = self.required_params.get(param_name, param_name)

        if current_value is None:
            # 缺失参数
            return f"请提供 {param_desc}:"
        else:
            # 低置信度，需要确认
            return f"我识别到 {param_desc} 为 '{current_value}'，请确认是否正确？(y/n 或输入正确值)"

    def generate_confirmation_message(
        self,
        parsed_input: Dict[str, Any]
    ) -> str:
        """
        生成参数确认消息

        Args:
            parsed_input: 解析结果

        Returns:
            确认消息
        """
        params = parsed_input.get("parameters", {})

        message = [
            "="*70,
            "参数确认",
            "="*70,
            ""
        ]

        # 基本参数
        message.append("[基本参数]")
        message.append(f"  桁架类型: {params.get('truss_type', 'N/A')}")
        message.append(f"  跨度: {params.get('span', 'N/A')} mm")

        if params.get('height'):
            message.append(f"  高度: {params.get('height')} mm")
        else:
            default_height = params.get('span', 0) / 4
            message.append(f"  高度: {default_height:.0f} mm (默认为跨度的1/4)")

        if params.get('segments'):
            message.append(f"  节间数: {params.get('segments')}")

        # 荷载参数
        message.append("")
        message.append("[荷载参数]")
        if params.get('vertical_load'):
            message.append(f"  竖向荷载: {params.get('vertical_load')} N")
        elif params.get('load_value') and params.get('load_area'):
            message.append(f"  荷载标准值: {params.get('load_value')} kN/m^2")
            message.append(f"  荷载面积: {params.get('load_area')} m^2")

        # 材料参数
        message.append("")
        message.append("[材料参数]")
        material = params.get('material', 'steel Q235')
        message.append(f"  材料: {material}")

        if params.get('section_area'):
            message.append(f"  截面面积: {params.get('section_area')} mm^2")

        message.append("")
        message.append("="*70)
        message.append("以上参数是否正确? (y/n)")
        message.append("="*70)

        return "\n".join(message)


def interactive_dialog_node(state: TrussDesignState) -> TrussDesignState:
    """
    交互式对话节点

    在NLU之后,CAD生成之前执行
    检查参数完整性,必要时询问用户

    Args:
        state: 当前工作流状态

    Returns:
        更新后的状态
    """
    print("\n" + "="*70)
    print("[Interactive Dialog] 智能参数询问")
    print("="*70)

    # 获取解析结果
    parsed_input = state.get("parsed_input")
    if not parsed_input:
        print("[WARNING] 未找到解析结果，跳过交互")
        state["next_action"] = "analyze"
        return state

    dialog_manager = InteractiveDialogManager()

    # 1. 检查缺失参数
    missing = dialog_manager.check_missing_params(parsed_input)
    if missing:
        print(f"\n[INFO] 发现 {len(missing)} 个缺失参数")
        for param in missing:
            print(f"  - {param}")

        # 在实际应用中,这里应该询问用户
        # 当前实现先标记状态
        state["needs_user_input"] = True
        state["missing_params"] = missing
        state["interaction_mode"] = "ask_missing"

    # 2. 检查低置信度参数
    low_conf = dialog_manager.check_low_confidence_params(parsed_input)
    if low_conf:
        print(f"\n[INFO] 发现 {len(low_conf)} 个低置信度参数")
        for param_name, value, conf in low_conf:
            print(f"  - {param_name}: {value} (置信度: {conf:.1%})")

        state["low_confidence_params"] = low_conf
        state["interaction_mode"] = "confirm_params"

    # 3. 如果没有问题，生成确认消息
    if not missing and not low_conf:
        print("\n[OK] 所有参数完整且置信度高")
        confirmation = dialog_manager.generate_confirmation_message(parsed_input)
        print(f"\n{confirmation}")

        state["confirmation_message"] = confirmation
        state["interaction_mode"] = "final_confirm"

    # 继续工作流
    state["next_action"] = "analyze"

    print("\n[OK] 交互检查完成")
    return state


# 辅助函数：处理用户响应
def process_user_response(
    state: TrussDesignState,
    user_response: str
) -> TrussDesignState:
    """
    处理用户响应

    Args:
        state: 当前状态
        user_response: 用户输入

    Returns:
        更新后的状态
    """
    interaction_mode = state.get("interaction_mode")

    if interaction_mode == "ask_missing":
        # 处理缺失参数的补充
        # TODO: 实现参数解析和更新逻辑
        pass

    elif interaction_mode == "confirm_params":
        # 处理低置信度参数确认
        # TODO: 实现确认逻辑
        pass

    elif interaction_mode == "final_confirm":
        # 处理最终确认
        if user_response.lower() in ["y", "yes", "是", "确认"]:
            print("[OK] 用户确认参数")
            state["user_confirmed"] = True
        else:
            print("[INFO] 用户否定，需要重新输入")
            state["user_confirmed"] = False
            state["next_action"] = "nlu"  # 回到NLU重新解析

    return state
