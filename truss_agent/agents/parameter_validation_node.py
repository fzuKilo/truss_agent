"""
参数合理性验证节点
检查用户输入的参数是否符合工程规范，如不合理则提供建议并请求用户确认
"""
import sys
from pathlib import Path
from typing import Dict, Any

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.state import TrussDesignState, is_3d_truss


def calculate_recommended_parameters(truss_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    根据工程规范计算推荐参数

    参考规范:
    - GB 50017-2017 钢结构设计标准
    - 高跨比推荐范围: 0.10-0.15 (实践经验)
    - 过低(<0.08): 刚度不足，挠度容易超限
    - 过高(>0.18): 不经济，材料浪费

    Args:
        truss_params: 桁架参数字典

    Returns:
        {
            "is_reasonable": True/False,
            "issues": [...],  # 问题列表
            "recommendations": {...},  # 推荐参数
            "severity": "warning/error"  # 严重程度
        }
    """
    issues = []
    recommendations = {}

    if is_3d_truss(truss_params):
        # ===== 3D桁架验证 =====
        span_x = truss_params.get('span_x', 0)
        span_y = truss_params.get('span_y', 0)
        height = truss_params.get('height', 0)

        # 计算高跨比（使用较大跨度）
        max_span = max(span_x, span_y)
        if height > 0 and max_span > 0:
            height_span_ratio = height / max_span
        else:
            height_span_ratio = 0

        print(f"[INFO] 3D桁架参数检查:")
        print(f"  跨度: {span_x/1000:.1f}m x {span_y/1000:.1f}m")
        print(f"  高度: {height/1000:.2f}m")
        print(f"  高跨比: {height_span_ratio:.3f}")

        # 检查高度是否合理
        if height_span_ratio < 0.08:
            # 严重偏低
            issues.append(f"高度过低：高跨比 {height_span_ratio:.3f} 小于推荐值 0.10")

            # 推荐使用0.12 (中等偏保守，安全性较好)
            recommended_height = int(max_span * 0.12)
            recommendations['height'] = {
                'current': height,
                'recommended': recommended_height,
                'min_reasonable': int(max_span * 0.10),
                'max_reasonable': int(max_span * 0.15),
                'reason': f'当前高跨比 {height_span_ratio:.3f} 过低，建议使用 0.12'
            }

        elif height_span_ratio > 0.18:
            # 过高，不经济
            issues.append(f"高度过高：高跨比 {height_span_ratio:.3f} 大于推荐值 0.15")

            # 推荐使用0.13 (略高于中位数，兼顾安全和经济)
            recommended_height = int(max_span * 0.13)
            recommendations['height'] = {
                'current': height,
                'recommended': recommended_height,
                'min_reasonable': int(max_span * 0.10),
                'max_reasonable': int(max_span * 0.15),
                'reason': f'当前高跨比 {height_span_ratio:.3f} 过高，不经济，建议使用 0.13'
            }

    else:
        # ===== 2D桁架验证 =====
        span = truss_params.get('span', 0)
        height = truss_params.get('height', 0)

        if height > 0 and span > 0:
            height_span_ratio = height / span
        else:
            height_span_ratio = 0

        print(f"[INFO] 2D桁架参数检查:")
        print(f"  跨度: {span/1000:.1f}m")
        print(f"  高度: {height/1000:.2f}m")
        print(f"  高跨比: {height_span_ratio:.3f}")

        # 检查高度是否合理
        if height_span_ratio < 0.08:
            issues.append(f"高度过低：高跨比 {height_span_ratio:.3f} 小于推荐值 0.10")

            recommended_height = int(span * 0.12)
            recommendations['height'] = {
                'current': height,
                'recommended': recommended_height,
                'min_reasonable': int(span * 0.10),
                'max_reasonable': int(span * 0.15),
                'reason': f'当前高跨比 {height_span_ratio:.3f} 过低，建议使用 0.12'
            }

        elif height_span_ratio > 0.18:
            issues.append(f"高度过高：高跨比 {height_span_ratio:.3f} 大于推荐值 0.15")

            recommended_height = int(span * 0.13)
            recommendations['height'] = {
                'current': height,
                'recommended': recommended_height,
                'min_reasonable': int(span * 0.10),
                'max_reasonable': int(span * 0.15),
                'reason': f'当前高跨比 {height_span_ratio:.3f} 过高，不经济，建议使用 0.13'
            }

    # 判断严重程度
    # 高跨比 < 0.07: 严重不合理（error）
    # 高跨比 0.07-0.08 或 > 0.18: 不太合理（warning）
    if height_span_ratio < 0.07:
        severity = "error"
    else:
        severity = "warning"

    return {
        "is_reasonable": len(issues) == 0,
        "issues": issues,
        "recommendations": recommendations,
        "severity": severity,
        "height_span_ratio": height_span_ratio
    }


def parameter_validation_node(state: TrussDesignState) -> TrussDesignState:
    """
    参数验证节点

    功能:
    1. 检查参数合理性（主要是高跨比）
    2. 如果不合理，标记需要用户确认
    3. 提供推荐参数和调整范围

    工作流:
    - 参数合理 → next_action = "analyze"
    - 参数不合理 → next_action = "request_user_confirmation"
                  → needs_user_input = True (暂停工作流)

    Args:
        state: 当前状态

    Returns:
        更新后的状态
    """
    print("\n" + "="*70)
    print("[Parameter Validation] 参数合理性验证")
    print("="*70)

    truss_params = state.get("truss_params", {})

    if not truss_params:
        print("[WARNING] 桁架参数为空，跳过验证")
        state["next_action"] = "analyze"
        return state

    # 计算推荐参数
    validation_result = calculate_recommended_parameters(truss_params)

    if validation_result["is_reasonable"]:
        print(f"[OK] 参数检查通过")
        print(f"  高跨比 {validation_result['height_span_ratio']:.3f} 在合理范围内 (0.10-0.15)")
        print("  直接进入Ansys分析")
        state["next_action"] = "analyze"

    else:
        # 参数不合理，需要用户确认
        severity = validation_result['severity']
        print(f"\n[{severity.upper()}] 参数不合理:")

        for issue in validation_result["issues"]:
            try:
                print(f"  [!] {issue}")
            except UnicodeEncodeError:
                print(f"  [!] {issue.encode('ascii', 'replace').decode('ascii')}")

        print("\n推荐调整:")
        for param_name, rec in validation_result.get("recommendations", {}).items():
            print(f"\n  {param_name}:")
            print(f"    当前值: {rec['current']}mm ({rec['current']/1000:.2f}m)")
            print(f"    建议值: {rec['recommended']}mm ({rec['recommended']/1000:.2f}m)")
            print(f"    合理范围: {rec['min_reasonable']}mm - {rec['max_reasonable']}mm")
            print(f"    原因: {rec['reason']}")

        # 保存验证结果到状态
        state["parameter_validation"] = validation_result

        # ⭐ 改进: 检测是否从API调用（多重检测机制）
        import sys
        import os

        is_interactive = False

        # 方法1: 检查环境变量 (最可靠)
        if os.environ.get("TRUSS_API_MODE") == "1":
            is_interactive = False
            print("[INFO] 检测到API模式 (环境变量 TRUSS_API_MODE=1)")
        # 方法2: 检查stdin (Windows可能不可靠)
        elif hasattr(sys.stdin, 'isatty'):
            is_interactive = sys.stdin.isatty()
            print(f"[INFO] stdin.isatty() = {is_interactive}")
        # 方法3: 默认非交互
        else:
            is_interactive = False
            print("[INFO] 无法检测stdin，默认非交互模式")

        # 直接在节点内部询问用户
        print("\n" + "="*70)
        print("是否采用建议值？")
        print("  1. 是，使用建议值（推荐）")
        print("  2. 否，继续使用我的参数")
        print("="*70)

        # 如果不是交互式环境（如从API调用），自动使用建议值
        if not is_interactive:
            print("\n[AUTO] 检测到非交互式环境，自动采用建议值")
            choice = "1"
        else:
            while True:
                try:
                    choice = input("\n请选择 (1/2): ").strip()
                    if choice in ["1", "2"]:
                        break
                    else:
                        print("无效输入，请输入 1 或 2")
                except (EOFError, KeyboardInterrupt):
                    print("\n[WARNING] 无法读取用户输入，默认使用建议值")
                    choice = "1"
                    break

        if choice == "1":
            # 应用建议值
            try:
                print("\n[OK] 用户选择：采用建议值")
            except UnicodeEncodeError:
                print("\n[OK] User chose to use recommended values")
            for param_name, rec in validation_result.get("recommendations", {}).items():
                old_value = rec['current']
                new_value = rec['recommended']
                state["truss_params"][param_name] = new_value
                try:
                    print(f"  {param_name}: {old_value}mm -> {new_value}mm")
                except UnicodeEncodeError:
                    print(f"  {param_name}: {old_value}mm -> {new_value}mm")

            print("\n[OK] 参数已更新，继续进入Ansys分析")
            state["next_action"] = "analyze"

        else:
            # 继续使用原参数
            try:
                print("\n[!] 用户选择：使用原参数")
            except UnicodeEncodeError:
                print("\n[!] User chose to keep original parameters")
            print("警告: 参数不合理可能导致优化失败或无法收敛")
            print("\n[OK] 保持原参数，继续进入Ansys分析")
            state["next_action"] = "analyze"

    return state


def apply_recommended_parameters(state: TrussDesignState) -> TrussDesignState:
    """
    应用推荐参数

    用户确认采用建议值后，调用此函数更新参数

    Args:
        state: 当前状态

    Returns:
        更新后的状态
    """
    validation = state.get("parameter_validation", {})
    recommendations = validation.get("recommendations", {})

    if not recommendations:
        print("[WARNING] 没有推荐参数可应用")
        return state

    print("\n[INFO] 应用推荐参数:")

    for param_name, rec in recommendations.items():
        old_value = rec['current']
        new_value = rec['recommended']

        # 更新参数
        state["truss_params"][param_name] = new_value

        try:
            print(f"  {param_name}: {old_value}mm -> {new_value}mm")
        except UnicodeEncodeError:
            print(f"  {param_name}: {old_value}mm -> {new_value}mm")

    print("[OK] 参数已更新")

    # 清除需要用户输入的标记
    state["needs_user_input"] = False
    state["next_action"] = "analyze"

    return state


# 测试代码
if __name__ == "__main__":
    print("="*70)
    print("参数验证节点测试")
    print("="*70)

    # 测试用例1: 高度过低的3D桁架
    print("\n" + "="*70)
    print("测试用例1: 24m x 12m 网架，高度1.6m (高跨比0.067)")
    print("="*70)

    test_state_1 = {
        "truss_params": {
            "truss_type": "space",
            "span_x": 24000,
            "span_y": 12000,
            "height": 1600,
            "segments_x": 8,
            "segments_y": 4
        }
    }

    result_1 = parameter_validation_node(test_state_1)
    print(f"\n结果: next_action = {result_1.get('next_action')}")
    print(f"需要用户输入: {result_1.get('needs_user_input', False)}")

    # 测试用例2: 合理的3D桁架
    print("\n" + "="*70)
    print("测试用例2: 24m x 12m 网架，高度3.0m (高跨比0.125)")
    print("="*70)

    test_state_2 = {
        "truss_params": {
            "truss_type": "space",
            "span_x": 24000,
            "span_y": 12000,
            "height": 3000,
            "segments_x": 8,
            "segments_y": 4
        }
    }

    result_2 = parameter_validation_node(test_state_2)
    print(f"\n结果: next_action = {result_2.get('next_action')}")
    print(f"需要用户输入: {result_2.get('needs_user_input', False)}")

    # 测试应用推荐参数
    if result_1.get("needs_user_input"):
        print("\n" + "="*70)
        print("测试: 应用推荐参数")
        print("="*70)

        updated_state = apply_recommended_parameters(result_1)
        print(f"\n更新后的高度: {updated_state['truss_params']['height']}mm")
        print(f"next_action: {updated_state.get('next_action')}")
        print(f"需要用户输入: {updated_state.get('needs_user_input', False)}")

    print("\n" + "="*70)
    print("测试完成")
    print("="*70)
