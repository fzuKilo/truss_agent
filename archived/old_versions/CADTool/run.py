
"""
桁架图纸自动生成 - 完整版
程序自动启动AutoCAD
可以自定义所有参数
"""

import sys

# 直接运行主程序
if __name__ == "__main__":
    print("=" * 70)
    print("          桁架图纸自动生成程序")
    print("          程序将自动启动AutoCAD")
    print("=" * 70)

    print("\n提示:")
    print("  - 程序会自动启动AutoCAD（如果未运行）")
    print("  - 启动AutoCAD需要10-15秒，请耐心等待")
    print("  - 所有参数都有默认值，可以直接按回车")
    print("  - 生成过程需要2-3分钟")

    response = input("\n是否继续? (y/n) [默认y]: ").strip().lower()
    if response == 'n':
        print("已取消")
        sys.exit(0)

    # 导入并运行主程序
    try:
        from auto_generate_drawings import main
        main()
    except ImportError as e:
        print(f"\n[ERROR] 导入失败: {e}")
        print("请确保 auto_generate_drawings.py 在同一文件夹")
        input("\n按回车键退出...")
    except KeyboardInterrupt:
        print("\n\n用户中断")
        input("\n按回车键退出...")
    except Exception as e:
        print(f"\n程序异常: {e}")
        import traceback
        traceback.print_exc()
        input("\n按回车键退出...")
