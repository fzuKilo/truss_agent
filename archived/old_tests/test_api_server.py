"""
Test script for CAD Plugin API Server

This script tests the FastAPI server endpoints to ensure they work correctly.

Usage:
    1. Start the server: python -m cad_plugin_server.main
    2. Run this test: python test_api_server.py

Author: Truss Agent Team
Date: 2025-11-19
"""

import requests
import json
import time

# Server configuration
BASE_URL = "http://127.0.0.1:8000"


def test_root_endpoint():
    """Test root endpoint"""
    print("\n" + "="*70)
    print("[TEST 1] Testing root endpoint GET /")
    print("="*70)

    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")

        assert response.status_code == 200, "Expected status code 200"
        print("[OK] Root endpoint test passed")
        return True

    except Exception as e:
        print(f"[ERROR] Root endpoint test failed: {e}")
        return False


def test_health_endpoint():
    """Test health check endpoint"""
    print("\n" + "="*70)
    print("[TEST 2] Testing health check endpoint GET /health")
    print("="*70)

    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")

        assert response.status_code == 200, "Expected status code 200"
        data = response.json()
        assert data["status"] == "healthy", "Expected status 'healthy'"
        print("[OK] Health check test passed")
        return True

    except Exception as e:
        print(f"[ERROR] Health check test failed: {e}")
        return False


def test_design_endpoint_simple():
    """Test design endpoint with a simple request"""
    print("\n" + "="*70)
    print("[TEST 3] Testing design endpoint POST /api/design/run (Simple)")
    print("="*70)

    try:
        # Prepare request
        request_data = {
            "query": "Design a 12m span simple truss with 2m height and 50kN load",
            "mode": "nlu"
        }

        print(f"Request: {json.dumps(request_data, indent=2)}")
        print("\nSending request... (This may take 1-3 minutes)")

        # Send request with timeout
        response = requests.post(
            f"{BASE_URL}/api/design/run",
            json=request_data,
            timeout=300  # 5 minutes timeout
        )

        print(f"\nStatus Code: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"Status: {data.get('status')}")
            print(f"Message: {data.get('message')}")

            if data.get('geometry'):
                geom = data['geometry']
                print(f"\nGeometry:")
                print(f"- Nodes: {len(geom.get('nodes', []))}")
                print(f"- Members: {len(geom.get('members', []))}")

            if data.get('summary'):
                print(f"\nSummary:\n{data['summary']}")

            print("\n[OK] Design endpoint test passed")
            return True
        else:
            print(f"[ERROR] Unexpected status code: {response.status_code}")
            print(f"Response: {response.text}")
            return False

    except requests.Timeout:
        print("[ERROR] Request timed out (>5 minutes)")
        return False
    except Exception as e:
        print(f"[ERROR] Design endpoint test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_design_endpoint_3d():
    """Test design endpoint with a 3D grid request"""
    print("\n" + "="*70)
    print("[TEST 4] Testing design endpoint POST /api/design/run (3D Grid)")
    print("="*70)

    try:
        # Prepare request
        request_data = {
            "query": "Design a 24m x 12m grid truss with 4m height and 5kN/m^2 load",
            "mode": "nlu"
        }

        print(f"Request: {json.dumps(request_data, indent=2)}")
        print("\nSending request... (This may take 2-5 minutes)")

        # Send request with timeout
        response = requests.post(
            f"{BASE_URL}/api/design/run",
            json=request_data,
            timeout=600  # 10 minutes timeout
        )

        print(f"\nStatus Code: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"Status: {data.get('status')}")
            print(f"Message: {data.get('message')}")

            if data.get('geometry'):
                geom = data['geometry']
                print(f"\nGeometry:")
                print(f"- Nodes: {len(geom.get('nodes', []))}")
                print(f"- Members: {len(geom.get('members', []))}")
                print(f"- Truss Type: {geom.get('truss_type')}")

                # Show bounds if available
                if geom.get('bounds'):
                    bounds = geom['bounds']
                    print(f"- Bounds:")
                    print(f"  X: [{bounds.get('min_x'):.0f}, {bounds.get('max_x'):.0f}]")
                    print(f"  Y: [{bounds.get('min_y'):.0f}, {bounds.get('max_y'):.0f}]")
                    print(f"  Z: [{bounds.get('min_z'):.0f}, {bounds.get('max_z'):.0f}]")

            if data.get('summary'):
                print(f"\nSummary:\n{data['summary']}")

            print("\n[OK] 3D design endpoint test passed")
            return True
        else:
            print(f"[ERROR] Unexpected status code: {response.status_code}")
            print(f"Response: {response.text}")
            return False

    except requests.Timeout:
        print("[ERROR] Request timed out (>10 minutes)")
        return False
    except Exception as e:
        print(f"[ERROR] 3D design endpoint test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("CAD Plugin API Server - Test Suite")
    print("="*70)
    print(f"Server URL: {BASE_URL}")
    print("="*70)

    # Check if server is running
    print("\n[INFO] Checking if server is running...")
    try:
        requests.get(f"{BASE_URL}/", timeout=2)
        print("[OK] Server is running")
    except Exception as e:
        print(f"[ERROR] Server is not running: {e}")
        print("\nPlease start the server first:")
        print("  python -m cad_plugin_server.main")
        return

    # Run tests
    results = []

    # Basic endpoint tests (always run)
    results.append(("Root Endpoint", test_root_endpoint()))
    results.append(("Health Check", test_health_endpoint()))

    # Ask user if they want to run design tests (time-consuming)
    print("\n" + "="*70)
    print("Design endpoint tests are time-consuming (2-10 minutes each)")
    user_input = input("Run design endpoint tests? (y/n): ").strip().lower()

    if user_input == 'y':
        results.append(("Design Endpoint (Simple)", test_design_endpoint_simple()))
        # Uncomment to test 3D grid
        # results.append(("Design Endpoint (3D Grid)", test_design_endpoint_3d()))

    # Print summary
    print("\n" + "="*70)
    print("Test Summary")
    print("="*70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status} {test_name}")

    print("="*70)
    print(f"Results: {passed}/{total} tests passed")
    print("="*70)

    if passed == total:
        print("\n[SUCCESS] All tests passed!")
    else:
        print(f"\n[WARNING] {total - passed} test(s) failed")


if __name__ == "__main__":
    main()
