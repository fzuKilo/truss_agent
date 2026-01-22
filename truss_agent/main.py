"""
Truss Agent - Main Entry Point
Agent
"""
import sys
import os
import json
from pathlib import Path
from typing import Dict, Any

#
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.state import create_initial_state
from workflows.graph import create_truss_design_workflow, visualize_workflow
from config import DEFAULT_TRUSS_PARAMS
from utils.error_handler import global_error_handler, TrussAgentError, ErrorCategory, ErrorSeverity


def get_api_key() -> str:
    """
    在程序开始时获取 API Key

    Returns:
        用户输入或确认的 API key
    """
    import getpass

    print("\n" + "="*70)
    print("  API Key 配置")
    print("="*70)

    # 检查环境变量
    env_api_key = os.getenv('DEEPSEEK_API_KEY')

    if env_api_key and env_api_key != 'your_deepseek_api_key_here':
        # 环境变量中有 key，询问是否使用
        print(f"\n检测到环境变量中的 API Key: {env_api_key[:8]}...{env_api_key[-4:]}")
        use_env = input("是否使用环境变量中的 Key? (y/n) [y]: ").strip().lower()

        if use_env in ['', 'y', 'yes']:
            print("[OK] 使用环境变量中的 API Key")
            return env_api_key

    # 提示用户输入
    print("\n请输入您的 DeepSeek API Key")
    print("(如果还没有，请访问 https://platform.deepseek.com/ 获取)")
    print("\n提示: 输入的内容会隐藏显示以保护隐私")
    print("="*70)

    try:
        api_key = getpass.getpass("\n请输入 API Key (或按 Ctrl+C 取消): ").strip()

        if not api_key:
            print("\n[错误] 未输入 API Key，程序无法继续运行")
            sys.exit(1)

        # 基本验证
        if not api_key.startswith('sk-'):
            print("\n[警告] API Key 格式可能不正确 (应该以 'sk-' 开头)")
            confirm = input("是否继续使用此 Key? (y/n): ").strip().lower()
            if confirm not in ['y', 'yes']:
                print("\n[取消] 程序已退出")
                sys.exit(1)

        print("\n[OK] API Key 已接收")
        return api_key

    except KeyboardInterrupt:
        print("\n\n[取消] 用户取消输入，程序已退出")
        sys.exit(1)
    except Exception as e:
        print(f"\n[错误] 输入失败: {e}")
        sys.exit(1)


def print_banner():
    """"""
    print("\n" + "="*70)
    print("  Truss Agent - ")
    print("="*70)
    print(": Phase 1.3 - ")
    print(":  -> Ansys ->  -> CAD")
    print("="*70)


def get_user_input() -> Dict[str, Any]:
    """
    

    Returns:
        
    """
    print("\n" + "="*70)
    print(" ")
    print("="*70)

    # 
    print("\n:")
    print(f"  : {DEFAULT_TRUSS_PARAMS['truss_type']}")
    print(f"  : {DEFAULT_TRUSS_PARAMS['span']} mm")
    print(f"  : {DEFAULT_TRUSS_PARAMS['height']} mm")
    print(f"  : {DEFAULT_TRUSS_PARAMS['segments']}")
    print(f"  : {DEFAULT_TRUSS_PARAMS['width']} mm")

    print("\n:")
    print("  - simple - ")
    print("  - plane - ")
    print("  - bridge - Warren")
    print("  - roof - ")

    # 
    use_default = input("\n? (y/n) [y]: ").strip().lower()

    if use_default in ['', 'y', 'yes']:
        print("\n ")
        return DEFAULT_TRUSS_PARAMS.copy()

    # 
    print("\n:")

    params = DEFAULT_TRUSS_PARAMS.copy()

    # 
    truss_type = input(f"   [{params['truss_type']}]: ").strip()
    if truss_type:
        params['truss_type'] = truss_type

    # 
    span_input = input(f"  (mm) [{params['span']}]: ").strip()
    if span_input:
        params['span'] = float(span_input)

    # 
    height_input = input(f"  (mm) [{params['height']}]: ").strip()
    if height_input:
        params['height'] = float(height_input)

    # 
    segments_input = input(f"   [{params['segments']}]: ").strip()
    if segments_input:
        params['segments'] = int(segments_input)

    # 
    width_input = input(f"  (mm) [{params['width']}]: ").strip()
    if width_input:
        params['width'] = float(width_input)

    # 
    load_input = input(f"  (N) [{params['loads']['vertical_load']}]: ").strip()
    if load_input:
        params['loads']['vertical_load'] = float(load_input)

    print("\n ")

    return params


def print_summary(final_state: Dict[str, Any]):
    """
    

    Args:
        final_state: 
    """
    print("\n" + "="*70)
    print(" ")
    print("="*70)

    # 1. 
    print("\n1. :")
    params = final_state.get("truss_params", {})
    print(f"   : {params.get('truss_type')}")
    print(f"   : {params.get('span')} mm")
    print(f"   : {params.get('height')} mm")
    print(f"   : {params.get('segments')}")

    # 2. Ansys
    print("\n2. Ansys:")
    ansys_result = final_state.get("ansys_result")
    if ansys_result and ansys_result.get("success"):
        analysis = ansys_result.get("analysis_result", {})
        print(f"    ")
        print(f"   : {analysis.get('max_stress')} MPa")
        print(f"   : {analysis.get('max_displacement')} mm")
        print(f"   : {analysis.get('stress_ratio')}")
        print(f"   : {analysis.get('displacement_ratio')}")
        print(f"   APDL: {ansys_result.get('apdl_file')}")
    else:
        print(f"    : {ansys_result.get('error') if ansys_result else ''}")

    # 3. 
    print("\n3. :")
    validation = final_state.get("validation_result")
    if validation:
        if validation.get("is_valid"):
            print("    ")
        else:
            print("    ")
            print("   :")
            for issue in validation.get("issues", []):
                print(f"     - {issue}")
            print("   :")
            for rec in validation.get("recommendations", []):
                print(f"     - {rec}")
    else:
        print("   - ")

    # 4. CAD
    print("\n4. CAD:")
    cad_result = final_state.get("cad_result")
    if cad_result and cad_result.get("success"):
        print(f"    ")
        print(f"   : {len(cad_result.get('dwg_files', []))}")
        print(f"   : {cad_result.get('save_folder')}")
        print("   :")
        for dwg_file in cad_result.get('dwg_files', []):
            print(f"     - {Path(dwg_file).name}")
    else:
        print(f"    : {cad_result.get('error') if cad_result else ''}")

    # 5. 
    print("\n5. :")
    logs = final_state.get("logs", [])
    for idx, log in enumerate(logs, 1):
        print(f"   [{idx}] {log}")

    # 6. 
    error_msg = final_state.get("error_message")
    if error_msg:
        print(f"\n  : {error_msg}")

    print("\n" + "="*70)


def save_results(final_state: Dict[str, Any], output_file: Path):
    """
    JSON

    Args:
        final_state: 
        output_file: 
    """
    try:
        # 
        serializable_state = {}
        for key, value in final_state.items():
            if value is not None:
                serializable_state[key] = value

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_state, f, indent=2, ensure_ascii=False)

        print(f"\n : {output_file}")

    except Exception as e:
        print(f"\n  : {e}")


def main():
    """"""
    try:
        # 1. 优先获取 API Key
        api_key = get_api_key()
        # 设置到环境变量，供后续 LLMClient 使用
        os.environ['DEEPSEEK_API_KEY'] = api_key

        # 2. 显示横幅
        print_banner()

        # 3. 获取用户输入
        truss_params = get_user_input()

        # 4. 可选：显示工作流图
        print("\n? (y/n) [n]: ", end='')
        show_flow = input().strip().lower()
        if show_flow in ['y', 'yes']:
            visualize_workflow()

        # 5. 创建工作流
        print("\n" + "="*70)
        print(" ")
        print("="*70)

        workflow = create_truss_design_workflow()

        # 6. 创建初始状态
        initial_state = create_initial_state(truss_params)

        # 7. 执行工作流（带异常处理）
        print("\n" + "="*70)
        print("  开始执行工作流")
        print("="*70)

        try:
            final_state = workflow.invoke(initial_state)

            # 检查工作流是否因错误终止
            if final_state.get("error"):
                print("\n" + "="*70)
                print("[警告] 工作流因错误终止")
                print("="*70)
                print(f"错误信息: {final_state.get('error')}")

                # 显示错误详情
                if final_state.get("error_details"):
                    print("\n错误详情:")
                    error_details = final_state["error_details"]
                    print(f"  类别: {error_details.get('category', 'UNKNOWN')}")
                    print(f"  严重程度: {error_details.get('severity', 'UNKNOWN')}")
                    if error_details.get("suggestions"):
                        print("\n建议:")
                        for suggestion in error_details["suggestions"]:
                            print(f"  - {suggestion}")

        except KeyboardInterrupt:
            # 用户中断
            print("\n\n[中断] 用户中断执行")

            # 记录中断
            interrupt_error = TrussAgentError(
                message="用户中断工作流执行",
                category=ErrorCategory.WORKFLOW_ERROR,
                severity=ErrorSeverity.WARNING,
                recoverable=False,
                suggestions=["工作流已安全停止", "可以重新运行程序"],
                details={"interrupted_at": "workflow_execution"}
            )
            global_error_handler.handle_error(interrupt_error, "Workflow Execution - User Interrupt")

            return None

        except Exception as e:
            # 未预期的工作流级异常
            print(f"\n\n[严重错误] 工作流执行失败: {e}")

            # 创建工作流执行错误
            workflow_exec_error = TrussAgentError(
                message=f"工作流执行过程中发生严重错误: {str(e)}",
                category=ErrorCategory.WORKFLOW_ERROR,
                severity=ErrorSeverity.CRITICAL,
                recoverable=False,
                suggestions=[
                    "检查工作流配置",
                    "验证所有依赖项已正确安装",
                    "查看完整错误堆栈",
                    "检查LangGraph版本兼容性"
                ],
                details={
                    "exception_type": type(e).__name__,
                    "initial_state_keys": list(initial_state.keys())
                }
            )

            # 使用全局错误处理器
            handled_result = global_error_handler.handle_error(
                workflow_exec_error,
                "Workflow Execution",
                state=initial_state
            )

            # 创建错误状态返回
            final_state = initial_state.copy()
            final_state["error"] = str(e)
            final_state["error_details"] = handled_result.get("error", {})
            final_state["next_action"] = "error"
            final_state["workflow_failed"] = True

            # 打印堆栈跟踪
            import traceback
            print("\n完整错误堆栈:")
            traceback.print_exc()

        # 8. 显示结果摘要
        print_summary(final_state)

        # 9. 保存结果
        from config import OUTPUT_PATH
        output_file = OUTPUT_PATH / f"result_{truss_params['truss_type']}.json"
        save_results(final_state, output_file)

        # 10. 显示错误统计
        error_stats = global_error_handler.get_statistics()
        if error_stats["total_errors"] > 0:
            print("\n" + "="*70)
            print("[错误统计]")
            print("="*70)
            print(f"总错误数: {error_stats['total_errors']}")
            print(f"错误分类:")
            for category, count in error_stats["by_category"].items():
                print(f"  - {category}: {count}")
            print(f"严重程度分布:")
            for severity, count in error_stats["by_severity"].items():
                print(f"  - {severity}: {count}")

        print("\n" + "="*70)
        print(" 执行完成")
        print("="*70)

        return final_state

    except KeyboardInterrupt:
        print("\n\n[中断] 程序被用户中断")
        return None

    except Exception as e:
        print(f"\n\n[严重错误] 程序执行失败: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    final_state = main()

    # 
    input("\n...")
