"""
P0优化测试 - 验证3D高跨比约束感知功能
测试场景：3D网架挠度超限 + 高跨比已达上限
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from agents.hybrid_optimization_node import HybridOptimizationNode

def test_p0_height_span_constraint_awareness():
    """
    测试P0优化：LLM是否能正确识别高跨比约束冲突

    场景：
    - 3D网架: 24m x 12m, 高度3600mm
    - 高跨比: 3600/24000 = 0.15 (已达上限)
    - 挠度超限250%
    - 预期：LLM应建议网格细化，而非增加高度
    """

    print("\n" + "="*70)
    print("[P0测试] 3D高跨比约束感知测试")
    print("="*70)

    # 模拟诊断结果
    diagnosis = {
        "is_valid": False,
        "problems": [
            {
                "type": "displacement_exceeded",
                "description": "挠度超限 250%",
                "excess_percentage": 250
            },
            {
                "type": "height_span_ratio_out_of_range",
                "description": "高跨比0.150已达上限",
                "actual_value": 0.15
            }
        ],
        "stress_ratio": 0.75,
        "displacement_ratio": 2.5  # 250%超限
    }

    # 模拟3D桁架参数（高跨比已达上限）
    current_params = {
        "truss_type": "grid",
        "span_x": 24000,
        "span_y": 12000,
        "height": 3600,  # 3600/24000 = 0.15 (上限)
        "segments_x": 8,
        "segments_y": 4,
        "grid_pattern": "orthogonal",
        "section": {"area": 2000},
        "material": {"name": "Q235"},
        "_current_displacement_ratio": 2.5  # 传递挠度利用率
    }

    # 创建优化节点
    optimizer = HybridOptimizationNode(enable_llm=True)

    # 构建Prompt
    prompt = optimizer._build_optimization_prompt(diagnosis, current_params)

    # 验证Prompt是否包含高跨比约束警告
    print("\n[Check 1] Prompt includes height-span constraint warning?")
    if "严重约束冲突警告" in prompt and "高跨比已达上限" in prompt:
        print("[PASS] Prompt contains 3D height-span constraint warning")
    else:
        print("[FAIL] Prompt missing constraint warning")
        return False

    # 验证Prompt是否禁止height调整
    print("\n[Check 2] Prompt forbids increasing height?")
    if "禁止建议增加height参数" in prompt:
        print("[PASS] Prompt explicitly forbids height adjustment")
    else:
        print("[FAIL] Prompt does not forbid height adjustment")
        return False

    # 验证Prompt是否推荐网格细化
    print("\n[Check 3] Prompt recommends grid refinement?")
    if "网格细化" in prompt and "segments_x" in prompt:
        print("[PASS] Prompt recommends grid refinement strategy")
    else:
        print("[FAIL] Prompt does not recommend grid refinement")
        return False

    # 模拟LLM错误建议（增加height）
    print("\n[Check 4] Validation can block wrong height suggestion?")
    wrong_adjustments = [
        {
            "parameter": "height",
            "current_value": 3600,
            "suggested_value": 4500,  # 4500/24000 = 0.1875 > 0.15
            "reason": "增加高度改善挠度",
            "confidence": 0.9
        }
    ]

    is_valid = optimizer._validate_llm_suggestion(wrong_adjustments, current_params)
    if not is_valid:
        print("[PASS] Validation successfully blocked wrong height suggestion")
    else:
        print("[FAIL] Validation failed to block wrong suggestion")
        return False

    # 模拟LLM正确建议（网格细化）
    print("\n[Check 5] Validation can approve correct grid refinement?")
    correct_adjustments = [
        {
            "parameter": "segments_x",
            "current_value": 8,
            "suggested_value": 12,
            "reason": "网格细化改善挠度",
            "confidence": 0.9
        },
        {
            "parameter": "segments_y",
            "current_value": 4,
            "suggested_value": 6,
            "reason": "配合X向细化",
            "confidence": 0.9
        }
    ]

    is_valid = optimizer._validate_llm_suggestion(correct_adjustments, current_params)
    if is_valid:
        print("[PASS] Validation approved correct grid refinement")
    else:
        print("[FAIL] Validation rejected correct suggestion")
        return False

    print("\n" + "="*70)
    print("[P0 Test Result] ALL TESTS PASSED!")
    print("="*70)
    print("\nKey improvements:")
    print("1. LLM Prompt now aware of 3D height-span constraints")
    print("2. Explicitly tells LLM to avoid height parameter")
    print("3. Recommends grid refinement as alternative")
    print("4. Validation can block constraint-violating suggestions")
    print("\nExpected effects:")
    print("- Solve 3D truss optimization deadlock")
    print("- Improve LLM optimization success rate")
    print("- Faster convergence with correct strategy")

    return True


def test_p0_2d_truss_no_impact():
    """
    测试P0优化对2D桁架无影响

    确保新增的3D约束检测不会影响2D桁架优化
    """

    print("\n" + "="*70)
    print("[P0测试] 2D桁架不受影响测试")
    print("="*70)

    # 模拟2D桁架诊断
    diagnosis = {
        "is_valid": False,
        "problems": [
            {"type": "displacement_exceeded", "excess_percentage": 150}
        ],
        "stress_ratio": 0.8,
        "displacement_ratio": 1.5
    }

    # 2D桁架参数
    current_params = {
        "truss_type": "plane",
        "span": 12000,
        "height": 2400,
        "segments": 8,
        "section": {"area": 2000},
        "_current_displacement_ratio": 1.5
    }

    optimizer = HybridOptimizationNode(enable_llm=True)
    prompt = optimizer._build_optimization_prompt(diagnosis, current_params)

    # 验证2D桁架不会触发3D约束警告
    print("\n[Check] 2D truss Prompt does not include 3D warnings?")
    # 检查是否包含3D特有的警告
    has_3d_warning = ("严重约束冲突警告" in prompt and "3D桁架高跨比已达上限" in prompt)
    if not has_3d_warning:
        print("[PASS] 2D truss not affected by 3D constraints")
    else:
        print("[FAIL] 2D truss wrongly flagged")
        print(f"[DEBUG] truss_type: {current_params.get('truss_type')}")
        print(f"[DEBUG] has span_y: {current_params.get('span_y')}")
        return False

    # 验证2D桁架仍可建议增加height
    adjustments = [
        {
            "parameter": "height",
            "current_value": 2400,
            "suggested_value": 3000,
            "reason": "增加高度改善挠度",
            "confidence": 0.9
        }
    ]

    is_valid = optimizer._validate_llm_suggestion(adjustments, current_params)
    if is_valid:
        print("[PASS] 2D truss can suggest height increase")
    else:
        print("[FAIL] 2D height suggestion wrongly blocked")
        return False

    print("\n[P0 Test Result] 2D truss not affected!")
    return True


if __name__ == "__main__":
    print("\n" + "="*70)
    print("P0优化增强测试套件")
    print("测试目标：验证3D高跨比约束感知功能")
    print("="*70)

    # 运行测试
    test1_passed = test_p0_height_span_constraint_awareness()
    test2_passed = test_p0_2d_truss_no_impact()

    # 总结
    print("\n" + "="*70)
    print("Test Summary")
    print("="*70)
    print(f"Test 1 (3D Constraint Awareness): {'PASS' if test1_passed else 'FAIL'}")
    print(f"Test 2 (2D Not Affected): {'PASS' if test2_passed else 'FAIL'}")

    if test1_passed and test2_passed:
        print("\nP0 Optimization Implementation Successful!")
        print("\nNext Steps:")
        print("1. Test on real 3D truss scenarios")
        print("2. Monitor LLM optimization success rate")
        print("3. Confirm deadlock issue is resolved")
        print("\nReady to implement P1/P2 if needed!")
    else:
        print("\nSome tests failed, please check code")
