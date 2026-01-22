"""
Test segments parameter limit changes
Verification that upper limit has been raised from 20 to 40
"""
from utils.parameter_validator import ParameterValidator

def test_segments_limit():
    print("="*70)
    print("[TEST] Segments Upper Limit Verification")
    print("="*70)

    validator = ParameterValidator()

    # Test 1: segments=30 (within new limit)
    print("\n[Test 1] 2D truss with segments=30")
    params1 = {
        'span': 12000,
        'height': 2000,
        'segments': 30
    }
    valid1, errors1 = validator.validate_parameters(params1)
    print(f"  Parameters: span=12000, height=2000, segments=30")
    print(f"  Result: {'PASS' if valid1 else 'FAIL'}")
    if errors1:
        print(f"  Errors: {errors1}")
    else:
        print(f"  [OK] segments=30 is now accepted (was rejected before)")

    # Test 2: segments_x=35, segments_y=20 (within new limit)
    print("\n[Test 2] 3D truss with segments_x=35, segments_y=20")
    params2 = {
        'span_x': 24000,
        'span_y': 12000,
        'height': 3600,
        'segments_x': 35,
        'segments_y': 20,
        'truss_type': 'grid'
    }
    valid2, errors2 = validator.validate_parameters(params2)
    print(f"  Parameters: span_x=24000, span_y=12000, segments_x=35, segments_y=20")
    print(f"  Result: {'PASS' if valid2 else 'FAIL'}")
    if errors2:
        print(f"  Errors: {errors2}")
    else:
        print(f"  [OK] segments_x=35 is now accepted (was rejected before)")

    # Test 3: segments_x=45 (exceeds new limit)
    print("\n[Test 3] 3D truss with segments_x=45 (should fail)")
    params3 = {
        'span_x': 24000,
        'span_y': 12000,
        'height': 3600,
        'segments_x': 45,
        'segments_y': 20,
        'truss_type': 'grid'
    }
    valid3, errors3 = validator.validate_parameters(params3)
    print(f"  Parameters: span_x=24000, span_y=12000, segments_x=45, segments_y=20")
    print(f"  Result: {'PASS' if valid3 else 'FAIL (expected)'}")
    if errors3:
        print(f"  Errors (expected): {errors3[0]}")
        print(f"  [OK] segments_x=45 correctly rejected (exceeds limit 40)")

    # Test 4: P0 test case - segments_x=24, segments_y=14 (now acceptable)
    print("\n[Test 4] P0 test case: segments_x=24, segments_y=14")
    params4 = {
        'span_x': 24000,
        'span_y': 12000,
        'height': 3600,
        'segments_x': 24,
        'segments_y': 14,
        'truss_type': 'grid'
    }
    valid4, errors4 = validator.validate_parameters(params4)
    print(f"  Parameters: span_x=24000, span_y=12000, segments_x=24, segments_y=14")
    print(f"  Result: {'PASS' if valid4 else 'FAIL'}")
    if errors4:
        print(f"  Errors: {errors4}")
    else:
        print(f"  [OK] P0 test case now passes (was rejected at limit 20)")

    print("\n" + "="*70)
    print("[SUMMARY] Segments Upper Limit Verification")
    print("="*70)
    print(f"  Old limit: 2-20")
    print(f"  New limit: 2-40")
    print(f"  Test 1 (segments=30): {'PASS' if valid1 else 'FAIL'}")
    print(f"  Test 2 (segments_x=35): {'PASS' if valid2 else 'FAIL'}")
    print(f"  Test 3 (segments_x=45): {'FAIL (expected)' if not valid3 else 'PASS (unexpected)'}")
    print(f"  Test 4 (P0 case): {'PASS' if valid4 else 'FAIL'}")

    all_pass = valid1 and valid2 and (not valid3) and valid4
    print(f"\n  Overall Result: {'ALL TESTS PASS' if all_pass else 'SOME TESTS FAILED'}")
    print("="*70)

if __name__ == "__main__":
    test_segments_limit()
