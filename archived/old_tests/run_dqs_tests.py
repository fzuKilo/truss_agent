"""
DQS数据收集测试脚本
运行8个不同场景，收集DQS评分数据
"""

import json
import requests
import time
from pathlib import Path
from datetime import datetime

# API配置
API_URL = "http://localhost:8000/api/design/run"
OUTPUT_DIR = Path("C:/Users/86177/Desktop/3D Truss Agent3.0/truss_agent/dqs_test_results")
OUTPUT_DIR.mkdir(exist_ok=True)

# 加载测试场景
with open("dqs_test_scenarios.json", "r", encoding="utf-8") as f:
    test_config = json.load(f)

scenarios = test_config["scenarios"]

print("="*80)
print(f"  DQS数据收集测试")
print("="*80)
print(f"测试日期: {test_config['test_date']}")
print(f"测试目的: {test_config['purpose']}")
print(f"总场景数: {len(scenarios)}")
print("="*80)
print()

# 存储所有结果
all_results = []

for i, scenario in enumerate(scenarios, 1):
    print(f"[{i}/{len(scenarios)}] 测试场景: {scenario['name']}")
    print(f"  描述: {scenario['description']}")
    print(f"  查询: {scenario['query']}")
    print(f"  预期挑战: {scenario['expected_challenges']}")

    # 准备请求
    request_data = {
        "query": scenario["query"],
        "mode": scenario["mode"]
    }

    # 开始计时
    start_time = time.time()

    try:
        # 发送请求
        print(f"  [INFO] 发送请求到API...")
        response = requests.post(API_URL, json=request_data, timeout=600)
        elapsed_time = time.time() - start_time

        if response.status_code == 200:
            result = response.json()

            # 保存响应
            response_file = OUTPUT_DIR / f"scenario_{scenario['id']}_response.json"
            with open(response_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

            print(f"  [OK] 测试完成 (耗时: {elapsed_time:.1f}秒)")
            print(f"  [OK] 响应已保存: {response_file}")

            # 提取关键信息
            status = result.get("status", "unknown")
            message = result.get("message", "")

            print(f"  [STATUS] {status}: {message}")

            # 记录结果
            all_results.append({
                "scenario_id": scenario["id"],
                "scenario_name": scenario["name"],
                "status": status,
                "elapsed_time": elapsed_time,
                "response_file": str(response_file),
                "timestamp": datetime.now().isoformat()
            })

        else:
            print(f"  [ERROR] API请求失败: HTTP {response.status_code}")
            print(f"  [ERROR] {response.text}")
            all_results.append({
                "scenario_id": scenario["id"],
                "scenario_name": scenario["name"],
                "status": "error",
                "error": f"HTTP {response.status_code}",
                "elapsed_time": elapsed_time,
                "timestamp": datetime.now().isoformat()
            })

    except requests.exceptions.Timeout:
        elapsed_time = time.time() - start_time
        print(f"  [ERROR] 请求超时 (>600秒)")
        all_results.append({
            "scenario_id": scenario["id"],
            "scenario_name": scenario["name"],
            "status": "timeout",
            "elapsed_time": elapsed_time,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        elapsed_time = time.time() - start_time
        print(f"  [ERROR] 测试失败: {e}")
        all_results.append({
            "scenario_id": scenario["id"],
            "scenario_name": scenario["name"],
            "status": "error",
            "error": str(e),
            "elapsed_time": elapsed_time,
            "timestamp": datetime.now().isoformat()
        })

    print()

# 保存汇总结果
summary_file = OUTPUT_DIR / "test_summary.json"
with open(summary_file, "w", encoding="utf-8") as f:
    json.dump({
        "test_campaign": test_config["test_campaign"],
        "test_date": test_config["test_date"],
        "total_scenarios": len(scenarios),
        "results": all_results
    }, f, indent=2, ensure_ascii=False)

print("="*80)
print("  测试完成")
print("="*80)
print(f"总场景数: {len(scenarios)}")
print(f"成功: {sum(1 for r in all_results if r['status'] == 'success')}")
print(f"失败: {sum(1 for r in all_results if r['status'] != 'success')}")
print(f"汇总文件: {summary_file}")
print("="*80)
