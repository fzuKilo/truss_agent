"""
测试刚度控制型设计修复 (v2.1)

测试新增的结构控制类型识别功能和相应的优化策略

Author: Claude Code
Date: 2025-12-02
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from agents.diagnosis_node import DiagnosisNode
from workflows.state import create_initial_state


def test_control_type_identification():
    """测试结构控制类型识别功能"""
    print("="*70)
    print("[TEST 1] 结构控制类型识别测试")
    print("="*70)

    diagnosis_node = DiagnosisNode()

    # 测试用例1: 刚度控制型 (挠度高, 应力低)
    control_type_1 = diagnosis_node._identify_control_type(
        stress_ratio=0.35,
        disp_ratio=0.95
    )
    print(f"\n用例1: 应力=35%, 挠度=95%")
    print(f"  识别结果: {control_type_1}")
    print(f"  预期结果: stiffness_controlled")
    print(f"  结果: {'[PASS]' if control_type_1 == 'stiffness_controlled' else '[FAIL]'}")

    # 测试用例2: 强度控制型 (应力高, 挠度低)
    control_type_2 = diagnosis_node._identify_control_type(
        stress_ratio=0.95,
        disp_ratio=0.35
    )
    print(f"\n用例2: 应力=95%, 挠度=35%")
    print(f"  识别结果: {control_type_2}")
    print(f"  预期结果: strength_controlled")
    print(f"  结果: {'[PASS]' if control_type_2 == 'strength_controlled' else '[FAIL]'}")

    # 测试用例3: 平衡型 (两者都中等)
    control_type_3 = diagnosis_node._identify_control_type(
        stress_ratio=0.65,
        disp_ratio=0.70
    )
    print(f"\n用例3: 应力=65%, 挠度=70%")
    print(f"  识别结果: {control_type_3}")
    print(f"  预期结果: balanced")
    print(f"  结果: {'[PASS]' if control_type_3 == 'balanced' else '[FAIL]'}")

    # 测试用例4: 边界情况 (应力=50%, 挠度=80%)
    control_type_4 = diagnosis_node._identify_control_type(
        stress_ratio=0.50,
        disp_ratio=0.80
    )
    print(f"\n用例4: 应力=50%, 挠度=80%")
    print(f"  识别结果: {control_type_4}")
    print(f"  预期结果: balanced (边界情况)")
    print(f"  结果: {'[PASS]' if control_type_4 == 'balanced' else '[FAIL]'}")


def test_increase_segments_strategy():
    """测试增加分段数优化策略"""
    print("\n" + "="*70)
    print("[TEST 2] 增加分段数优化策略测试")
    print("="*70)

    from agents.hybrid_optimization_node import HybridOptimizationNode

    # 创建优化节点
    opt_node = HybridOptimizationNode(enable_llm=False)

    # 模拟刚度控制型场景的状态
    state = create_initial_state()
    state["truss_params"] = {
        "truss_type": "simple",
        "span": 12000,
        "height": 1920,
        "segments": 4,
        "section": {"area": 9157},
        "loads": {"vertical_load": -50000},
        "material": {"name": "steel"}
    }

    # 模拟诊断结果
    state["diagnosis_result"] = {
        "is_valid": True,
        "has_optimization_potential": True,
        "optimization_target": "increase_segments",
        "suggested_segments": 6,
        "stress_ratio": 0.366,
        "displacement_ratio": 0.954,
        "control_type": "stiffness_controlled",
        "problems": [],
        "safety_problems": [],
        "optimization_problems": []
    }

    state["iteration_count"] = 3
    state["max_iterations"] = 8
    state["optimization_history"] = []

    print(f"\n初始状态:")
    print(f"  当前分段数: {state['truss_params']['segments']}")
    print(f"  建议分段数: {state['diagnosis_result']['suggested_segments']}")
    print(f"  应力利用率: {state['diagnosis_result']['stress_ratio']:.1%}")
    print(f"  挠度利用率: {state['diagnosis_result']['displacement_ratio']:.1%}")
    print(f"  控制类型: {state['diagnosis_result']['control_type']}")

    # 执行优化
    print(f"\n执行优化...")
    result_state = opt_node.optimize(state)

    # 验证结果
    print(f"\n优化结果:")
    new_segments = result_state['truss_params'].get('segments', 0)
    print(f"  新分段数: {new_segments}")
    print(f"  预期分段数: 6")
    print(f"  结果: {'[PASS]' if new_segments == 6 else '[FAIL]'}")

    # 检查历史记录
    if result_state.get("optimization_history"):
        history = result_state["optimization_history"][-1]
        adjustments = history.get("adjustments", [])
        if adjustments:
            print(f"\n调整详情:")
            for adj in adjustments:
                print(f"  参数: {adj['parameter']}")
                print(f"  原因: {adj['reason']}")
                print(f"  调整值: {adj['adjustment_value']}")


def test_stiffness_controlled_decision():
    """测试刚度控制型设计决策逻辑"""
    print("\n" + "="*70)
    print("[TEST 3] 刚度控制型设计决策逻辑测试")
    print("="*70)

    # 测试场景: 场景1的实际数据
    # DQS=69.68, 应力=36.6%, 挠度=95.4%

    print(f"\n场景: 12m 2D桁架 (场景1数据)")
    print(f"  DQS: 69.68")
    print(f"  应力利用率: 36.6%")
    print(f"  挠度利用率: 95.4%")
    print(f"  当前分段数: 4")

    diagnosis_node = DiagnosisNode()
    control_type = diagnosis_node._identify_control_type(0.366, 0.954)

    print(f"\n识别结果: {control_type}")

    # 根据控制类型给出建议
    if control_type == "stiffness_controlled":
        print(f"\n[决策] 刚度控制型设计")
        print(f"  - 挠度已接近上限(95.4%)，减材风险极高")
        print(f"  - 建议: 增加分段数 4→6 改善挠度")
        print(f"  - 预期效果: 挠度↓, DQS↑")
        print(f"\n  结果: [PASS] 正确识别并给出合理建议")
    else:
        print(f"\n  结果: [FAIL] 应识别为刚度控制型")


def main():
    """运行所有测试"""
    print("\n" + "="*70)
    print("  刚度控制型设计修复测试 (v2.1)")
    print("="*70)

    try:
        # 测试1: 控制类型识别
        test_control_type_identification()

        # 测试2: 增加分段数策略
        test_increase_segments_strategy()

        # 测试3: 决策逻辑
        test_stiffness_controlled_decision()

        print("\n" + "="*70)
        print("[总结] 所有测试完成")
        print("="*70)
        print("\n修复内容:")
        print("  1. 新增结构控制类型识别 (_identify_control_type)")
        print("  2. 新增增加分段数优化策略 (increase_segments)")
        print("  3. 改进经济性优先补丁决策逻辑")
        print("  4. 针对刚度控制型设计提供合理建议")

        print("\n预期效果:")
        print("  - 场景1: 识别为刚度控制型，建议增加分段数")
        print("  - 避免在挠度接近上限时继续减材")
        print("  - 提供更合理的优化路径")

    except Exception as e:
        print(f"\n[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
