"""
实时监控验证测试进度

Author: Claude Code
Date: 2025-12-02
"""
import time
import sys
from pathlib import Path

def monitor_validation():
    """监控验证测试日志"""
    log_file = Path(__file__).parent / "validation_v2.1.2_output.txt"

    print("="*70)
    print("[MONITOR] 验证测试进度监控")
    print("="*70)
    print(f"\n日志文件: {log_file}")
    print("\n等待日志文件生成...")

    # 等待日志文件出现
    timeout = 30
    elapsed = 0
    while not log_file.exists() and elapsed < timeout:
        time.sleep(1)
        elapsed += 1

    if not log_file.exists():
        print(f"\n[ERROR] 日志文件未生成（超时{timeout}秒）")
        return

    print(f"\n[OK] 日志文件已生成，开始监控...\n")
    print("="*70)

    # 关键阶段标记
    stages = {
        "NLU": False,
        "Parameter Validation": False,
        "Ansys Analysis": False,
        "Diagnosis": False,
        "STIFFNESS_CONTROLLED": False,
        "PRIORITY-STRATEGY": False,
        "Optimization": False,
        "segments": None,
        "DQS": None,
        "CAD": False
    }

    try:
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            print("\n[实时日志]")
            print("-"*70)

            line_count = 0
            while True:
                line = f.readline()
                if not line:
                    time.sleep(0.5)
                    continue

                line_count += 1
                line_clean = line.strip()

                # 检测关键阶段
                if "[NLU Node]" in line:
                    if not stages["NLU"]:
                        print(f"\n[STAGE 1/6] NLU 自然语言理解")
                        stages["NLU"] = True

                elif "[Parameter Validation]" in line:
                    if not stages["Parameter Validation"]:
                        print(f"\n[STAGE 2/6] 参数验证")
                        stages["Parameter Validation"] = True

                elif "[Step 1]" in line and "Ansys" in line:
                    if not stages["Ansys Analysis"]:
                        print(f"\n[STAGE 3/6] Ansys 结构分析")
                        stages["Ansys Analysis"] = True

                elif "[DIAGNOSIS]" in line:
                    if not stages["Diagnosis"]:
                        print(f"\n[STAGE 4/6] 诊断节点")
                        stages["Diagnosis"] = True

                # 关键信息
                elif "STIFFNESS_CONTROLLED" in line or "刚度控制" in line:
                    if not stages["STIFFNESS_CONTROLLED"]:
                        print(f"\n[KEY] 识别为刚度控制型设计 ✓")
                        stages["STIFFNESS_CONTROLLED"] = True

                elif "PRIORITY-STRATEGY" in line or "强制触发" in line:
                    if not stages["PRIORITY-STRATEGY"]:
                        print(f"\n[KEY] v2.1.2优先策略触发 ✓")
                        stages["PRIORITY-STRATEGY"] = True
                        # 提取分段数信息
                        if "->" in line or "→" in line:
                            print(f"     {line_clean}")

                elif "[HYBRID OPTIMIZATION]" in line:
                    if not stages["Optimization"]:
                        print(f"\n[STAGE 5/6] 混合优化节点")
                        stages["Optimization"] = True

                elif "segments" in line.lower() and ("4" in line or "6" in line):
                    # 提取分段数
                    if "segments\": 4" in line or "segments: 4" in line:
                        if stages["segments"] is None:
                            print(f"  初始分段数: 4")
                            stages["segments"] = 4
                    elif "segments\": 6" in line or "segments: 6" in line or "-> 6" in line:
                        if stages["segments"] != 6:
                            print(f"  最终分段数: 6 ✓")
                            stages["segments"] = 6

                elif "DQS" in line and ("total" in line.lower() or "总分" in line):
                    # 提取DQS分数
                    import re
                    match = re.search(r'(\d+\.\d+)/100', line)
                    if match:
                        dqs = float(match.group(1))
                        if stages["DQS"] is None or abs(dqs - stages["DQS"]) > 1:
                            stages["DQS"] = dqs
                            grade = "A" if dqs >= 85 else "B" if dqs >= 75 else "C" if dqs >= 60 else "D"
                            status = "✓" if dqs >= 75 else "⚠" if dqs >= 70 else "✗"
                            print(f"  DQS评分: {dqs:.2f}/100 ({grade}级) {status}")

                elif "[Step 3]" in line and "CAD" in line:
                    if not stages["CAD"]:
                        print(f"\n[STAGE 6/6] CAD 图纸生成")
                        stages["CAD"] = True

                # 错误检测
                elif "ERROR" in line or "FAIL" in line:
                    print(f"\n[ERROR] {line_clean}")

                # 完成检测
                elif "PASS" in line and "Test" in line:
                    print(f"\n{'='*70}")
                    print(f"[COMPLETE] 测试完成")
                    print(f"{'='*70}")
                    break

                # 限制输出行数
                if line_count > 10000:
                    print(f"\n[INFO] 日志过长，停止监控（已读取{line_count}行）")
                    break

    except KeyboardInterrupt:
        print(f"\n\n[STOP] 监控已停止（用户中断）")
    except Exception as e:
        print(f"\n[ERROR] 监控失败: {e}")

    # 最终总结
    print(f"\n{'='*70}")
    print(f"[SUMMARY] 验证结果总结")
    print(f"{'='*70}")

    print(f"\n关键阶段完成情况:")
    print(f"  NLU: {'✓' if stages['NLU'] else '✗'}")
    print(f"  Ansys分析: {'✓' if stages['Ansys Analysis'] else '✗'}")
    print(f"  诊断: {'✓' if stages['Diagnosis'] else '✗'}")
    print(f"  刚度控制型识别: {'✓' if stages['STIFFNESS_CONTROLLED'] else '✗'}")
    print(f"  v2.1.2策略触发: {'✓' if stages['PRIORITY-STRATEGY'] else '✗'}")
    print(f"  优化: {'✓' if stages['Optimization'] else '✗'}")
    print(f"  CAD生成: {'✓' if stages['CAD'] else '✗'}")

    print(f"\n关键指标:")
    if stages['segments']:
        print(f"  分段数: {stages['segments']}")
        if stages['segments'] == 6:
            print(f"    ✓ 成功增加分段数（4→6）")
        elif stages['segments'] == 4:
            print(f"    ✗ 分段数未改变")
    else:
        print(f"  分段数: 未检测到")

    if stages['DQS']:
        print(f"  DQS: {stages['DQS']:.2f}/100")
        if stages['DQS'] >= 75:
            print(f"    ✓ 达到目标（≥75分）")
        elif stages['DQS'] >= 70:
            print(f"    ⚠ 接近目标（70-75分）")
        else:
            print(f"    ✗ 未达目标（<70分）")
    else:
        print(f"  DQS: 未检测到")

    print(f"\n完整日志: {log_file}")
    print(f"{'='*70}")


if __name__ == "__main__":
    monitor_validation()
