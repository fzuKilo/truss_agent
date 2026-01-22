"""
系统检查工具 - 独立运行脚本

功能:
  - 运行系统健康检查
  - 显示检查结果
  - 提供修复建议

使用方法:
  python -m utils.system_check

作者: Truss Agent Team
版本: 1.0.0
日期: 2025-11-18
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from utils.health_check import HealthChecker


def print_header():
    """打印标题"""
    print("\n" + "="*70)
    print("  Truss Agent - 系统健康检查工具")
    print("="*70 + "\n")


def print_recommendations(checker: HealthChecker):
    """打印修复建议"""
    print("\n" + "-"*70)
    print("  修复建议")
    print("-"*70 + "\n")

    has_issues = False

    for result in checker.results:
        if result.status in ['error', 'warning']:
            has_issues = True
            print(f"\n{result.component}:")
            print(f"  问题: {result.message}")

            # 根据组件提供建议
            if result.component == 'Python 版本':
                print("  建议: 升级到 Python 3.8 或更高版本")
                print("  下载: https://www.python.org/downloads/")

            elif result.component == '依赖库':
                if result.details.get('missing_required'):
                    print("  建议: 安装缺失的必需库:")
                    print(f"    pip install {' '.join(result.details['missing_required'])}")
                if result.details.get('missing_optional'):
                    print("  建议: 安装缺失的可选库 (推荐):")
                    for pkg in result.details['missing_optional']:
                        if pkg == 'pywin32':
                            print("    pip install pywin32")

            elif result.component == '磁盘空间':
                print("  建议:")
                print("    1. 清理临时文件")
                print("    2. 删除旧的测试输出")
                print("    3. 移动大文件到其他磁盘")

            elif result.component == '内存':
                print("  建议:")
                print("    1. 关闭不必要的程序")
                print("    2. 重启计算机")
                print("    3. 考虑增加物理内存")

            elif result.component == 'Ansys':
                print("  建议:")
                print("    1. 检查 Ansys 是否已安装")
                print("    2. 设置环境变量 ANSYS_PATH 指向 Ansys 可执行文件")
                print("    3. 确保 Ansys 版本为 2024 R1 或更高")

            elif result.component == 'AutoCAD':
                print("  建议:")
                print("    1. 安装 pywin32: pip install pywin32")
                print("    2. 确保 AutoCAD 已安装")
                print("    3. 如不需要 CAD 功能，可以忽略此警告")

            elif result.component == 'LLM API':
                print("  建议:")
                print("    1. 设置环境变量 DEEPSEEK_API_KEY 或 QWEN_API_KEY")
                print("    2. 获取 API 密钥:")
                print("       - DeepSeek: https://platform.deepseek.com/")
                print("       - 通义千问: https://dashscope.aliyun.com/")

    if not has_issues:
        print("[OK] 所有检查项目均正常，无需修复")

    print("\n" + "-"*70 + "\n")


def main():
    """主函数"""
    print_header()

    # 运行健康检查
    checker = HealthChecker()
    results = checker.run_all_checks()

    # 打印报告
    checker.print_report()

    # 打印修复建议
    print_recommendations(checker)

    # 返回状态码
    summary = checker.get_summary()
    if summary['overall_status'] == 'error':
        print("[ERROR] 系统健康检查发现严重问题，请修复后再运行系统\n")
        return 1
    elif summary['overall_status'] == 'warning':
        print("[WARN] 系统健康检查发现警告，建议修复以获得最佳体验\n")
        return 0
    else:
        print("[OK] 系统健康检查通过，可以正常运行系统\n")
        return 0


if __name__ == '__main__':
    sys.exit(main())
