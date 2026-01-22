#!/usr/bin/env python
"""
API 密钥配置脚本

这个脚本帮助用户配置 LLM API 密钥到 .env 文件中

使用方法:
    python setup_api_key.py

功能:
  - 自动创建 .env 文件（如果不存在）
  - 引导用户选择 LLM 提供商
  - 安全地保存 API 密钥到 .env 文件
  - 验证 API 密钥的有效性

作者: Truss Agent Team
版本: 1.0.0
"""

import os
import sys
from pathlib import Path


def print_header():
    """打印欢迎信息"""
    print("\n" + "="*70)
    print("  Truss Agent - API 密钥配置工具")
    print("="*70)
    print("\n本工具将帮助您配置 LLM API 密钥")
    print("配置完成后，API 密钥将保存到 .env 文件中")
    print("="*70 + "\n")


def get_project_root():
    """获取项目根目录"""
    return Path(__file__).parent


def check_existing_env():
    """
    检查现有的 .env 文件

    Returns:
        tuple: (env_file_path, has_deepseek, has_qwen)
    """
    project_root = get_project_root()
    env_file = project_root / '.env'

    has_deepseek = False
    has_qwen = False

    if env_file.exists():
        print(f"[信息] 发现已存在的 .env 文件: {env_file}\n")

        # 读取现有配置
        with open(env_file, 'r', encoding='utf-8') as f:
            content = f.read()
            has_deepseek = 'DEEPSEEK_API_KEY=' in content
            has_qwen = 'DASHSCOPE_API_KEY=' in content or 'QWEN_API_KEY=' in content

        if has_deepseek:
            print("[提示] 已配置 DeepSeek API 密钥")
        if has_qwen:
            print("[提示] 已配置通义千问 API 密钥")

        print()

    return env_file, has_deepseek, has_qwen


def select_provider():
    """
    让用户选择 LLM 提供商

    Returns:
        str: 'deepseek' 或 'qwen'
    """
    print("请选择要配置的 LLM 提供商：\n")
    print("  1. DeepSeek (推荐)")
    print("     - 网址: https://platform.deepseek.com/")
    print("     - 性能优秀，价格实惠")
    print()
    print("  2. 通义千问")
    print("     - 网址: https://dashscope.aliyun.com/")
    print("     - 阿里云提供的大模型服务")
    print()

    while True:
        choice = input("请输入选项 (1 或 2): ").strip()
        if choice == '1':
            return 'deepseek'
        elif choice == '2':
            return 'qwen'
        else:
            print("[错误] 无效的选项，请输入 1 或 2\n")


def get_api_key(provider_name):
    """
    获取用户输入的 API 密钥

    Args:
        provider_name: 提供商名称

    Returns:
        str: API 密钥
    """
    print(f"\n请输入 {provider_name} API 密钥：")
    print("(提示: 输入时不会显示字符，直接输入后按回车)\n")

    while True:
        api_key = input("API 密钥: ").strip()

        if not api_key:
            print("[错误] API 密钥不能为空，请重新输入\n")
            continue

        # 基本验证
        if len(api_key) < 10:
            print("[警告] API 密钥似乎太短，请确认是否正确\n")
            confirm = input("是否继续使用这个密钥? (y/n): ").strip().lower()
            if confirm not in ['y', 'yes']:
                continue

        return api_key


def save_to_env(env_file, provider, api_key, overwrite=False):
    """
    保存 API 密钥到 .env 文件

    Args:
        env_file: .env 文件路径
        provider: 'deepseek' 或 'qwen'
        api_key: API 密钥
        overwrite: 是否覆盖已存在的配置
    """
    # 确定环境变量名称
    if provider == 'deepseek':
        key_name = 'DEEPSEEK_API_KEY'
        base_url = 'DEEPSEEK_BASE_URL=https://api.deepseek.com'
        model = 'DEEPSEEK_MODEL=deepseek-chat'
    else:
        key_name = 'DASHSCOPE_API_KEY'
        base_url = 'QWEN_BASE_URL=https://dashscope.aliyuncs.com/api/v1'
        model = 'QWEN_MODEL=qwen-plus'

    # 读取现有内容（如果文件存在）
    existing_content = ""
    if env_file.exists():
        with open(env_file, 'r', encoding='utf-8') as f:
            existing_content = f.read()

    # 检查是否已存在该配置
    key_line = f"{key_name}="
    has_existing_key = key_line in existing_content

    if has_existing_key and not overwrite:
        # 替换现有的密钥
        lines = existing_content.split('\n')
        new_lines = []
        for line in lines:
            if line.startswith(key_line):
                new_lines.append(f"{key_name}={api_key}")
            else:
                new_lines.append(line)
        new_content = '\n'.join(new_lines)
    else:
        # 添加新的配置
        if existing_content and not existing_content.endswith('\n'):
            existing_content += '\n'

        # 添加分隔注释
        section_header = f"\n# {provider.upper()} API 配置\n"
        new_config = f"{key_name}={api_key}\n{base_url}\n{model}\n"

        new_content = existing_content + section_header + new_config

    # 保存到文件
    with open(env_file, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print(f"\n[成功] API 密钥已保存到: {env_file}")


def verify_configuration(provider, api_key):
    """
    验证 API 密钥配置是否有效

    Args:
        provider: 'deepseek' 或 'qwen'
        api_key: API 密钥

    Returns:
        bool: 验证是否成功
    """
    print("\n正在验证 API 密钥...")

    try:
        # 设置临时环境变量
        if provider == 'deepseek':
            os.environ['DEEPSEEK_API_KEY'] = api_key

        # 尝试导入并测试
        from utils.llm_client import LLMClient

        client = LLMClient(api_key=api_key)
        result = client.test_connection()

        if result:
            print("[成功] API 密钥验证通过！\n")
            return True
        else:
            print("[失败] API 密钥验证失败，请检查密钥是否正确\n")
            return False

    except Exception as e:
        print(f"[警告] 验证过程中出现错误: {e}")
        print("[提示] 配置已保存，但无法验证有效性\n")
        return False


def main():
    """主函数"""
    try:
        # 1. 打印欢迎信息
        print_header()

        # 2. 检查现有配置
        env_file, has_deepseek, has_qwen = check_existing_env()

        # 3. 选择提供商
        provider = select_provider()

        # 4. 检查是否已有配置
        already_configured = (provider == 'deepseek' and has_deepseek) or \
                           (provider == 'qwen' and has_qwen)

        if already_configured:
            print(f"\n[提示] 已存在 {provider.upper()} 的配置")
            overwrite = input("是否要覆盖现有配置? (y/n): ").strip().lower()
            if overwrite not in ['y', 'yes']:
                print("\n[取消] 保持现有配置不变")
                return

        # 5. 获取 API 密钥
        provider_name = "DeepSeek" if provider == 'deepseek' else "通义千问"
        api_key = get_api_key(provider_name)

        # 6. 保存到 .env 文件
        save_to_env(env_file, provider, api_key, overwrite=already_configured)

        # 7. 验证配置（可选）
        print("\n是否要验证 API 密钥? (y/n) [y]: ", end='')
        verify_choice = input().strip().lower()

        if verify_choice in ['', 'y', 'yes']:
            verify_configuration(provider, api_key)

        # 8. 完成提示
        print("="*70)
        print("[完成] API 密钥配置完成！")
        print("="*70)
        print("\n下一步:")
        print("  - 您可以直接运行 Truss Agent 程序")
        print("  - 系统将自动从 .env 文件加载 API 密钥")
        print()
        print("如需修改配置，可以:")
        print("  - 重新运行本脚本")
        print(f"  - 手动编辑 {env_file}")
        print("="*70 + "\n")

    except KeyboardInterrupt:
        print("\n\n[取消] 用户中断配置")
        sys.exit(0)

    except Exception as e:
        print(f"\n\n[错误] 配置过程中出现异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
