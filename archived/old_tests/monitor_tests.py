"""
监控DQS测试进度
每30秒检查一次，直到所有8个场景完成
"""

import time
import glob
from pathlib import Path

RESULTS_DIR = Path("C:/Users/86177/Desktop/3D Truss Agent3.0/truss_agent/dqs_test_results")
TOTAL_SCENARIOS = 8
CHECK_INTERVAL = 30  # 秒

print("="*60)
print("  DQS测试监控")
print("="*60)
print(f"目标场景数: {TOTAL_SCENARIOS}")
print(f"检查间隔: {CHECK_INTERVAL}秒")
print("="*60)
print()

start_time = time.time()
last_count = 0

while True:
    # 统计已完成的场景
    response_files = list(RESULTS_DIR.glob("scenario_*_response.json"))
    completed_count = len(response_files)

    elapsed_time = int(time.time() - start_time)
    elapsed_min = elapsed_time // 60
    elapsed_sec = elapsed_time % 60

    # 只在数量变化时打印
    if completed_count != last_count:
        progress_pct = (completed_count / TOTAL_SCENARIOS) * 100
        print(f"[{elapsed_min:02d}:{elapsed_sec:02d}] 已完成: {completed_count}/{TOTAL_SCENARIOS} ({progress_pct:.1f}%)")

        if completed_count > last_count:
            # 列出新完成的场景
            for f in sorted(response_files)[-1:]:
                print(f"  [OK] {f.name}")

        last_count = completed_count

    # 检查是否全部完成
    if completed_count >= TOTAL_SCENARIOS:
        print()
        print("="*60)
        print("  所有测试已完成!")
        print("="*60)
        print(f"总耗时: {elapsed_min}分{elapsed_sec}秒")
        print(f"完成场景: {completed_count}/{TOTAL_SCENARIOS}")
        break

    # 等待下一次检查
    time.sleep(CHECK_INTERVAL)

print()
print("监控结束")
