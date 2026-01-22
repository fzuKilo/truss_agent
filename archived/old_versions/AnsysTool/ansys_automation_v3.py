"""
Ansys自动化工具 v3.0 - 一键式完整流程
功能：整合桁架建模和自动分析，实现一键式Ansys自动化建模计算和输出结果
作者：基于v2.0版本封装
更新日期：2025-11-01
"""

import os
import sys
from pathlib import Path
import time
import io

# 修复Windows命令行中文显示问题（仅在未设置时才修改）
if sys.platform == 'win32':
    try:
        # 检查是否已经设置过UTF-8编码
        if not hasattr(sys.stdout, '_wrapped') and hasattr(sys.stdout, 'buffer'):
            # 标记以避免重复设置
            original_stdout = sys.stdout
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
            sys.stdout._wrapped = True

            original_stderr = sys.stderr
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
            sys.stderr._wrapped = True
    except (AttributeError, ValueError, OSError):
        # 如果stdout已经被修改或不支持buffer属性，则跳过
        pass


class AnsysAutomationV3:
    """Ansys自动化工具 v3.0 - 一键式完整流程"""

    def __init__(self):
        """初始化"""
        # 使用脚本所在目录，而不是硬编码路径
        self.script_dir = Path(__file__).parent.resolve()
        self.apdl_file = None
        self.truss_type = None

    def show_welcome(self):
        """显示欢迎信息"""
        print("=" * 70)
        print("  Ansys自动化工具 v3.0 - 一键式完整流程")
        print("=" * 70)
        print("\n本工具整合以下功能：")
        print("  ✓ 步骤1: 桁架结构建模（自动生成APDL脚本）")
        print("  ✓ 步骤2: Ansys自动分析（建模、求解、后处理）")
        print("  ✓ 步骤3: 结果输出（位移云图、应力云图、数据文件）")
        print("\n只需运行一次，即可完成全部流程！")
        print("=" * 70)
        print()

    def step1_build_model(self):
        """步骤1: 调用桁架建模功能"""
        print("\n" + "=" * 70)
        print("步骤 1/3: 桁架结构建模")
        print("=" * 70)

        # 导入桁架建模模块
        try:
            # 动态导入ansys_truss_builder
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "ansys_truss_builder",
                self.script_dir / "ansys_truss_builder.py"
            )
            builder_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(builder_module)

            # 创建建模器实例
            builder = builder_module.AnsysTrussBuilder()

            # 获取用户需求
            if builder.get_user_requirements():
                print("\n正在生成Ansys桁架建模脚本...")
                builder.save_script()

                # 保存生成的文件路径
                self.truss_type = builder.parameters['truss_type']
                self.apdl_file = self.script_dir / f'truss_{self.truss_type}.txt'

                if self.apdl_file.exists():
                    print(f"\n✓ 步骤1完成！APDL脚本已生成: {self.apdl_file.name}")
                    return True
                else:
                    print("\n✗ 错误：APDL脚本生成失败")
                    return False
            else:
                print("\n✗ 建模过程被取消")
                return False

        except Exception as e:
            print(f"\n✗ 步骤1出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    def step2_run_analysis(self):
        """步骤2: 调用自动分析功能"""
        print("\n" + "=" * 70)
        print("步骤 2/3: Ansys自动分析")
        print("=" * 70)

        if not self.apdl_file or not self.apdl_file.exists():
            print("\n✗ 错误：未找到APDL脚本文件")
            return False

        try:
            # 动态导入自动分析模块
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "ansys_auto_analysis_v192",
                self.script_dir / "ansys_auto_analysis_v192.py"
            )
            analysis_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(analysis_module)

            # 创建分析器实例
            analyzer = analysis_module.AnsysAutoAnalysisV192(str(self.apdl_file))

            # 运行分析
            success = analyzer.run_analysis(keep_workdir=False)

            if success:
                print("\n✓ 步骤2完成！Ansys分析执行成功")
                self.output_dir = analyzer.output_dir
                return True
            else:
                print("\n✗ 步骤2失败：Ansys分析过程出错")

                # 尝试解析错误日志
                self._parse_ansys_errors(analyzer)

                return False

        except Exception as e:
            print(f"\n✗ 步骤2出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    def step3_show_results(self):
        """步骤3: 显示结果总结"""
        print("\n" + "=" * 70)
        print("步骤 3/3: 结果总结")
        print("=" * 70)

        if not hasattr(self, 'output_dir') or not self.output_dir:
            print("\n⚠ 无法访问输出目录")
            return

        print(f"\n✓ 所有结果已保存至:")
        print(f"  {self.output_dir}")
        print()

        # 列出生成的文件
        if self.output_dir.exists():
            all_files = list(self.output_dir.glob("*"))
            if all_files:
                print("📁 生成的文件列表:")
                print()

                # 分类显示
                png_files = [f for f in all_files if f.suffix == '.png']
                txt_files = [f for f in all_files if f.suffix == '.txt']

                if png_files:
                    print("  📊 云图文件 (PNG):")
                    for i, f in enumerate(sorted(png_files), 1):
                        file_size = f.stat().st_size / 1024  # KB
                        print(f"    {i}. {f.name} ({file_size:.1f} KB)")

                if txt_files:
                    print("\n  📄 数据文件 (TXT):")
                    for i, f in enumerate(sorted(txt_files), 1):
                        file_size = f.stat().st_size / 1024  # KB
                        print(f"    {i}. {f.name} ({file_size:.1f} KB)")

                print(f"\n  共生成 {len(all_files)} 个文件")
            else:
                print("⚠ 输出目录为空")
        else:
            print("⚠ 输出目录不存在")

    def _parse_ansys_errors(self, analyzer):
        """解析Ansys错误日志并显示友好的错误报告"""
        try:
            # 导入错误解析器
            from ansys_error_parser import parse_ansys_errors

            # 查找错误文件
            if hasattr(analyzer, 'output_dir') and analyzer.output_dir:
                # 在输出目录查找.err和.out文件
                err_files = list(analyzer.output_dir.glob("*.err"))
                out_files = list(analyzer.output_dir.glob("*_ansys_output.txt"))

                err_file = err_files[0] if err_files else None
                out_file = out_files[0] if out_files else None

                if err_file or out_file:
                    print("\n正在分析错误日志...")
                    parser = parse_ansys_errors(err_file, out_file)

                    if parser.has_errors():
                        report = parser.generate_user_report()
                        if report:
                            print("\n" + report)
                    else:
                        print("\n✓ 错误日志中未发现明确的错误信息")
                        print("  建议检查Ansys输出日志以了解详情")
                else:
                    print("\n⚠ 未找到错误日志文件")
            else:
                print("\n⚠ 无法访问输出目录，无法解析错误")

        except ImportError:
            print("\n⚠ 警告：未找到ansys_error_parser模块")
            print("  提示：确保ansys_error_parser.py在同一目录下")
        except Exception as e:
            print(f"\n⚠ 解析错误日志时出错: {str(e)}")


    def step1_5_validate_script(self):
        """步骤1.5: 验证生成的APDL脚本"""
        print("\n" + "=" * 70)
        print("步骤 1.5/3: APDL脚本验证")
        print("=" * 70)

        if not self.apdl_file or not self.apdl_file.exists():
            print("\n✗ 错误：未找到APDL脚本文件")
            return False

        try:
            # 导入验证器
            from apdl_validator import validate_apdl_file

            print(f"\n正在验证: {self.apdl_file.name}")
            print("-" * 70)

            # 执行验证
            is_valid, validator = validate_apdl_file(self.apdl_file)

            # 显示摘要
            print(f"\n节点数量: {len(validator.nodes)}")
            print(f"单元数量: {len(validator.elements)}")
            print(f"材料定义: {len(validator.materials)}")
            print(f"单元类型: {len(validator.element_types)}")
            print()

            if is_valid:
                print("✓ 步骤1.5完成！APDL脚本验证通过")

                # 显示警告（如果有）
                if validator.warnings:
                    print(f"\n⚠ 发现 {len(validator.warnings)} 个警告:")
                    for i, warning in enumerate(validator.warnings[:3], 1):
                        print(f"  {i}. {warning['message']}")
                    if len(validator.warnings) > 3:
                        print(f"  ... 还有 {len(validator.warnings) - 3} 个警告")

                return True
            else:
                print(f"✗ 验证失败！发现 {len(validator.errors)} 个错误:")
                print("-" * 70)

                # 显示所有错误
                for i, error in enumerate(validator.errors, 1):
                    print(f"\n错误 {i}: {error['message']}")
                    print(f"  建议: {error['suggestion']}")
                    if 'fix_hint' in error:
                        print(f"  提示: {error['fix_hint']}")

                print("\n" + "=" * 70)
                print("建议:")
                print("  1. 检查并修复上述错误")
                print("  2. 调整桁架参数后重新生成脚本")
                print("  3. 运行验证器查看详情: python apdl_validator.py " + self.apdl_file.name)
                print("=" * 70)

                return False

        except ImportError:
            print("\n⚠ 警告：未找到apdl_validator模块，跳过验证")
            print("  提示：确保apdl_validator.py在同一目录下")
            return True
        except Exception as e:
            print(f"\n✗ 验证过程出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    def run(self):
        """运行完整流程"""
        try:
            # 显示欢迎信息
            self.show_welcome()

            # 主循环 - 允许用户在失败后重新设计
            while True:
                # 步骤1: 桁架建模
                if not self.step1_build_model():
                    print("\n流程终止于步骤1")
                    return False

                # 步骤1.5: 验证APDL脚本 (新增)
                validation_result = self.step1_5_validate_script()

                if not validation_result:
                    # 验证失败，提供三个选项
                    print("\n" + "=" * 70)
                    print("APDL脚本验证失败")
                    print("=" * 70)
                    print("\n您可以选择:")
                    print("  1. 重新设计桁架（调整参数后重新开始）")
                    print("  2. 继续执行Ansys分析（不推荐，很可能失败）")
                    print("  3. 退出程序")
                    print()

                    validation_choice = input("请选择 (1=重新设计, 2=继续, 3=退出): ").strip()

                    if validation_choice == '1':
                        # 重新设计
                        print("\n" + "=" * 70)
                        print("重新开始设计流程...")
                        print("=" * 70)
                        print()
                        # 重置状态
                        self.apdl_file = None
                        self.truss_type = None
                        # 继续循环，重新执行步骤1
                        continue
                    elif validation_choice == '2':
                        # 继续执行
                        print("\n⚠ 警告：继续执行很可能会失败")
                        # 不做任何操作，继续往下执行
                    else:
                        # 退出（默认选项，包括3和其他输入）
                        print("\n流程已终止。")
                        return False

                # 只有在验证通过的情况下才询问是否继续
                # 如果验证失败但用户选择继续，则直接执行不再询问
                if validation_result:
                    print("\n" + "-" * 70)
                    continue_choice = input("是否继续执行Ansys分析？(Y/n): ").strip().lower()
                    if continue_choice in ['n', 'no']:
                        print("\n流程已暂停。您可以稍后运行:")
                        print(f"  python ansys_auto_analysis_v192.py {self.apdl_file.name}")
                        return True

                # 步骤2: 自动分析
                analysis_success = self.step2_run_analysis()

                if not analysis_success:
                    # Ansys分析失败，提供重新设计的选项
                    print("\n" + "=" * 70)
                    print("Ansys分析失败")
                    print("=" * 70)
                    print("\n您可以选择:")
                    print("  1. 重新设计桁架（调整参数后重新开始）")
                    print("  2. 退出程序")
                    print()

                    retry_choice = input("请选择 (1=重新设计, 2=退出): ").strip()

                    if retry_choice == '1':
                        print("\n" + "=" * 70)
                        print("重新开始设计流程...")
                        print("=" * 70)
                        print()
                        # 重置文件路径，准备重新生成
                        self.apdl_file = None
                        self.truss_type = None
                        # 继续循环，重新执行步骤1
                        continue
                    else:
                        print("\n流程已终止。")
                        return False

                # 分析成功，跳出循环继续显示结果
                break

            # 步骤3: 显示结果
            self.step3_show_results()

            # 最终总结
            print("\n" + "=" * 70)
            print("✓✓✓ 全部流程完成！✓✓✓")
            print("=" * 70)
            print("\n您已成功完成：")
            print("  ✓ 桁架结构建模")
            print("  ✓ Ansys自动分析")
            print("  ✓ 结果云图和数据生成")
            print("\n感谢使用Ansys自动化工具 v3.0！")
            print("=" * 70)
            print()

            return True

        except KeyboardInterrupt:
            print("\n\n程序被用户中断")
            return False
        except Exception as e:
            print(f"\n✗ 发生错误: {str(e)}")
            import traceback
            traceback.print_exc()
            return False


def main():
    """主函数"""
    # 创建自动化工具实例
    automation = AnsysAutomationV3()

    # 运行完整流程
    automation.run()

    # 等待用户按键后退出
    print()
    input("按Enter键退出...")


if __name__ == "__main__":
    main()
