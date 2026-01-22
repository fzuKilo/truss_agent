"""
DQS测试结果分析脚本
从所有测试场景中提取DQS数据并生成分析报告
"""

import json
import glob
from pathlib import Path
from collections import defaultdict
from datetime import datetime

# 配置
RESULTS_DIR = Path("C:/Users/86177/Desktop/3D Truss Agent3.0/truss_agent/dqs_test_results")
SCENARIOS_FILE = Path("C:/Users/86177/Desktop/3D Truss Agent3.0/truss_agent/dqs_test_scenarios.json")

print("="*80)
print("  DQS测试结果分析")
print("="*80)
print()

# 加载场景配置
with open(SCENARIOS_FILE, "r", encoding="utf-8") as f:
    scenarios_config = json.load(f)

scenarios_by_id = {s["id"]: s for s in scenarios_config["scenarios"]}

# 查找所有响应文件
response_files = list(RESULTS_DIR.glob("scenario_*_response.json"))
print(f"找到 {len(response_files)} 个测试结果文件")
print()

# 收集所有DQS数据
all_dqs_data = []
failed_scenarios = []

for response_file in sorted(response_files):
    # 从文件名提取场景ID
    filename = response_file.stem  # scenario_scenario_1_response
    parts = filename.split("_")
    scenario_id = "_".join(parts[1:-1])  # scenario_1

    scenario_info = scenarios_by_id.get(scenario_id, {})
    scenario_name = scenario_info.get("name", scenario_id)

    print(f"[分析] {scenario_name} ({scenario_id})")

    try:
        with open(response_file, "r", encoding="utf-8") as f:
            response = json.load(f)

        status = response.get("status", "unknown")

        if status != "success":
            print(f"  [WARNING] 状态: {status}")
            failed_scenarios.append({
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "status": status,
                "error": response.get("error", "未知错误")
            })
            continue

        # 提取DQS数据 - 尝试从不同可能的位置
        dqs_scores = []

        # 方法1: 从analysis_result提取
        analysis = response.get("analysis_result", {})
        if "dqs_score" in analysis:
            dqs_scores.append(analysis["dqs_score"])

        # 方法2: 从truss_params提取
        params = response.get("truss_params", {})
        if "dqs_score" in params:
            dqs_scores.append(params["dqs_score"])

        # 方法3: 搜索整个response
        def find_dqs_recursive(obj, path=""):
            """递归搜索DQS数据"""
            if isinstance(obj, dict):
                if "total_score" in obj and ("safety_score" in obj or "economy_score" in obj):
                    return obj
                for key, value in obj.items():
                    result = find_dqs_recursive(value, f"{path}.{key}")
                    if result:
                        return result
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    result = find_dqs_recursive(item, f"{path}[{i}]")
                    if result:
                        return result
            return None

        dqs_data = find_dqs_recursive(response)

        if dqs_data:
            print(f"  [OK] DQS: {dqs_data.get('total_score', 0):.2f}/100")
            print(f"       安全性: {dqs_data.get('safety_score', 0):.2f}/60")
            print(f"       经济性: {dqs_data.get('economy_score', 0):.2f}/40")

            all_dqs_data.append({
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "scenario_description": scenario_info.get("description", ""),
                "dqs_total": dqs_data.get("total_score", 0),
                "dqs_safety": dqs_data.get("safety_score", 0),
                "dqs_economy": dqs_data.get("economy_score", 0),
                "dqs_grade": dqs_data.get("grade", ""),
                "stress_ratio": analysis.get("stress_ratio", 0) if analysis else 0,
                "displacement_ratio": analysis.get("displacement_ratio", 0) if analysis else 0
            })
        else:
            print(f"  [WARNING] 未找到DQS数据")
            failed_scenarios.append({
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "status": "no_dqs_data",
                "error": "响应中未找到DQS评分数据"
            })

    except Exception as e:
        print(f"  [ERROR] 分析失败: {e}")
        failed_scenarios.append({
            "scenario_id": scenario_id,
            "scenario_name": scenario_name,
            "status": "analysis_error",
            "error": str(e)
        })

    print()

print("="*80)
print("  数据汇总")
print("="*80)
print(f"总场景数: {len(scenarios_config['scenarios'])}")
print(f"成功分析: {len(all_dqs_data)}")
print(f"失败/缺失: {len(failed_scenarios)}")
print()

if all_dqs_data:
    # 统计分析
    dqs_scores = [d["dqs_total"] for d in all_dqs_data]
    safety_scores = [d["dqs_safety"] for d in all_dqs_data]
    economy_scores = [d["dqs_economy"] for d in all_dqs_data]

    print("="*80)
    print("  DQS评分统计")
    print("="*80)
    print(f"总分 (0-100):")
    print(f"  平均: {sum(dqs_scores)/len(dqs_scores):.2f}")
    print(f"  最高: {max(dqs_scores):.2f}")
    print(f"  最低: {min(dqs_scores):.2f}")
    print()
    print(f"安全性评分 (0-60):")
    print(f"  平均: {sum(safety_scores)/len(safety_scores):.2f}")
    print(f"  最高: {max(safety_scores):.2f}")
    print(f"  最低: {min(safety_scores):.2f}")
    print()
    print(f"经济性评分 (0-40):")
    print(f"  平均: {sum(economy_scores)/len(economy_scores):.2f}")
    print(f"  最高: {max(economy_scores):.2f}")
    print(f"  最低: {min(economy_scores):.2f}")
    print()

    # 按场景类型分组
    by_type = defaultdict(list)
    for d in all_dqs_data:
        scenario_type = "3D网架" if "3D" in d["scenario_name"] or "网架" in d["scenario_name"] else "2D桁架"
        by_type[scenario_type].append(d["dqs_total"])

    print("="*80)
    print("  按桁架类型分组")
    print("="*80)
    for truss_type, scores in by_type.items():
        if scores:
            print(f"{truss_type}:")
            print(f"  平均DQS: {sum(scores)/len(scores):.2f}")
            print(f"  样本数: {len(scores)}")
            print()

    # 生成详细报告
    report = {
        "test_campaign": scenarios_config["test_campaign"],
        "test_date": scenarios_config["test_date"],
        "analysis_date": datetime.now().isoformat(),
        "summary": {
            "total_scenarios": len(scenarios_config["scenarios"]),
            "successful": len(all_dqs_data),
            "failed": len(failed_scenarios)
        },
        "statistics": {
            "dqs_total": {
                "mean": sum(dqs_scores)/len(dqs_scores),
                "max": max(dqs_scores),
                "min": min(dqs_scores),
                "samples": len(dqs_scores)
            },
            "dqs_safety": {
                "mean": sum(safety_scores)/len(safety_scores),
                "max": max(safety_scores),
                "min": min(safety_scores)
            },
            "dqs_economy": {
                "mean": sum(economy_scores)/len(economy_scores),
                "max": max(economy_scores),
                "min": min(economy_scores)
            },
            "by_type": {
                truss_type: {
                    "mean_dqs": sum(scores)/len(scores),
                    "count": len(scores)
                }
                for truss_type, scores in by_type.items()
            }
        },
        "detailed_results": all_dqs_data,
        "failed_scenarios": failed_scenarios
    }

    # 保存报告
    report_file = RESULTS_DIR / "dqs_analysis_report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("="*80)
    print("  报告已生成")
    print("="*80)
    print(f"详细报告: {report_file}")
    print("="*80)

else:
    print("[WARNING] 没有成功的DQS数据可供分析")
