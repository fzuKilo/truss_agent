"""
批量DQS测试脚本 - 验证策略B在多场景下的效果

测试场景1-3（大中型桁架），预期DQS 70-85分
"""
import json
import requests
import time
import sys
from pathlib import Path
from datetime import datetime

# Set UTF-8 encoding for output
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# API配置
API_URL = "http://localhost:8000/api/design/run"
OUTPUT_DIR = Path("dqs_test_results")
OUTPUT_DIR.mkdir(exist_ok=True)

# 加载场景配置
with open("dqs_test_scenarios.json", "r", encoding="utf-8") as f:
    test_config = json.load(f)

# 选择要测试的场景（场景1-3）
test_scenarios = [0, 1, 2]  # 场景1, 2, 3 (0-indexed)

results_summary = []

print("="*70)
print("批量DQS测试 - 策略B验证")
print("="*70)
print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"测试场景: 场景1-3（大中型桁架）")
print("="*70)
print()

for idx in test_scenarios:
    scenario = test_config["scenarios"][idx]

    print(f"\n{'='*70}")
    print(f"[场景{idx+1}] {scenario['name']}")
    print(f"{'='*70}")
    print(f"描述: {scenario['description']}")
    print(f"查询: {scenario['query']}")
    print()

    # 准备请求
    request_data = {
        "query": scenario["query"],
        "mode": scenario["mode"]
    }

    # 开始测试
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 发送API请求...")
    start_time = time.time()

    try:
        response = requests.post(API_URL, json=request_data, timeout=600)
        elapsed_time = time.time() - start_time

        print(f"[OK] 完成 (耗时: {elapsed_time:.1f}秒)")

        if response.status_code == 200:
            result = response.json()

            # 保存响应
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            response_file = OUTPUT_DIR / f"scenario_{idx+1}_strategy_b_{timestamp}.json"
            with open(response_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

            # ===== 修复：从统一的 analysis_result 结构中提取DQS和性能指标 =====
            analysis_result = result.get("analysis_result", {})

            # 提取DQS分数
            dqs = analysis_result.get("dqs_score", {})
            total_score = dqs.get("total_score", 0)
            grade = dqs.get("grade", "N/A")
            safety = dqs.get("safety_score", 0)
            economy = dqs.get("economy_score", 0)

            # 提取性能指标
            analysis = analysis_result.get("analysis_results", {})
            max_stress = analysis.get("max_stress", 0)
            allowed_stress = analysis.get("allowed_stress", 215)
            stress_ratio = analysis.get("stress_ratio", 0) * 100  # 直接使用比率

            max_disp = abs(analysis.get("max_displacement", 0))
            allowed_disp = analysis.get("allowed_displacement", 48)
            disp_ratio = analysis.get("displacement_ratio", 0) * 100  # 直接使用比率

            iterations = result.get("iteration_count", 0)

            # 记录结果
            summary = {
                "scenario_id": scenario["id"],
                "scenario_name": scenario["name"],
                "dqs_total": total_score,
                "grade": grade,
                "safety_score": safety,
                "economy_score": economy,
                "stress_ratio": stress_ratio,
                "disp_ratio": disp_ratio,
                "iterations": iterations,
                "elapsed_time": elapsed_time
            }
            results_summary.append(summary)

            # 打印结果
            print(f"\n[结果]")
            print(f"  DQS总分: {total_score:.2f}/100 ({grade})")
            print(f"  - 安全性: {safety:.2f}/60")
            print(f"  - 经济性: {economy:.2f}/40")
            print(f"  应力利用率: {stress_ratio:.1f}%")
            print(f"  挠度利用率: {disp_ratio:.1f}%")
            print(f"  迭代次数: {iterations}")

            # 评估
            if total_score >= 85:
                print(f"  ✓✓✓ 优秀设计 (A级)")
            elif total_score >= 75:
                print(f"  ✓✓ 良好设计 (B级)")
            elif total_score >= 60:
                print(f"  ✓ 基本合格 (C级)")
            else:
                print(f"  ✗ 质量不足 (D级)")
        else:
            print(f"[ERROR] HTTP {response.status_code}: {response.text}")
            results_summary.append({
                "scenario_id": scenario["id"],
                "scenario_name": scenario["name"],
                "error": f"HTTP {response.status_code}"
            })

    except requests.exceptions.Timeout:
        print(f"[ERROR] 请求超时")
        results_summary.append({
            "scenario_id": scenario["id"],
            "scenario_name": scenario["name"],
            "error": "Timeout"
        })
    except Exception as e:
        print(f"[ERROR] 测试失败: {e}")
        results_summary.append({
            "scenario_id": scenario["id"],
            "scenario_name": scenario["name"],
            "error": str(e)
        })

# 生成汇总报告
print(f"\n{'='*70}")
print("测试汇总")
print(f"{'='*70}")
print()

print("| 场景 | DQS总分 | 等级 | 安全性 | 经济性 | 迭代次数 |")
print("|------|---------|------|--------|--------|----------|")

for summary in results_summary:
    if "error" in summary:
        print(f"| {summary['scenario_name'][:12]} | ERROR | - | - | - | - |")
    else:
        print(f"| {summary['scenario_name'][:12]} | {summary['dqs_total']:.2f} | {summary['grade']} | "
              f"{summary['safety_score']:.2f} | {summary['economy_score']:.2f} | {summary['iterations']} |")

print()
print(f"{'='*70}")

# 计算统计
successful = [s for s in results_summary if "error" not in s]
if successful:
    avg_dqs = sum(s["dqs_total"] for s in successful) / len(successful)
    max_dqs = max(s["dqs_total"] for s in successful)
    min_dqs = min(s["dqs_total"] for s in successful)

    print(f"统计数据:")
    print(f"  成功测试: {len(successful)}/{len(results_summary)}")
    print(f"  平均DQS: {avg_dqs:.2f}")
    print(f"  最高DQS: {max_dqs:.2f}")
    print(f"  最低DQS: {min_dqs:.2f}")

    # 等级分布
    grades = {}
    for s in successful:
        grade = s["grade"]
        grades[grade] = grades.get(grade, 0) + 1

    print(f"  等级分布:")
    for grade in ["A", "B", "C", "D"]:
        count = grades.get(grade, 0)
        if count > 0:
            print(f"    {grade}级: {count}个")

print(f"{'='*70}")
print("测试完成！")
print(f"{'='*70}")
