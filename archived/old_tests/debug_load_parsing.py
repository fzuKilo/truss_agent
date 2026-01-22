"""
Debug Load Parsing - Trace the NLU unit conversion issue
"""
import json
import sys
from pathlib import Path

# Set UTF-8 encoding for output
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("="*70)
print("[DEBUG] Load Parsing Analysis - Scenario 4")
print("="*70)

# Read scenario 4 configuration
scenarios_file = Path("dqs_test_scenarios.json")
with open(scenarios_file, 'r', encoding='utf-8') as f:
    scenarios = json.load(f)

scenario_4 = scenarios['scenarios'][3]  # 0-indexed, so scenario 4 is index 3

print("\n[SCENARIO 4 INPUT]")
print(f"  Name: {scenario_4['name']}")
print(f"  Query: {scenario_4['query']}")
print()

# Parse the query
query = scenario_4['query']
print("[PARSING ANALYSIS]")
print(f"  Raw query: '{query}'")

# Extract components
import re

# Find dimensions
span_x_m = 0
span_y_m = 0
dim_match = re.search(r'(\d+)米?跨\s*(\d+)米?宽', query)
if not dim_match:
    dim_match = re.search(r'(\d+)米?\s*[x×]\s*(\d+)米', query)
if dim_match:
    span_x_m = int(dim_match.group(1))
    span_y_m = int(dim_match.group(2))
    print(f"  Dimensions: {span_x_m}m x {span_y_m}m")
    print(f"  Area: {span_x_m * span_y_m} m²")

# Find load
load_value = 0
load_match = re.search(r'荷载\s*(\d+)\s*N\s*每平方米', query)
if load_match:
    load_value = int(load_match.group(1))
    print(f"  Load value: {load_value} N/m²")
    print(f"  Unit: N/m² (NOT kN/m²)")

# Calculate expected load
print("\n[CORRECT CALCULATION]")
if span_x_m and span_y_m and load_value:
    expected_load = load_value * span_x_m * span_y_m
else:
    expected_load = 0
    print("  [ERROR] Could not parse all values")
print(f"  Formula: {load_value} N/m² × {span_x_m} m × {span_y_m} m")
print(f"  Expected total load: {expected_load} N ({expected_load/1000} kN)")

# Show what the LLM probably did
print("\n[LLM ERROR ANALYSIS]")
print("  The prompt assumes surface loads are in kN/m² format")
print(f"  If LLM treated '3000' as kN/m² instead of N/m²:")
print(f"    Calculation: 3000 kN/m² × 12 m × 12 m × 1000")
print(f"    Result: {3000 * 12 * 12 * 1000} N")
print()
print(f"  But the input said '3000N每平方米' meaning 3000 N/m², not 3000 kN/m²")
print(f"  Correct interpretation: 3000 N/m² = 3 kN/m²")
print(f"    Calculation: 3 kN/m² × 12 m × 12 m × 1000")
print(f"    Result: {3 * 12 * 12 * 1000} N")

# Read actual result
log_dir = Path("output/test_logs/api_design_20251130_122723")
final_result_path = log_dir / "final_result.json"

with open(final_result_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

actual_load = data.get('truss_params', {}).get('loads', {}).get('vertical_load', 0)

print("\n[ACTUAL RESULT]")
print(f"  Actual load in system: {actual_load} N ({actual_load/1000} kN)")
print(f"  Expected load: {expected_load} N ({expected_load/1000} kN)")
print(f"  Multiplier error: {actual_load / expected_load:.1f}x")

print("\n[ROOT CAUSE IDENTIFIED]")
print("  Problem: Prompt assumes all surface loads are kN/m²")
print("  Scenario 4 used: N/m² format (3000 N/m²)")
print("  LLM misinterpreted: Treated 3000 as kN value instead of N value")
print()
print("  Fix required:")
print("  1. Update prompt to handle both N/m² and kN/m² formats")
print("  2. Add explicit unit parsing logic")
print("  3. Add validation: check if calculated load is reasonable")

print("\n[RECOMMENDED PROMPT CHANGES]")
print("  荷载计算部分需要明确单位处理:")
print("  - 如果是'XkN/m^2'或'XkN每平方米' -> 乘以1000转换为N")
print("  - 如果是'XN/m^2'或'XN每平方米' -> 直接使用N")
print("  - 如果只有数字未标明单位，默认假设为kN/m²")

print("\n" + "="*70)
