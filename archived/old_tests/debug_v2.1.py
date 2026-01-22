"""
调试v2.1修复 - 检查决策逻辑

Author: Claude Code
Date: 2025-12-02
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))


def test_diagnosis_decision():
    """测试诊断节点的决策逻辑"""
    print("="*70)
    print("[DEBUG] 诊断节点决策逻辑测试")
    print("="*70)

    from agents.diagnosis_node import DiagnosisNode
    from workflows.state import create_initial_state
    from utils.code_validator import DesignQualityScorer

    # 创建诊断节点
    diag_node = DiagnosisNode()
    scorer = DesignQualityScorer()

    # 模拟场景1的分析结果
    state = create_initial_state()
    state["truss_params"] = {
        "truss_type": "simple",
        "span": 12000,
        "height": 1920,
        "segments": 4,  # 初始分段数
        "section": {"area": 2000, "outer_diameter": 60, "thickness": 5},
        "loads": {"vertical_load": -50000},
        "material": {"name": "steel"}
    }

    state["analysis_result"] = {
        "max_stress": 78.12,
        "max_displacement": 45.51,
        "stress_limit": 215,
        "displacement_limit": 48.0,
        "is_valid": True
    }

    state["iteration_count"] = 1
    state["max_iterations"] = 8

    print("\n[输入] 模拟分析结果:")
    print(f"  应力: 78.12 MPa / 215 MPa = 36.3%")
    print(f"  挠度: 45.51 mm / 48.0 mm = 94.8%")
    print(f"  分段数: 4")
    print(f"  DQS预期: ~70")

    # 执行诊断
    print("\n[执行] 运行诊断节点...")
    result_state = diag_node.diagnose(state)

    # 提取结果
    diagnosis = result_state.get("diagnosis_result", {})
    next_action = result_state.get("next_action", "")

    print("\n" + "="*70)
    print("[结果] 诊断决策")
    print("="*70)

    # DQS分数
    dqs = diagnosis.get("dqs", {})
    print(f"\nDQS评分:")
    print(f"  总分: {dqs.get('total_score', 0):.2f}/100")
    print(f"  等级: {dqs.get('grade', 'N/A')}")

    # 控制类型
    stress_ratio = diagnosis.get("stress_ratio", 0)
    disp_ratio = diagnosis.get("displacement_ratio", 0)
    control_type = diag_node._identify_control_type(stress_ratio, disp_ratio)

    print(f"\n结构控制类型:")
    print(f"  识别结果: {control_type}")
    print(f"  应力利用率: {stress_ratio:.1%}")
    print(f"  挠度利用率: {disp_ratio:.1%}")

    # 优化决策
    optimization_target = diagnosis.get("optimization_target", "")
    print(f"\n优化决策:")
    print(f"  下一步动作: {next_action}")
    print(f"  优化目标: {optimization_target}")

    if optimization_target == "increase_segments":
        suggested_segments = diagnosis.get("suggested_segments", 0)
        print(f"  [✓] 建议增加分段数: 4 -> {suggested_segments}")
        print(f"  [PASS] v2.1修复策略成功触发")
    elif optimization_target == "economy_priority":
        print(f"  [INFO] 触发经济性优先（减材）")
        print(f"  [WARNING] 应该是刚度控制型，为何触发减材？")
    else:
        print(f"  [FAIL] 未触发预期策略")

    # 检查触发条件
    print(f"\n[诊断] 经济性优先补丁触发条件:")
    print(f"  条件1: DQS > 65? {dqs.get('total_score', 0)} > 65 = {dqs.get('total_score', 0) > 65}")
    print(f"  条件2: 应力 < 40%? {stress_ratio:.1%} < 40% = {stress_ratio < 0.40}")
    print(f"  条件3: 继续优化? (需查看decision)")

    return result_state


if __name__ == "__main__":
    test_diagnosis_decision()
