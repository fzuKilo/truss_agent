"""
快速测试 - 验证iteration_count字段
"""
import json
import requests
from datetime import datetime

API_URL = "http://localhost:8000/api/design/run"

# 测试场景1（12m 2D桁架）
request_data = {
    "query": "设计一个12米跨的2D桁架，高度1500mm，荷载4000N每平方米，材料Q235",
    "mode": "nlu"
}

print("="*70)
print("iteration_count字段验证测试")
print("="*70)
print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"查询: {request_data['query']}")
print()

print("[INFO] 发送API请求...")
start_time = datetime.now()

try:
    response = requests.post(API_URL, json=request_data, timeout=600)
    elapsed = (datetime.now() - start_time).total_seconds()

    print(f"[OK] 完成 (耗时: {elapsed:.1f}秒)")
    print()

    if response.status_code == 200:
        result = response.json()

        # 提取关键字段
        iteration_count = result.get("iteration_count")
        analysis_result = result.get("analysis_result", {})
        dqs_score = analysis_result.get("dqs_score", {})

        print("="*70)
        print("测试结果")
        print("="*70)
        print(f"✓ iteration_count字段存在: {'是' if iteration_count is not None else '否'}")
        print(f"  值: {iteration_count}")
        print()
        print(f"DQS总分: {dqs_score.get('total_score', 0):.2f}")
        print(f"  - 安全性: {dqs_score.get('safety_score', 0):.2f}/60")
        print(f"  - 经济性: {dqs_score.get('economy_score', 0):.2f}/40")
        print(f"  - 等级: {dqs_score.get('grade', 'N/A')}")
        print()

        # 保存完整响应
        output_file = f"test_iteration_count_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"[OK] 完整结果已保存到: {output_file}")
        print("="*70)

        if iteration_count is not None and iteration_count > 0:
            print("✓✓✓ 测试通过！iteration_count字段正确返回")
        else:
            print("✗✗✗ 测试失败！iteration_count字段缺失或为0")

    else:
        print(f"[ERROR] HTTP {response.status_code}: {response.text}")

except Exception as e:
    print(f"[ERROR] 测试失败: {e}")
    import traceback
    traceback.print_exc()
