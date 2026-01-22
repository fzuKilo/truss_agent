"""
Analyze Scenario 4 Anomaly - Low DQS Score Investigation
"""
import json
from pathlib import Path

# Read scenario 4 data
log_dir = Path("output/test_logs/api_design_20251130_122723")
final_result_path = log_dir / "final_result.json"

with open(final_result_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

print("="*70)
print("[SCENARIO 4 ANOMALY ANALYSIS] - Small 3D Truss (12m x 12m)")
print("="*70)

# Extract key data
truss_params = data.get('truss_params', {})
iteration_count = data.get('iteration_count', 0)
optimization_history = data.get('optimization_history', [])

print("\n[INITIAL REQUEST]")
print(f"  Design: 12m x 12m 3D grid truss")
print(f"  Target height: 1800mm")
print(f"  Load: 3000 N/m^2")

print("\n[FINAL PARAMETERS]")
print(f"  span_x: {truss_params.get('span_x')} mm")
print(f"  span_y: {truss_params.get('span_y')} mm")
print(f"  height: {truss_params.get('height')} mm")
print(f"  segments_x: {truss_params.get('segments_x')}")
print(f"  segments_y: {truss_params.get('segments_y')}")
print(f"  grid_pattern: {truss_params.get('grid_pattern')}")
print(f"  section.area: {truss_params.get('section', {}).get('area')} mm^2")
print(f"  vertical_load: {truss_params.get('loads', {}).get('vertical_load')} N")

print(f"\n[OPTIMIZATION SUMMARY]")
print(f"  Total iterations: {iteration_count}")
print(f"  Optimization history records: {len(optimization_history)}")

# Analyze optimization trajectory
print("\n[OPTIMIZATION TRAJECTORY]")
print("┌─────┬─────────┬──────────┬───────────┬───────────┬─────────┬────────────┐")
print("│Round│ Height  │  Area    │Segments X │Segments Y │ Method  │   Issue    │")
print("├─────┼─────────┼──────────┼───────────┼───────────┼─────────┼────────────┤")

for i, record in enumerate(optimization_history[:10]):  # First 10 rounds
    params_before = record.get('params_before', {})
    params_after = record.get('params_after', {})
    method = record.get('optimization_method', 'N/A')

    height_before = params_before.get('height', 0)
    height_after = params_after.get('height', 0)
    area_before = params_before.get('section', {}).get('area', 0)
    area_after = params_after.get('section', {}).get('area', 0)
    seg_x_before = params_before.get('segments_x', 0)
    seg_x_after = params_after.get('segments_x', 0)
    seg_y_before = params_before.get('segments_y', 0)
    seg_y_after = params_after.get('segments_y', 0)

    # Detect issues
    issue = ""
    if seg_x_after > 20 or seg_y_after > 20:
        issue = "segments>20"
    if height_after < height_before:
        if not issue:
            issue = "height DROP"
        else:
            issue += "+DROP"

    print(f"│ {i:3d} │ {int(height_before):4d}→{int(height_after):4d}│{int(area_before):6d}→{int(area_after):6d}│   {seg_x_before}→{seg_x_after:2d}    │   {seg_y_before}→{seg_y_after:2d}    │ {method:7s} │ {issue:10s} │")

print("└─────┴─────────┴──────────┴───────────┴───────────┴─────────┴────────────┘")

# Check if there was a problem with load
print("\n[LOAD ANALYSIS]")
expected_load = 12 * 12 * 3000  # 12m x 12m x 3kN/m^2 = 432000 N
actual_load = truss_params.get('loads', {}).get('vertical_load', 0)
print(f"  Expected load: {expected_load} N (432 kN)")
print(f"  Actual load:   {actual_load} N ({actual_load/1000:.1f} kN)")
print(f"  Ratio: {actual_load/expected_load:.1f}x")

if actual_load > expected_load * 100:
    print(f"  [CRITICAL] Load is {actual_load/expected_load:.0f}x too high!")
    print(f"  Likely cause: Unit conversion error (N vs kN)")

# Check final stress and displacement
print("\n[FINAL RESULTS]")
# Read from design summary
with open(log_dir / "design_summary.txt", 'r', encoding='utf-8') as f:
    summary = f.read()

import re
stress_match = re.search(r'应力利用率:\s*([\d.]+)%', summary)
disp_match = re.search(r'挠度利用率:\s*([\d.]+)%', summary)

if stress_match and disp_match:
    stress_ratio = float(stress_match.group(1))
    disp_ratio = float(disp_match.group(1))
    print(f"  Final stress ratio: {stress_ratio:.1f}%")
    print(f"  Final displacement ratio: {disp_ratio:.1f}%")

    if stress_ratio > 500 or disp_ratio > 500:
        print(f"  [CRITICAL] Both still severely exceeded after 10 iterations!")

print("\n[ROOT CAUSE ANALYSIS]")
print("  Potential issues identified:")

issues = []

if actual_load > expected_load * 100:
    issues.append("1. LOAD ERROR: vertical_load is ~1000x too high")
    issues.append("   - Expected: 432,000 N (432 kN)")
    issues.append(f"   - Actual: {actual_load:,.0f} N ({actual_load/1000:,.0f} kN)")
    issues.append("   - Impact: Impossible to optimize with such extreme load")

if len(optimization_history) >= 10:
    issues.append("2. OPTIMIZATION DEADLOCK: Reached 10-iteration limit")
    issues.append("   - Unable to converge to acceptable design")

if truss_params.get('segments_x', 0) > 20:
    issues.append(f"3. SEGMENTS CONSTRAINT: segments_x={truss_params.get('segments_x')} exceeded old limit (20)")
    issues.append("   - This would have been rejected before segments limit increase")

for i, issue in enumerate(issues, 1):
    print(f"  {issue}")

print("\n[RECOMMENDATION]")
print("  Action: Re-run scenario 4 with corrected load value")
print("  Expected improvement: DQS should increase from 24 to 40-50 range")

print("\n" + "="*70)
