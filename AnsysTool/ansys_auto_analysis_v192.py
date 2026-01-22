"""
Ansys自动化分析工具 - Ansys 19.2 兼容版本
功能：自动导入APDL脚本文件到Ansys中执行建模计算，并保存位移云图
支持Ansys 19.2及更高版本
不依赖PyMAPDL，直接调用Ansys MAPDL命令行
"""

import os
import sys
import subprocess
from pathlib import Path
import time
import shutil


class AnsysAutoAnalysisV192:
    """Ansys自动化分析类 - 适用于Ansys 19.2"""

    def __init__(self, apdl_file_path):
        """
        初始化
        Args:
            apdl_file_path: APDL脚本文件路径（.txt文件）
        """
        self.apdl_file = Path(apdl_file_path)
        self.ansys_exe = None

        # 创建结果输出目录（使用有意义的名称）
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        result_folder_name = f"{self.apdl_file.stem}_results_{timestamp}"
        self.output_dir = self.apdl_file.parent / result_folder_name
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 工作目录（临时文件）
        self.working_dir = self.output_dir / "ansys_temp"

        if not self.apdl_file.exists():
            raise FileNotFoundError(f"APDL脚本文件不存在: {self.apdl_file}")

    def find_ansys_executable(self):
        """查找Ansys MAPDL可执行文件"""
        print("正在查找Ansys安装路径...")

        # Ansys 19.2常见安装路径
        possible_paths = [
            r"C:\Program Files\ANSYS Inc\v192\ansys\bin\winx64\ANSYS192.exe",
            r"C:\Program Files\ANSYS Inc\v192\ansys\bin\win64\ANSYS192.exe",
            r"C:\Program Files (x86)\ANSYS Inc\v192\ansys\bin\winx64\ANSYS192.exe",
            r"D:\Program Files\ANSYS Inc\v192\ansys\bin\winx64\ANSYS192.exe",
            r"E:\ANSYS Inc\v192\ansys\bin\winx64\ANSYS192.exe",
        ]

        # 检查路径
        for path in possible_paths:
            if os.path.exists(path):
                print(f"✓ 找到Ansys: {path}")
                self.ansys_exe = path
                return True

        # 尝试从环境变量查找
        ansys_root = os.environ.get('ANSYS_ROOT')
        if ansys_root:
            exe_path = Path(ansys_root) / "ansys" / "bin" / "winx64" / "ANSYS192.exe"
            if exe_path.exists():
                print(f"✓ 找到Ansys: {exe_path}")
                self.ansys_exe = str(exe_path)
                return True

        print("✗ 未找到Ansys 19.2安装")
        return False

    def create_batch_script(self):
        """创建增强的APDL脚本，包含后处理和保存云图命令"""
        print("正在创建增强的APDL脚本...")

        # 创建工作目录（如果不存在）
        self.working_dir.mkdir(parents=True, exist_ok=True)

        # 读取原始APDL脚本
        with open(self.apdl_file, 'r', encoding='utf-8') as f:
            original_script = f.read()

        # 简单策略：找到求解部分的FINISH后，删除后面所有内容，添加我们的后处理
        lines = original_script.split('\n')
        keep_lines = []
        in_solution = False
        solution_finished = False

        for line in lines:
            stripped = line.strip().upper()

            # 始终添加当前行（在break之前）
            keep_lines.append(line)

            # 检测进入求解部分
            if '/SOLUTION' in stripped:
                in_solution = True
            # 检测求解部分结束（FINISH在/SOLUTION之后，且不是注释）
            elif in_solution and 'FINISH' in stripped:
                # 检查FINISH前面是否有注释符号
                finish_pos = line.upper().find('FINISH')
                if finish_pos >= 0:
                    before_finish = line[:finish_pos]
                    # 如果FINISH前没有!，说明这是有效的FINISH命令
                    if '!' not in before_finish:
                        solution_finished = True
                        break  # 找到求解后的FINISH，停止读取

        # 如果没有找到求解部分的FINISH，使用全部原始脚本
        if not solution_finished:
            print("⚠ 警告：未找到求解部分的FINISH命令，使用完整脚本")
            keep_lines = lines

        # 重新组合脚本
        base_script = '\n'.join(keep_lines).rstrip()

        # 创建增强的脚本，添加我们的后处理和保存命令
        enhanced_script = base_script + """

! ============================================================
! 增强的后处理 - 保存位移云图和数据
! ============================================================

/POST1
SET,LAST

! 设置图形选项
/GRAPHICS,POWER
/CMAP,_TEMPCMAP_,CMP,,SAVE
/RGB,INDEX,100,100,100,0
/RGB,INDEX,80,80,80,13
/RGB,INDEX,60,60,60,14
/RGB,INDEX,0,0,0,15
/REPLOT

! 保存总位移云图
/SHOW,PNG
/GFILE,1200
PLNSOL,U,SUM,0,1.0
/SHOW,CLOSE

! 保存Y方向位移云图
/SHOW,PNG
/GFILE,1200
PLNSOL,U,Y,0,1.0
/SHOW,CLOSE

! 保存等效应力云图（Von Mises应力）
/SHOW,PNG
/GFILE,1200
PLNSOL,S,EQV,0,1.0
/SHOW,CLOSE

! 保存轴向应力云图
/SHOW,PNG
/GFILE,1200
ETABLE,AXIAL_S,LS,1
PLETAB,AXIAL_S,AVG
/SHOW,CLOSE

! 保存位移数据到文本文件
/OUTPUT,displacement_data,txt
PRNSOL,U,COMP
/OUTPUT

! 保存反力数据
/OUTPUT,reactions,txt
PRRSOL,F
/OUTPUT

! 保存应力数据
/OUTPUT,stress_data,txt
PRNSOL,S,COMP
/OUTPUT

! 保存应变数据
/OUTPUT,strain_data,txt
PRNSOL,EPTO,COMP
/OUTPUT

! 提取并保存单元结果（针对桁架/梁单元）
ETABLE,AXIAL_S,LS,1
ETABLE,AXIAL_F,SMISC,1
ETABLE,AXIAL_STRAIN,LEPEL,1

! 保存单元应力应变表
/OUTPUT,element_stress_strain,txt
PRETAB,AXIAL_S,AXIAL_F,AXIAL_STRAIN
/OUTPUT

! 单独保存轴向力数据（保持向后兼容）
/OUTPUT,axial_forces,txt
PRETAB,AXIAL_F
/OUTPUT

FINISH

! 保存数据库
SAVE

! 退出
/EXIT,NOSAVE

"""

        # 保存增强的脚本
        enhanced_file = self.working_dir / "enhanced_script.txt"
        with open(enhanced_file, 'w', encoding='utf-8') as f:
            f.write(enhanced_script)

        print(f"✓ 增强脚本已创建: {enhanced_file.name}")
        return enhanced_file

    def parse_and_report_errors(self):
        """解析并报告Ansys错误"""
        try:
            from ansys_error_parser import parse_ansys_errors

            jobname = self.apdl_file.stem
            error_file = self.working_dir / f"{jobname}.err"
            output_file = self.working_dir / f"{jobname}_output.txt"

            print("\n正在解析Ansys错误日志...")
            parser = parse_ansys_errors(error_file, output_file)

            if parser.has_errors():
                report = parser.generate_user_report()
                if report:
                    print("\n" + report)

                    # 保存错误报告到输出目录
                    report_file = self.output_dir / f"{jobname}_error_report.txt"
                    with open(report_file, 'w', encoding='utf-8') as f:
                        f.write(report)
                    print(f"\n详细错误报告已保存: {report_file.name}")
            else:
                print("\n未在错误日志中发现明确的错误信息")

        except ImportError:
            print("\n⚠ 警告：未找到ansys_error_parser模块，无法解析错误")
            print("  提示：确保ansys_error_parser.py在同一目录下")
        except Exception as e:
            print(f"\n⚠ 解析错误日志时出错: {str(e)}")

    def run_ansys_batch(self, script_file):
        """以批处理模式运行Ansys"""
        print("\n正在以批处理模式运行Ansys...")
        print("这可能需要几分钟，请耐心等待...")
        print("-" * 60)

        # 确保工作目录存在（已在create_batch_script中创建，这里再次确认）
        self.working_dir.mkdir(parents=True, exist_ok=True)

        # Ansys批处理命令参数
        # -b: 批处理模式
        # -i: 输入文件
        # -o: 输出文件
        # -np: 处理器数量
        jobname = self.apdl_file.stem
        output_file = self.working_dir / f"{jobname}_output.txt"

        # 使用绝对路径
        script_abs = script_file.absolute()
        output_abs = output_file.absolute()
        workdir_abs = self.working_dir.absolute()

        # Ansys 19.2 批处理模式命令格式
        # 注意：-b 后面直接跟参数，不使用 -i
        cmd = [
            str(self.ansys_exe),
            "-b", "-p", "ansys",  # 批处理模式
            "-i", str(script_abs),  # 输入文件
            "-o", str(output_abs),  # 输出文件
            "-dir", str(workdir_abs),  # 工作目录
            "-j", jobname,  # 作业名称
            "-np", "2",  # 使用2个处理器
            "-s", "noread"  # 不读取start.ans（关键！）
        ]

        print(f"执行命令:")
        print(f"  Ansys: {self.ansys_exe}")
        print(f"  输入文件: {script_abs}")
        print(f"  输出文件: {output_abs}")
        print(f"  工作目录: {workdir_abs}")
        print(f"  作业名称: {jobname}")
        print()

        # 验证输入文件存在
        if not script_abs.exists():
            print(f"✗ 错误：输入文件不存在: {script_abs}")
            return False

        try:
            # 运行Ansys
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(workdir_abs),
                text=True
            )

            # 等待完成
            stdout, stderr = process.communicate()

            if process.returncode == 0:
                print("✓ Ansys执行完成")
                return True
            else:
                print(f"✗ Ansys执行失败 (返回码: {process.returncode})")
                if stderr:
                    print(f"错误信息: {stderr}")

                # 解析错误日志
                self.parse_and_report_errors()
                return False

        except Exception as e:
            print(f"✗ 运行Ansys时出错: {str(e)}")
            return False

    def collect_results(self):
        """收集并整理结果文件"""
        print("\n正在收集结果文件...")
        print("-" * 60)

        jobname = self.apdl_file.stem
        found_files = []

        # 查找PNG图片
        png_files = sorted(list(self.working_dir.glob("*.png")))
        png_count = 0
        for png_file in png_files:
            # 重命名并移动到输出目录
            new_name = f"{jobname}_{png_file.name}"
            dest = self.output_dir / new_name
            shutil.copy2(png_file, dest)

            # 根据顺序标识云图类型
            if png_count == 0:
                print(f"✓ 总位移云图: {new_name}")
            elif png_count == 1:
                print(f"✓ Y向位移云图: {new_name}")
            elif png_count == 2:
                print(f"✓ Von Mises应力云图: {new_name}")
            elif png_count == 3:
                print(f"✓ 轴向应力云图: {new_name}")
            else:
                print(f"✓ 云图: {new_name}")

            found_files.append(dest)
            png_count += 1

        # 查找文本结果文件
        txt_patterns = [
            "displacement_data.txt",
            "reactions.txt",
            "stress_data.txt",
            "strain_data.txt",
            "element_stress_strain.txt",
            "axial_forces.txt"
        ]

        for pattern in txt_patterns:
            txt_files = list(self.working_dir.glob(pattern))
            for txt_file in txt_files:
                new_name = f"{jobname}_{txt_file.name}"
                dest = self.output_dir / new_name
                shutil.copy2(txt_file, dest)
                print(f"✓ 结果数据: {new_name}")
                found_files.append(dest)

        # 复制输出日志
        output_log = self.working_dir / f"{jobname}_output.txt"
        if output_log.exists():
            dest = self.output_dir / f"{jobname}_ansys_output.txt"
            shutil.copy2(output_log, dest)
            print(f"✓ Ansys输出日志: {dest.name}")
            found_files.append(dest)

        if found_files:
            print(f"\n共收集 {len(found_files)} 个结果文件")
            return True
        else:
            print("\n⚠ 未找到结果文件")
            return False

    def cleanup(self, keep_workdir=False):
        """清理临时文件"""
        if not keep_workdir and self.working_dir.exists():
            try:
                print("\n正在清理临时文件...")
                shutil.rmtree(self.working_dir)
                print("✓ 临时文件已清理")
            except Exception as e:
                print(f"⚠ 清理临时文件时出错: {str(e)}")

    def run_analysis(self, keep_workdir=False):
        """运行完整分析流程"""
        try:
            print(f"\n{'='*60}")
            print(f"Ansys自动化分析工具 - v19.2兼容版")
            print(f"{'='*60}")
            print(f"APDL脚本文件: {self.apdl_file.name}")
            print(f"输出目录: {self.output_dir}")
            print(f"{'='*60}\n")

            # 步骤1: 查找Ansys
            print("步骤 1: 查找Ansys安装")
            if not self.find_ansys_executable():
                print("\n请手动指定Ansys可执行文件路径：")
                manual_path = input("Ansys路径 (或按Enter跳过): ").strip()
                if manual_path and os.path.exists(manual_path):
                    self.ansys_exe = manual_path
                    print(f"✓ 使用路径: {manual_path}")
                else:
                    print("✗ 无法继续，未找到Ansys")
                    return False

            # 步骤2: 创建增强的APDL脚本
            print("\n步骤 2: 准备APDL脚本")
            enhanced_script = self.create_batch_script()

            # 步骤3: 运行Ansys批处理
            print("\n步骤 3: 运行Ansys批处理分析")
            if not self.run_ansys_batch(enhanced_script):
                print("\n分析过程中出现问题，请检查Ansys输出日志")
                return False

            # 步骤4: 收集结果
            print("\n步骤 4: 收集结果文件")
            if not self.collect_results():
                print("\n⚠ 结果收集可能不完整")

            # 清理临时文件
            if not keep_workdir:
                self.cleanup()
            else:
                print(f"\n⚠ 临时工作目录保留在: {self.working_dir}")

            print(f"\n{'='*60}")
            print("✓ 分析完成！")
            print(f"{'='*60}")
            print("\n生成的文件:")
            print(f"  📊 云图文件 (PNG格式) - 4张")
            print(f"     • 总位移云图")
            print(f"     • Y方向位移云图")
            print(f"     • Von Mises应力云图 ⭐新增")
            print(f"     • 轴向应力云图 ⭐新增")
            print(f"\n  📄 数据文件 (TXT格式)")
            print(f"     • 位移数据 (*_displacement_data.txt)")
            print(f"     • 反力数据 (*_reactions.txt)")
            print(f"     • 应力数据 (*_stress_data.txt) ⭐新增")
            print(f"     • 应变数据 (*_strain_data.txt) ⭐新增")
            print(f"     • 单元应力应变表 (*_element_stress_strain.txt) ⭐新增")
            print(f"     • 轴向力数据 (*_axial_forces.txt)")
            print(f"     • Ansys输出日志 (*_ansys_output.txt)")
            print(f"\n📁 所有结果已保存至:")
            print(f"   {self.output_dir}")
            print(f"{'='*60}\n")

            return True

        except Exception as e:
            print(f"\n✗ 错误: {str(e)}")
            import traceback
            traceback.print_exc()
            return False


def find_apdl_scripts(directory):
    """在指定目录查找APDL脚本文件"""
    scripts = list(Path(directory).glob('truss_*.txt'))
    scripts = [s for s in scripts if '_params' not in s.name]
    return scripts


def main():
    """主函数"""
    print("=" * 60)
    print("Ansys自动化分析工具 - v19.2兼容版")
    print("适用于Ansys 19.2及更高版本")
    print("不依赖PyMAPDL，直接调用Ansys命令行")
    print("=" * 60)

    # 获取APDL脚本文件路径
    if len(sys.argv) > 1:
        apdl_file = sys.argv[1]
    else:
        # 在脚本所在目录查找APDL脚本
        script_dir = Path(__file__).parent.resolve()
        current_dir = Path('.')

        print("\n正在搜索APDL脚本文件...")

        # 优先在脚本所在目录查找，其次在当前目录查找
        scripts = find_apdl_scripts(script_dir)
        if not scripts and current_dir.resolve() != script_dir:
            scripts = find_apdl_scripts(current_dir)

        if not scripts:
            print("\n未找到APDL脚本文件！")
            print("\n使用方法:")
            print("  1. 运行 ansys_truss_builder.py 生成APDL脚本")
            print("  2. 然后运行此脚本:")
            print("     python ansys_auto_analysis_v192.py <APDL脚本文件.txt>")
            return

        if len(scripts) > 1:
            print("\n找到多个APDL脚本文件:")
            for i, script in enumerate(scripts, 1):
                print(f"  {i}. {script.name}")
            choice = input(f"\n请选择要执行的脚本 (1-{len(scripts)}): ").strip()
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(scripts):
                    apdl_file = scripts[idx]
                else:
                    print("无效的选择！")
                    return
            except ValueError:
                print("无效的输入！")
                return
        else:
            apdl_file = scripts[0]
            print(f"\n找到APDL脚本: {apdl_file.name}")

    # 检查文件是否存在
    if not os.path.exists(apdl_file):
        print(f"\n错误：文件不存在 - {apdl_file}")
        return

    # 运行分析（默认不保留临时目录）
    try:
        analyzer = AnsysAutoAnalysisV192(apdl_file)
        success = analyzer.run_analysis(keep_workdir=False)

        if success:
            print("\n" + "="*60)
            print("✓✓✓ 分析成功完成！✓✓✓")
            print("="*60)
        else:
            print("\n✗ 分析失败，请检查上述错误信息")

    except Exception as e:
        print(f"\n发生错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
