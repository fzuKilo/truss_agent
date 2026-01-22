"""
场景4重测脚本 - 验证荷载单位修复效果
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

# 加载场景4配置
with open("dqs_test_scenarios.json", "r", encoding="utf-8") as f:
    test_config = json.load(f)

# 获取场景4 (index 3)
scenario = test_config["scenarios"][3]

print("="*70)
print("场景4重测 - 验证荷载单位修复")
print("="*70)
print(f"日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"场景ID: {scenario['id']}")
print(f"场景名称: {scenario['name']}")
print(f"描述: {scenario['description']}")
print(f"查询: {scenario['query']}")
print()
print("预期修复效果:")
print("  - 荷载: 432,000 N (修复前: 432,000,000 N)")
print("  - 面荷载: 3 kN/m² (修复前: 3000 kN/m²)")
print("  - DQS得分: 45-55 (修复前: 24.00)")
print("="*70)
print()

# 准备请求
request_data = {
    "query": scenario["query"],
    "mode": scenario["mode"]
}

# 开始测试
print("[1/3] 发送API请求...")
start_time = time.time()

try:
    response = requests.post(API_URL, json=request_data, timeout=600)
    elapsed_time = time.time() - start_time

    print(f"[OK] 请求完成 (耗时: {elapsed_time:.1f}秒)")
    print()

    if response.status_code == 200:
        result = response.json()

        # 保存响应
        response_file = OUTPUT_DIR / f"scenario_4_retest_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(response_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"[2/3] 响应已保存: {response_file}")
        print()

        # 分析结果
        print("[3/3] 分析测试结果...")
        print("="*70)

        status = result.get("status", "unknown")
        message = result.get("message", "")

        print(f"状态: {status}")
        print(f"消息: {message}")
        print()

        # 提取关键参数
        if "truss_params" in result:
            params = result["truss_params"]
            loads = params.get("loads", {})
            vertical_load = loads.get("vertical_load", 0)

            print("[参数验证]")
            print(f"  span_x: {params.get('span_x')} mm")
            print(f"  span_y: {params.get('span_y')} mm")
            print(f"  height: {params.get('height')} mm")
            print(f"  vertical_load: {vertical_load} N")

            # 计算面荷载
            span_x_m = params.get('span_x', 0) / 1000
            span_y_m = params.get('span_y', 0) / 1000
            if span_x_m and span_y_m:
                area = span_x_m * span_y_m
                surface_load = (vertical_load / 1000) / area
                print(f"  计算面荷载: {surface_load:.1f} kN/m²")
                print()

                # 验证修复
                if 432000 <= vertical_load <= 432000:
                    print("  ✓ 荷载正确: {:.0f} N (预期: 432,000 N)".format(vertical_load))
                elif vertical_load > 1000000:
                    print("  ✗ 荷载错误: {:.0f} N (仍然是1000x错误)".format(vertical_load))

                if 2.5 <= surface_load <= 3.5:
                    print("  ✓ 面荷载正确: {:.1f} kN/m² (预期: 3 kN/m²)".format(surface_load))
                else:
                    print("  ✗ 面荷载错误: {:.1f} kN/m²".format(surface_load))
            print()

        # 提取DQS评分
        if "dqs_score" in result:
            dqs = result["dqs_score"]
            total = dqs.get("total_score", 0)
            safety = dqs.get("safety_score", 0)
            economy = dqs.get("economy_score", 0)

            print("[DQS评分]")
            print(f"  总分: {total:.2f}/100")
            print(f"  安全性: {safety:.2f}/60")
            print(f"  经济性: {economy:.2f}/40")
            print()

            # 评估修复效果
            if total >= 45:
                print(f"  ✓ 修复成功: DQS从24提升至{total:.2f} (+{(total-24)/24*100:.1f}%)")
            elif 35 <= total < 45:
                print(f"  △ 部分改进: DQS从24提升至{total:.2f}，但未达预期45-55")
            else:
                print(f"  ✗ 修复未生效: DQS仍为{total:.2f} (预期45-55)")

        # 提取性能指标
        if "analysis_results" in result:
            analysis = result["analysis_results"]

            print()
            print("[性能指标]")

            if "max_stress" in analysis:
                max_stress = analysis["max_stress"]
                allowed_stress = analysis.get("allowed_stress", 215)
                stress_ratio = (max_stress / allowed_stress) * 100
                print(f"  最大应力: {max_stress:.2f} MPa (允许: {allowed_stress} MPa)")
                print(f"  应力利用率: {stress_ratio:.1f}%")

            if "max_displacement" in analysis:
                max_disp = analysis["max_displacement"]
                allowed_disp = analysis.get("allowed_displacement", 48)
                disp_ratio = (max_disp / allowed_disp) * 100
                print(f"  最大位移: {max_disp:.2f} mm (允许: {allowed_disp} mm)")
                print(f"  挠度利用率: {disp_ratio:.1f}%")

            print()

            # 验证是否超限
            if stress_ratio < 100 and disp_ratio < 100:
                print("  ✓ 所有指标满足规范要求")
            else:
                if stress_ratio > 100:
                    print(f"  ✗ 应力超限 {stress_ratio:.1f}%")
                if disp_ratio > 100:
                    print(f"  ✗ 挠度超限 {disp_ratio:.1f}%")

        # 优化历史
        if "iteration_count" in result:
            iterations = result["iteration_count"]
            print()
            print(f"[优化过程]")
            print(f"  迭代次数: {iterations}")
            if iterations <= 4:
                print(f"  ✓ 优化正常收敛 (预期2-4次)")
            elif iterations <= 7:
                print(f"  △ 优化收敛较慢")
            else:
                print(f"  ✗ 优化未收敛 (达到上限)")

        print()
        print("="*70)
        print("[测试总结]")
        print("="*70)

        # 生成总结
        if "dqs_score" in result and "truss_params" in result:
            dqs_total = result["dqs_score"].get("total_score", 0)
            vertical_load = result["truss_params"].get("loads", {}).get("vertical_load", 0)

            if dqs_total >= 45 and 400000 <= vertical_load <= 500000:
                print("✓✓✓ 修复完全成功!")
                print(f"  - 荷载正确: {vertical_load} N")
                print(f"  - DQS得分: {dqs_total:.2f}/100")
                print(f"  - 改进幅度: +{(dqs_total-24)/24*100:.1f}%")
            elif dqs_total > 24:
                print("△△△ 修复部分成功")
                print(f"  - DQS从24提升至{dqs_total:.2f}")
                print("  - 建议检查荷载计算和优化策略")
            else:
                print("✗✗✗ 修复未生效")
                print("  - 建议检查Prompt更新是否生效")
                print("  - 检查LLM是否正确解析N/m²单位")

        print("="*70)

    else:
        print(f"[ERROR] API请求失败: HTTP {response.status_code}")
        print(f"{response.text}")

except requests.exceptions.Timeout:
    print(f"[ERROR] 请求超时 (>600秒)")
except Exception as e:
    print(f"[ERROR] 测试失败: {e}")
    import traceback
    traceback.print_exc()
