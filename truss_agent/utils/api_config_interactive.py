"""
API配置交互式检查模块

功能:
  - 检查 LLM API 密钥是否配置
  - 提供交互式配置向导
  - 显示启动信息

作者: Truss Agent Team
版本: 1.0.0
"""

import os
import sys
from pathlib import Path


def check_api_key() -> bool:
    """
    检查 LLM API 密钥是否已配置

    Returns:
        bool: True表示已配置，False表示未配置
    """
    deepseek_key = os.getenv('DEEPSEEK_API_KEY', '')
    dashscope_key = os.getenv('DASHSCOPE_API_KEY', '')

    has_deepseek = bool(deepseek_key and deepseek_key.strip())
    has_dashscope = bool(dashscope_key and dashscope_key.strip())

    if has_deepseek or has_dashscope:
        return True

    print("\n" + "="*70)
    print("  [WARNING] 未检测到 LLM API 密钥")
    print("="*70)
    print("\n本系统需要 LLM API 才能运行以下功能:")
    print("  - 自然语言理解 (NLU)")
    print("  - 智能诊断")
    print("  - 混合优化")
    print("\n支持的 LLM 提供商:")
    print("  1. DeepSeek - 需要设置环境变量: DEEPSEEK_API_KEY")
    print("  2. 通义千问 - 需要设置环境变量: DASHSCOPE_API_KEY")
    print("\n配置方法:")
    print("  方法1: 在 .env 文件中设置")
    print("    DEEPSEEK_API_KEY=your_api_key_here")
    print("  方法2: 设置系统环境变量")
    print("    Windows: set DEEPSEEK_API_KEY=your_api_key_here")
    print("    Linux/Mac: export DEEPSEEK_API_KEY=your_api_key_here")
    print("\n获取 API 密钥:")
    print("  - DeepSeek: https://platform.deepseek.com/")
    print("  - 通义千问: https://dashscope.aliyun.com/")
    print("="*70)
    print("\n[INFO] 您可以继续运行测试，但部分功能可能无法使用")
    print("")

    return False


def print_startup_info(has_api_key: bool):
    """
    打印启动信息

    Args:
        has_api_key: 是否已配置 API 密钥
    """
    print("\n" + "="*70)
    print("  Truss Agent - 完整工作流测试")
    print("="*70)

    # 检查配置状态
    print("\n配置状态:")

    # API 密钥状态
    if has_api_key:
        deepseek_key = os.getenv('DEEPSEEK_API_KEY', '')
        dashscope_key = os.getenv('DASHSCOPE_API_KEY', '')

        if deepseek_key:
            print("  [OK] DeepSeek API - 已配置")
        if dashscope_key:
            print("  [OK] 通义千问 API - 已配置")
    else:
        print("  [WARNING] LLM API - 未配置")

    # Python 版本
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    print(f"  [OK] Python 版本: {python_version}")

    # 项目路径
    project_root = Path(__file__).parent.parent
    print(f"  [OK] 项目路径: {project_root}")

    print("\n测试功能:")
    print("  - 自然语言理解 (NLU)")
    print("  - Ansys 结构分析")
    print("  - 智能诊断")
    print("  - 混合优化")
    print("  - CAD 图纸生成")

    print("\n" + "="*70)
    print("")


def check_env_file():
    """
    检查 .env 文件是否存在

    Returns:
        bool: True表示存在，False表示不存在
    """
    project_root = Path(__file__).parent.parent
    env_file = project_root / '.env'
    env_example = project_root / '.env.example'

    if not env_file.exists():
        print("\n" + "="*70)
        print("  [INFO] 未找到 .env 文件")
        print("="*70)

        if env_example.exists():
            print("\n发现 .env.example 文件，建议操作:")
            print(f"  1. 复制 .env.example 为 .env")
            print(f"  2. 编辑 .env 文件，填入您的 API 密钥")
            print(f"\n命令:")
            print(f"  copy {env_example} {env_file}")
        else:
            print("\n建议创建 .env 文件，内容示例:")
            print("  DEEPSEEK_API_KEY=your_deepseek_api_key")
            print("  DASHSCOPE_API_KEY=your_dashscope_api_key")

        print("="*70)
        return False

    return True


def interactive_config(force: bool = False):
    """
    交互式配置向导

    Args:
        force: 是否强制要求输入 API 密钥（不允许跳过）
    """
    print("\n" + "="*70)
    print("  API 配置向导")
    print("="*70)

    if not force:
        print("\n是否现在配置 API 密钥? (y/n) [n]: ", end='')
        choice = input().strip().lower()

        if choice not in ['y', 'yes']:
            print("\n[INFO] 跳过配置，您可以稍后手动配置")
            return False
    else:
        print("\n[提示] 系统需要 API 密钥才能正常运行，请进行配置")

    print("\n请选择 LLM 提供商:")
    print("  1. DeepSeek (推荐)")
    print("  2. 通义千问")
    print("\n请输入选项 (1-2): ", end='')

    provider_choice = input().strip()

    if provider_choice == '1':
        print("\n请输入 DeepSeek API 密钥: ", end='')
        api_key = input().strip()

        if api_key:
            os.environ['DEEPSEEK_API_KEY'] = api_key
            print("[OK] DeepSeek API 密钥已设置（仅本次会话有效）")
            print("[INFO] 若需永久保存，请将密钥添加到 .env 文件")

            # 提示如何永久保存
            _show_save_instructions('DEEPSEEK_API_KEY', api_key)
            return True

    elif provider_choice == '2':
        print("\n请输入通义千问 API 密钥: ", end='')
        api_key = input().strip()

        if api_key:
            os.environ['DASHSCOPE_API_KEY'] = api_key
            print("[OK] 通义千问 API 密钥已设置（仅本次会话有效）")
            print("[INFO] 若需永久保存，请将密钥添加到 .env 文件")

            # 提示如何永久保存
            _show_save_instructions('DASHSCOPE_API_KEY', api_key)
            return True

    print("\n[WARNING] 无效的选项或密钥为空")

    # 如果是强制模式且配置失败，则递归重试
    if force:
        print("\n[提示] API 密钥是必需的，请重新配置")
        return interactive_config(force=True)

    return False


def _show_save_instructions(key_name: str, api_key: str):
    """
    显示如何永久保存 API 密钥的说明

    Args:
        key_name: 环境变量名称
        api_key: API 密钥值
    """
    project_root = Path(__file__).parent.parent
    env_file = project_root / '.env'

    print("\n" + "-"*70)
    print("如需永久保存 API 密钥，请按以下步骤操作：")
    print("-"*70)
    print(f"\n1. 在项目根目录创建 .env 文件：{env_file}")
    print(f"\n2. 在 .env 文件中添加以下内容：")
    print(f"   {key_name}={api_key}")
    print("\n3. 保存文件后，下次启动时将自动加载")
    print("-"*70)


def require_api_key():
    """
    确保 API 密钥已配置，如果未配置则强制要求用户输入

    Returns:
        bool: 配置成功返回 True
    """
    has_key = check_api_key()

    if not has_key:
        print("\n[提示] 检测到 API 密钥未配置，需要进行配置")
        return interactive_config(force=True)

    return True


if __name__ == '__main__':
    """测试模块"""
    check_env_file()
    has_key = check_api_key()

    if not has_key:
        interactive_config()

    print_startup_info(has_key or check_api_key())
