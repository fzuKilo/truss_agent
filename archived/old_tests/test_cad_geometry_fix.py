"""
测试CAD几何服务修复
验证2D和3D桁架几何生成功能

Author: Claude Code
Date: 2025-11-29
"""

import sys
from pathlib import Path

# 添加项目根目录到sys.path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from cad_plugin_server.services.geometry_service import (
    generate_2d_truss_geometry,
    generate_3d_truss_geometry,
    extract_geometry_data
)


def test_2d_truss_geometry():
    """测试2D平面桁架几何生成"""
    print("\n" + "="*70)
    print("测试1: 2D平面桁架几何生成")
    print("="*70)

    params = {
        "span": 12000,
        "height": 2000,
        "segments": 8
    }

    try:
        nodes, members = generate_2d_truss_geometry(params)

        print(f"\n✓ 2D桁架几何生成成功")
        print(f"  节点数: {len(nodes)}")
        print(f"  杆件数: {len(members)}")

        # 验证节点
        assert len(nodes) > 0, "节点数量不能为0"
        assert all('x' in n and 'y' in n and 'z' in n for n in nodes), "节点必须包含x,y,z坐标"

        # 验证杆件
        assert len(members) > 0, "杆件数量不能为0"
        assert all('start_node' in m and 'end_node' in m for m in members), "杆件必须包含起止节点"

        # 打印示例节点
        print(f"\n  示例节点 (前5个):")
        for node in nodes[:5]:
            print(f"    节点{node['id']}: x={node['x']:.1f}, y={node['y']:.1f}, z={node['z']:.1f}")

        # 打印示例杆件
        print(f"\n  示例杆件 (前5个):")
        for member in members[:5]:
            print(f"    杆件{member['id']}: {member['start_node']} -> {member['end_node']}")

        print("\n✅ 测试1通过: 2D桁架几何生成正常")
        return True

    except Exception as e:
        print(f"\n❌ 测试1失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_3d_truss_geometry():
    """测试3D空间桁架几何生成"""
    print("\n" + "="*70)
    print("测试2: 3D空间桁架几何生成")
    print("="*70)

    params = {
        "truss_type": "grid",
        "span_x": 24000,
        "span_y": 12000,
        "height": 4000,
        "segments_x": 8,
        "segments_y": 4,
        "grid_pattern": "orthogonal"
    }

    try:
        nodes, members = generate_3d_truss_geometry(params)

        print(f"\n✓ 3D桁架几何生成成功")
        print(f"  节点数: {len(nodes)}")
        print(f"  杆件数: {len(members)}")

        # 验证节点
        assert len(nodes) > 0, "节点数量不能为0"

        # 打印示例节点
        print(f"\n  示例节点 (前5个):")
        for i, node in enumerate(nodes[:5]):
            if isinstance(node, dict):
                print(f"    节点{i}: x={node.get('x', 0):.1f}, y={node.get('y', 0):.1f}, z={node.get('z', 0):.1f}")
            elif isinstance(node, (list, tuple)):
                print(f"    节点{i}: {node}")

        print("\n✅ 测试2通过: 3D桁架几何生成正常")
        return True

    except Exception as e:
        print(f"\n❌ 测试2失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_extract_geometry_data():
    """测试从状态提取几何数据"""
    print("\n" + "="*70)
    print("测试3: 从工作流状态提取几何数据")
    print("="*70)

    # 测试2D桁架
    state_2d = {
        "truss_params": {
            "truss_type": "plane",
            "span": 12000,
            "height": 2000,
            "segments": 8
        }
    }

    try:
        geometry_2d = extract_geometry_data(state_2d)

        print(f"\n✓ 2D桁架几何提取成功")
        print(f"  节点数: {len(geometry_2d['nodes'])}")
        print(f"  杆件数: {len(geometry_2d['members'])}")
        print(f"  边界框: {geometry_2d['bounds']}")

        assert len(geometry_2d['nodes']) > 0, "节点数量不能为0"
        assert len(geometry_2d['members']) > 0, "杆件数量不能为0"
        assert 'bounds' in geometry_2d, "必须包含边界框信息"

        print("\n✅ 测试3通过: 几何数据提取正常")
        return True

    except Exception as e:
        print(f"\n❌ 测试3失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_geometry_service_integration():
    """测试几何服务集成"""
    print("\n" + "="*70)
    print("测试4: 几何服务完整集成测试")
    print("="*70)

    test_cases = [
        {
            "name": "小跨度平面桁架",
            "params": {
                "truss_type": "plane",
                "span": 8000,
                "height": 1500,
                "segments": 6
            }
        },
        {
            "name": "大跨度平面桁架",
            "params": {
                "truss_type": "plane",
                "span": 30000,
                "height": 4000,
                "segments": 12
            }
        },
        {
            "name": "3D正交网架",
            "params": {
                "truss_type": "grid",
                "span_x": 24000,
                "span_y": 12000,
                "height": 4000,
                "segments_x": 8,
                "segments_y": 4
            }
        }
    ]

    passed = 0
    failed = 0

    for case in test_cases:
        try:
            state = {"truss_params": case["params"]}
            geometry = extract_geometry_data(state)

            if len(geometry['nodes']) > 0 and len(geometry['members']) > 0:
                print(f"\n  ✓ {case['name']}: {len(geometry['nodes'])}节点, {len(geometry['members'])}杆件")
                passed += 1
            else:
                print(f"\n  ✗ {case['name']}: 几何数据为空")
                failed += 1

        except Exception as e:
            print(f"\n  ✗ {case['name']}: {e}")
            failed += 1

    print(f"\n集成测试结果: {passed}通过 / {failed}失败")

    if failed == 0:
        print("\n✅ 测试4通过: 所有集成测试场景正常")
        return True
    else:
        print("\n⚠️ 测试4部分失败")
        return False


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*70)
    print("CAD几何服务修复验证测试")
    print("="*70)
    print(f"测试时间: 2025-11-29")
    print(f"测试目的: 验证geometry_service.py导入错误修复")

    results = []

    # 运行测试
    results.append(("2D桁架几何生成", test_2d_truss_geometry()))
    results.append(("3D桁架几何生成", test_3d_truss_geometry()))
    results.append(("几何数据提取", test_extract_geometry_data()))
    results.append(("几何服务集成", test_geometry_service_integration()))

    # 统计结果
    print("\n" + "="*70)
    print("测试结果汇总")
    print("="*70)

    passed = sum(1 for _, result in results if result)
    failed = sum(1 for _, result in results if not result)

    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status}  {test_name}")

    print(f"\n总计: {passed}通过 / {failed}失败")

    if failed == 0:
        print("\n🎉 所有测试通过! CAD几何服务修复成功!")
        print("\n修复内容:")
        print("  - 移除了对不存在模块utils.truss_generator的依赖")
        print("  - 在generate_2d_truss_geometry中实现了Warren桁架几何生成")
        print("  - 2D和3D桁架几何生成均正常工作")
        print("  - 几何数据提取和转换功能正常")
        return True
    else:
        print(f"\n⚠️ {failed}个测试失败,需要进一步检查")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
