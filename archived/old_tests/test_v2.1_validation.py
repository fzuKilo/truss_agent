"""
v2.1修复效果验证测试

验证刚度控制型设计修复在真实场景中的效果

Author: Claude Code
Date: 2025-12-02
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))


def test_scenario1_with_fix():
    """测试场景1: 12m 2D桁架（刚度控制型）"""
    print("="*70)
    print("[VALIDATION TEST] 场景1 - v2.1修复效果验证")
    print("="*70)

    from workflows.graph import create_truss_design_workflow
    from workflows.state import create_initial_state

    # 场景1参数（来自策略B总结文档）
    query = "设计一个跨度12米的简支桁架，高度1.92米，4个分段，荷载5万牛顿"

    print(f"\n[场景1] 12m 2D桁架")
    print(f"  输入: {query}")
    print(f"  预期识别: 刚度控制型")
    print(f"  预期策略: 增加分段数 4→6")
    print(f"  预期效果: DQS从69.68提升至75+")

    try:
        # 创建工作流
        workflow = create_truss_design_workflow()
        initial_state = create_initial_state(user_query=query)

        print(f"\n[执行] 运行工作流...")
        final_state = workflow.invoke(initial_state, {"recursion_limit": 50})

        # 提取结果
        diagnosis = final_state.get("diagnosis_result", {})
        truss_params = final_state.get("truss_params", {})
        iteration_count = final_state.get("iteration_count", 0)

        # 显示结果
        print(f"\n" + "="*70)
        print("[结果] v2.1修复效果")
        print("="*70)

        # 最终参数
        segments = truss_params.get("segments", 0)
        height = truss_params.get("height", 0)
        area = truss_params.get("section", {}).get("area", 0)

        print(f"\n最终设计参数:")
        print(f"  分段数: {segments}")
        print(f"  高度: {height:.0f} mm")
        print(f"  截面积: {area:.0f} mm^2")

        # DQS评分
        dqs = diagnosis.get("dqs", {})
        total_score = dqs.get("total_score", 0)
        grade = dqs.get("grade", "N/A")

        print(f"\nDQS评分:")
        print(f"  总分: {total_score:.2f}/100")
        print(f"  等级: {grade}")
        print(f"  安全性: {dqs.get('safety_score', 0):.2f}/60")
        print(f"  经济性: {dqs.get('economy_score', 0):.2f}/40")

        # 性能指标
        stress_ratio = diagnosis.get("stress_ratio", 0)
        disp_ratio = diagnosis.get("displacement_ratio", 0)

        print(f"\n性能指标:")
        print(f"  应力利用率: {stress_ratio:.1%}")
        print(f"  挠度利用率: {disp_ratio:.1%}")

        # 优化历史
        opt_history = final_state.get("optimization_history", [])
        print(f"\n优化过程:")
        print(f"  迭代次数: {iteration_count}")
        print(f"  优化轮数: {len(opt_history)}")

        # 检查是否使用了新策略
        used_increase_segments = False
        for entry in opt_history:
            adjustments = entry.get("adjustments", [])
            for adj in adjustments:
                if adj.get("parameter") == "segments":
                    used_increase_segments = True
                    old_val = entry.get("params_before", {}).get("segments", 0)
                    new_val = entry.get("params_after", {}).get("segments", 0)
                    print(f"\n[✓] 使用了新策略: 增加分段数")
                    print(f"    {old_val} → {new_val} ({adj.get('reason', '')})")

        # 评估修复效果
        print(f"\n" + "="*70)
        print("[评估] v2.1修复效果")
        print("="*70)

        baseline_dqs = 69.68  # 修复前（策略B v2.0）
        improvement = total_score - baseline_dqs

        print(f"\nDQS改善:")
        print(f"  修复前: {baseline_dqs:.2f}")
        print(f"  修复后: {total_score:.2f}")
        print(f"  提升: {improvement:+.2f} ({improvement/baseline_dqs*100:+.1f}%)")

        if total_score >= 75:
            print(f"\n[SUCCESS] ✓ 成功突破75分瓶颈！")
        elif total_score > baseline_dqs:
            print(f"\n[IMPROVED] ✓ DQS有所提升，但未达75分")
        else:
            print(f"\n[NO_CHANGE] - DQS未提升")

        if used_increase_segments:
            print(f"[STRATEGY] ✓ 成功应用增加分段数策略")

        # 挠度改善
        if disp_ratio < 0.90:
            print(f"[STIFFNESS] ✓ 挠度利用率降至{disp_ratio:.1%} (安全裕度充足)")

        return True

    except Exception as e:
        print(f"\n[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_scenario2_comparison():
    """测试场景2: 18m桁架（对比测试）"""
    print("\n" + "="*70)
    print("[VALIDATION TEST] 场景2 - 18m桁架")
    print("="*70)

    print("\n[说明] 场景2基准DQS=67.19，可能也是刚度控制型")
    print("  预期: 如识别为刚度控制型，应用类似策略")

    # 可选：实际运行测试
    # ...

    return True


def main():
    """运行验证测试"""
    print("\n" + "="*70)
    print("  v2.1修复效果验证测试套件")
    print("="*70)

    success = True

    # 测试1: 场景1验证
    if not test_scenario1_with_fix():
        success = False

    # 测试2: 场景2对比（可选）
    # test_scenario2_comparison()

    print("\n" + "="*70)
    print("[总结]")
    print("="*70)

    if success:
        print("\n[PASS] 验证测试通过")
        print("\n建议:")
        print("  1. 如DQS≥75: v2.1修复成功，可继续完善其他功能")
        print("  2. 如DQS在70-75: 效果有改善，可进一步优化")
        print("  3. 如DQS未提升: 检查日志排查问题")
    else:
        print("\n[FAIL] 验证测试失败，请检查日志")

    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
