"""
完整工作流测试脚本 - 带详细日志记录
支持完整的 Truss Agent 工作流测试，保存所有日志和结果
"""
import sys
from pathlib import Path
from datetime import datetime
import json
import traceback
import importlib

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# 强制清除模块缓存，确保使用最新代码
modules_to_reload = [
    'agents.diagnosis_node',
    'agents.hybrid_optimization_node',
    'agents.optimization_node',
    'tools.cad_tool',
    'workflows.graph'
]
for module_name in modules_to_reload:
    if module_name in sys.modules:
        del sys.modules[module_name]
        print(f"[RELOAD] 清除模块缓存: {module_name}")

from workflows.state import create_initial_state
from workflows.graph import create_truss_design_workflow
from config import OUTPUT_PATH, DEFAULT_TRUSS_PARAMS
from utils.material_calculator import MaterialCalculator


class WorkflowTestLogger:
    """工作流测试日志记录器"""

    def __init__(self, test_name="full_workflow_test"):
        """初始化日志记录器"""
        self.test_name = test_name
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.start_time = datetime.now()

        # 创建日志目录
        self.log_dir = OUTPUT_PATH / "test_logs" / f"{test_name}_{self.timestamp}"
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # 日志文件路径
        self.main_log = self.log_dir / "workflow_main.log"
        self.console_log = self.log_dir / "console_output.log"
        self.state_log = self.log_dir / "state_history.json"
        self.result_log = self.log_dir / "final_result.json"
        self.error_log = self.log_dir / "errors.log"

        # 日志缓冲
        self.logs = []
        self.console_outputs = []
        self.state_history = []
        self.errors = []

        self.log("[INFO] ========================================")
        self.log(f"[INFO] 测试开始: {test_name}")
        self.log(f"[INFO] 时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.log(f"[INFO] 日志目录: {self.log_dir}")
        self.log("[INFO] ========================================")

    def log(self, message, level="INFO"):
        """记录日志到主日志文件"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_entry = f"[{timestamp}] [{level}] {message}"

        # 控制台输出
        print(log_entry)

        # 缓冲区
        self.logs.append(log_entry)

        # 实时写入主日志文件
        with open(self.main_log, 'a', encoding='utf-8') as f:
            f.write(log_entry + "\n")

    def log_console(self, message):
        """记录控制台输出（不带时间戳）"""
        try:
            print(message)
        except UnicodeEncodeError:
            # Windows GBK编码问题：尝试使用ASCII安全打印
            try:
                print(message.encode('ascii', 'replace').decode('ascii'))
            except:
                print(message.encode('gbk', 'replace').decode('gbk'))

        self.console_outputs.append(message)

        # 实时写入控制台日志
        with open(self.console_log, 'a', encoding='utf-8') as f:
            f.write(message + "\n")

    def log_error(self, error_message, exception=None):
        """记录错误"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        error_entry = {
            "timestamp": timestamp,
            "message": error_message,
            "traceback": traceback.format_exc() if exception else None
        }

        self.errors.append(error_entry)
        self.log(f"[ERROR] {error_message}", level="ERROR")

        # 写入错误日志
        with open(self.error_log, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {error_message}\n")
            if exception:
                f.write(traceback.format_exc())
                f.write("\n" + "="*70 + "\n")

    def save_state(self, state, phase_name):
        """保存状态快照"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 创建可序列化的状态副本
        serializable_state = {}
        for key, value in state.items():
            try:
                json.dumps(value)  # 测试是否可序列化
                serializable_state[key] = value
            except (TypeError, ValueError):
                serializable_state[key] = str(value)  # 转为字符串

        state_snapshot = {
            "timestamp": timestamp,
            "phase": phase_name,
            "state": serializable_state
        }

        self.state_history.append(state_snapshot)

        # 实时写入状态历史
        with open(self.state_log, 'w', encoding='utf-8') as f:
            json.dump({
                "test_name": self.test_name,
                "start_time": self.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "state_history": self.state_history
            }, f, indent=2, ensure_ascii=False)

        self.log(f"[STATE] 已保存状态快照: {phase_name}")

    def save_final_result(self, final_state, success=True):
        """保存最终结果"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()

        # 创建可序列化的最终状态
        serializable_state = {}
        for key, value in final_state.items():
            try:
                json.dumps(value)
                serializable_state[key] = value
            except (TypeError, ValueError):
                serializable_state[key] = str(value)

        result = {
            "test_name": self.test_name,
            "timestamp": self.timestamp,
            "start_time": self.start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_seconds": duration,
            "success": success,
            "final_state": serializable_state,
            "errors": self.errors,
            "log_files": {
                "main_log": str(self.main_log),
                "console_log": str(self.console_log),
                "state_log": str(self.state_log),
                "error_log": str(self.error_log)
            }
        }

        # 保存最终结果
        with open(self.result_log, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        self.log(f"[INFO] 测试耗时: {duration:.2f} 秒")
        self.log(f"[INFO] 测试状态: {'成功' if success else '失败'}")
        self.log(f"[INFO] 最终结果已保存: {self.result_log}")

    def finish(self):
        """完成测试"""
        self.log("[INFO] ========================================")
        self.log("[INFO] 测试完成")
        self.log(f"[INFO] 日志文件:")
        self.log(f"[INFO]   - 主日志: {self.main_log}")
        self.log(f"[INFO]   - 控制台: {self.console_log}")
        self.log(f"[INFO]   - 状态历史: {self.state_log}")
        self.log(f"[INFO]   - 最终结果: {self.result_log}")
        if self.errors:
            self.log(f"[INFO]   - 错误日志: {self.error_log}")
        self.log("[INFO] ========================================")


def print_banner(logger):
    """打印欢迎横幅"""
    banner = """
######################################################################
#                                                                    #
#                    Truss Agent - 完整工作流测试                    #
#                                                                    #
######################################################################

测试内容:
  1. 自然语言理解 (NLU - DeepSeek/通义千问)
  2. Ansys 结构分析
  3. 结果验证
  4. 智能诊断
  5. 参数优化
  6. CAD 图纸生成

特性:
  - 完整日志记录
  - 状态快照保存
  - 错误追踪
  - 详细报告
"""
    logger.log_console(banner)


def get_test_input(logger):
    """获取测试输入"""
    logger.log_console("\n" + "="*70)
    logger.log_console("  请选择测试模式")
    logger.log_console("="*70)

    logger.log_console("\n测试模式:")
    logger.log_console("  1. 使用默认参数 (快速测试)")
    logger.log_console("  2. 自然语言输入 (测试 NLU)")
    logger.log_console("  3. 手动输入参数 (精确控制)")

    choice = input("\n请选择 (1-3) [1]: ").strip() or "1"
    logger.log(f"[INPUT] 用户选择模式: {choice}")

    if choice == "1":
        # 使用默认参数
        logger.log_console("\n使用默认参数:")
        for key, value in DEFAULT_TRUSS_PARAMS.items():
            logger.log_console(f"  {key}: {value}")

        truss_params = DEFAULT_TRUSS_PARAMS.copy()
        use_nlu = False
        user_query = None

    elif choice == "2":
        # 自然语言输入
        logger.log_console("\n请输入自然语言描述:")
        logger.log_console("示例: '设计一个跨度24米的厂房桁架，承受屋面荷载3kN/m^2'")
        logger.log_console("示例: '设计一个跨度12米、高度3米的平面桁架'")
        logger.log_console("")
        logger.log_console("[提示] 请使用ASCII字符输入:")
        logger.log_console("  推荐: kN/m^2  (使用 ^2 表示平方)")
        logger.log_console("  避免: kN/m[2]  (避免使用特殊字符)")
        logger.log_console("  推荐: kN/m^3  (使用 ^3 表示立方)")
        logger.log_console("  避免: kN/m[3]  (避免使用特殊字符)")

        user_query = input("\n> ").strip()
        logger.log(f"[INPUT] 用户输入: {user_query}")

        truss_params = None  # 将由 NLU 解析
        use_nlu = True

    else:
        # 手动输入参数
        logger.log_console("\n请输入桁架参数:")

        truss_type = input("  桁架类型 (plane/simple/bridge/roof) [plane]: ").strip() or "plane"
        span = input("  跨度 (mm) [24000]: ").strip()
        span = float(span) if span else 24000
        height = input("  高度 (mm) [6000]: ").strip()
        height = float(height) if height else 6000
        segments = input("  节间数 [8]: ").strip()
        segments = int(segments) if segments else 8
        vertical_load = input("  竖向荷载 (N) [432000]: ").strip()
        vertical_load = float(vertical_load) if vertical_load else 432000

        truss_params = DEFAULT_TRUSS_PARAMS.copy()
        truss_params.update({
            'truss_type': truss_type,
            'span': span,
            'height': height,
            'segments': segments,
            'loads': {'vertical_load': vertical_load}
        })

        logger.log(f"[INPUT] 手动参数: {truss_params}")
        use_nlu = False
        user_query = None

    return {
        'truss_params': truss_params,
        'user_query': user_query,
        'use_nlu': use_nlu
    }


def run_workflow(logger, test_input):
    """运行完整工作流"""
    try:
        logger.log("[WORKFLOW] ========================================")
        logger.log("[WORKFLOW] 开始执行工作流")
        logger.log("[WORKFLOW] ========================================")

        # 创建工作流
        logger.log("[WORKFLOW] 创建工作流图...")
        workflow = create_truss_design_workflow()
        logger.log("[WORKFLOW] 工作流图创建成功")

        # 创建CAD输出目录（在日志目录下）
        cad_output_dir = logger.log_dir / "cad_output"
        cad_output_dir.mkdir(parents=True, exist_ok=True)  # 确保目录存在
        logger.log(f"[WORKFLOW] CAD输出目录: {cad_output_dir}")

        # 创建初始状态
        logger.log("[WORKFLOW] 创建初始状态...")
        if test_input['use_nlu']:
            initial_state = create_initial_state(
                user_query=test_input['user_query'],
                cad_output_dir=str(cad_output_dir)
            )
            logger.log(f"[WORKFLOW] 初始状态 (NLU模式): user_query = '{test_input['user_query']}'")
        else:
            initial_state = create_initial_state(
                truss_params=test_input['truss_params'],
                cad_output_dir=str(cad_output_dir)
            )
            logger.log(f"[WORKFLOW] 初始状态 (参数模式): {test_input['truss_params']}")

        logger.save_state(initial_state, "INITIAL")

        # 执行工作流
        logger.log("[WORKFLOW] ========================================")
        logger.log("[WORKFLOW] 执行工作流...")
        logger.log("[WORKFLOW] ========================================")

        logger.log_console("\n" + "="*70)
        logger.log_console("  工作流执行中...")
        logger.log_console("="*70 + "\n")

        # 配置LangGraph参数（防止死循环）
        config = {
            "recursion_limit": 50,  # 从默认25增加到50（足够8轮优化 + 安全余量）
        }
        logger.log(f"[WORKFLOW] LangGraph配置: recursion_limit={config['recursion_limit']}")

        # 使用流式执行来监控节点执行
        node_count = 0
        max_node_executions = 40  # 安全阈值（应该小于recursion_limit）
        final_state = None

        logger.log("[WORKFLOW] 开始流式执行工作流（监控模式）")

        try:
            for event in workflow.stream(initial_state, config=config):
                node_count += 1

                # 记录节点执行
                logger.log(f"[WORKFLOW] 节点执行 #{node_count}: {list(event.keys())}")

                # 检查是否超过安全阈值
                if node_count >= max_node_executions:
                    logger.log_error(f"[ERROR] 节点执行次数超过安全阈值({max_node_executions})，可能陷入死循环，强制终止")
                    raise RuntimeError(f"工作流执行次数超限: {node_count} > {max_node_executions}")

                # 更新最终状态（取最后一个事件的状态）
                for node_name, node_state in event.items():
                    final_state = node_state

                    # 保存关键阶段的状态快照
                    if node_name in ["nlu", "ansys_analysis", "diagnosis", "optimization", "cad_generation"]:
                        logger.save_state(node_state, f"AFTER_{node_name.upper()}_{node_count}")

            logger.log(f"[WORKFLOW] 工作流执行完成，总节点执行次数: {node_count}")

        except Exception as stream_error:
            logger.log_error(f"流式执行失败: {str(stream_error)}", stream_error)
            # 如果流式执行失败，尝试回退到普通invoke
            logger.log("[WORKFLOW] 尝试回退到普通invoke模式...")
            final_state = workflow.invoke(initial_state, config=config)
            logger.log("[WORKFLOW] 普通invoke模式执行完成")

        if final_state is None:
            raise RuntimeError("工作流执行失败：未获得最终状态")

        logger.save_state(final_state, "FINAL")

        # 检查设计是否失败
        if final_state.get("design_failed", False):
            logger.log("\n" + "=" * 80)
            logger.log("❌ 设计失败：优化无法收敛")
            logger.log("=" * 80)

            failure_summary = final_state.get("failure_summary", {})
            logger.log(f"失败原因: {failure_summary.get('reason', '未知')}")
            logger.log(f"最终应力比: {failure_summary.get('final_stress_ratio', 0):.1%}")
            logger.log(f"最终挠度比: {failure_summary.get('final_displacement_ratio', 0):.1%}")

            iterations = failure_summary.get('iterations_used', 0)
            node_execs = failure_summary.get('node_executions', 0)
            if iterations > 0:
                logger.log(f"使用迭代次数: {iterations}")
            if node_execs > 0:
                logger.log(f"节点执行次数: {node_execs}")

            safety_problems = failure_summary.get('safety_problems', [])
            if safety_problems:
                logger.log(f"\n安全问题列表:")
                for i, problem in enumerate(safety_problems, 1):
                    logger.log(f"  {i}. {problem}")

            logger.log("\n建议:")
            logger.log("1. 检查初始设计参数是否合理（跨度、高度、荷载）")
            logger.log("2. 增加max_iterations设置（当前默认10次）")
            logger.log("3. 检查优化算法是否正常工作")
            logger.log("4. 考虑手动调整设计参数后重试")

            logger.log("\n⚠️  未生成CAD图纸（设计不满足安全规范）")
            logger.log("=" * 80)

            return final_state, False

        # 分析结果
        success = analyze_results(logger, final_state)

        return final_state, success

    except Exception as e:
        logger.log_error(f"工作流执行失败: {str(e)}", e)
        return None, False


def analyze_results(logger, final_state):
    """分析工作流结果"""
    logger.log("[ANALYSIS] ========================================")
    logger.log("[ANALYSIS] 分析工作流结果")
    logger.log("[ANALYSIS] ========================================")

    # 初始化成功标志为False，只有满足所有条件才设为True
    success = False
    has_valid_params = False
    has_analysis = False
    has_cad = False

    # 检查next_action - 如果是error，直接失败
    next_action = final_state.get('next_action', '')
    if next_action == 'error':
        logger.log("[ANALYSIS] 工作流状态: ERROR")
        logger.log("[ANALYSIS] 总体评估: 失败")
        return False

    # 检查是否有错误信息
    if 'error_message' in final_state and final_state['error_message']:
        logger.log_error(f"工作流错误: {final_state['error_message']}")
        logger.log("[ANALYSIS] 总体评估: 失败")
        return False

    # 检查是否有有效的参数（NLU解析或直接输入）
    if 'truss_params' in final_state and final_state['truss_params']:
        params = final_state['truss_params']
        # 检查是否是空字典
        if params and isinstance(params, dict) and len(params) > 0:
            has_valid_params = True
            logger.log("[ANALYSIS] 参数状态: 有效")
        else:
            logger.log("[ANALYSIS] 参数状态: 无效（空参数）")

    # 检查 NLU 结果（如果使用了NLU）
    if 'parsed_input' in final_state and final_state['parsed_input']:
        parsed = final_state['parsed_input']
        logger.log("[ANALYSIS] NLU 解析:")
        logger.log(f"[ANALYSIS]   - 置信度: {parsed.get('confidence', 0)}")
        logger.log(f"[ANALYSIS]   - 参数: {parsed.get('parameters', {})}")

    # 检查 Ansys 结果
    if 'ansys_result' in final_state and final_state['ansys_result']:
        ansys_result = final_state['ansys_result']
        if ansys_result.get('success'):
            has_analysis = True
            logger.log("[ANALYSIS] Ansys 分析: 成功")
            analysis = ansys_result.get('analysis_result', {})
            logger.log(f"[ANALYSIS]   - 最大应力: {analysis.get('max_stress')} MPa")
            logger.log(f"[ANALYSIS]   - 最大位移: {analysis.get('max_displacement')} mm")
            logger.log(f"[ANALYSIS]   - 应力比: {analysis.get('stress_ratio')}")
        else:
            logger.log("[ANALYSIS] Ansys 分析: 失败")
            logger.log_error(f"Ansys 错误: {ansys_result.get('error')}")

    # 检查诊断结果
    if 'diagnosis_result' in final_state and final_state['diagnosis_result']:
        diagnosis = final_state['diagnosis_result']
        logger.log("[ANALYSIS] 诊断结果:")
        logger.log(f"[ANALYSIS]   - 是否合格: {diagnosis.get('is_valid')}")
        logger.log(f"[ANALYSIS]   - 最高严重性: {diagnosis.get('max_severity', 'none')}")
        if diagnosis.get('problems'):
            logger.log(f"[ANALYSIS]   - 问题数量: {len(diagnosis['problems'])}")

    # 检查优化历史
    if 'optimization_history' in final_state and final_state['optimization_history']:
        logger.log("[ANALYSIS] 优化历史:")
        logger.log(f"[ANALYSIS]   - 优化轮次: {len(final_state['optimization_history'])}")
        for idx, opt in enumerate(final_state['optimization_history'], 1):
            logger.log(f"[ANALYSIS]   - 第{idx}轮: {len(opt.get('adjustments', []))} 个调整")

    # 检查 CAD 结果
    if 'cad_result' in final_state and final_state['cad_result']:
        cad_result = final_state['cad_result']
        if cad_result.get('success'):
            has_cad = True
            logger.log("[ANALYSIS] CAD 生成: 成功")
            dwg_files = cad_result.get('dwg_files', [])
            logger.log(f"[ANALYSIS]   - 图纸数量: {len(dwg_files)}")
        else:
            logger.log("[ANALYSIS] CAD 生成: 失败")
            logger.log_error(f"CAD 错误: {cad_result.get('error')}")

    # 判断总体成功：需要有参数、分析和CAD
    if has_valid_params and has_analysis and has_cad:
        success = True
        logger.log("[ANALYSIS] 总体评估: 成功 - 完整工作流执行成功")
    elif has_valid_params and has_analysis:
        # 部分成功：有分析但没有CAD
        success = True
        logger.log("[ANALYSIS] 总体评估: 部分成功 - 分析完成但CAD未生成")
    else:
        logger.log("[ANALYSIS] 总体评估: 失败")
        logger.log(f"[ANALYSIS]   - 有效参数: {has_valid_params}")
        logger.log(f"[ANALYSIS]   - 结构分析: {has_analysis}")
        logger.log(f"[ANALYSIS]   - CAD图纸: {has_cad}")

    return success


def generate_result_summary(logger, final_state, success):
    """生成结果摘要文件"""
    summary_lines = []

    # 标题
    summary_lines.append("="*70)
    summary_lines.append("  桁架结构智能设计 - 最终设计结果")
    summary_lines.append("="*70)
    summary_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    summary_lines.append("")

    # 整体状态
    summary_lines.append("-"*70)
    summary_lines.append("  设计状态")
    summary_lines.append("-"*70)
    if success:
        summary_lines.append("[OK] 设计完成")
    else:
        summary_lines.append("[FAIL] 设计失败")

        # 如果有失败摘要，添加详细信息
        if 'failure_summary' in final_state:
            failure = final_state['failure_summary']
            summary_lines.append(f"失败原因: {failure.get('reason', '未知')}")
            summary_lines.append(f"最终应力比: {failure.get('final_stress_ratio', 0):.1%}")
            summary_lines.append(f"最终挠度比: {failure.get('final_displacement_ratio', 0):.1%}")

            if 'iterations_used' in failure:
                summary_lines.append(f"已使用迭代次数: {failure['iterations_used']}")
            if 'node_executions' in failure:
                summary_lines.append(f"节点执行次数: {failure['node_executions']}")

            summary_lines.append("\n⚠️  设计不满足安全规范，未生成CAD图纸")
    summary_lines.append("")

    # 用户需求回顾
    if 'user_query' in final_state and final_state['user_query']:
        summary_lines.append("-"*70)
        summary_lines.append("  用户需求")
        summary_lines.append("-"*70)
        summary_lines.append(f"{final_state['user_query']}")
        summary_lines.append("")

    # 设计参数
    summary_lines.append("-"*70)
    summary_lines.append("  设计参数")
    summary_lines.append("-"*70)
    if 'truss_params' in final_state and final_state['truss_params']:
        params = final_state['truss_params']
        truss_type = params.get('truss_type', 'N/A')
        truss_type_cn = {
            'plane': '平面桁架',
            'simple': '简单桁架',
            'bridge': '桥梁桁架',
            'roof': '屋顶桁架'
        }.get(truss_type, truss_type)

        # 计算高跨比
        span = params.get('span', 0)
        height = params.get('height', 0)
        height_span_ratio = height / span if span > 0 else 0

        # 判断高跨比是否符合GB 50017规范
        GB_MIN_RATIO = 0.1
        GB_MAX_RATIO = 0.2
        ratio_status = ""
        if height_span_ratio < GB_MIN_RATIO:
            ratio_status = f" [偏低，建议范围 {GB_MIN_RATIO}-{GB_MAX_RATIO}]"
        elif height_span_ratio > GB_MAX_RATIO:
            ratio_status = f" [偏高，建议范围 {GB_MIN_RATIO}-{GB_MAX_RATIO}]"
        else:
            ratio_status = f" [符合 GB 50017-2017 建议范围 {GB_MIN_RATIO}-{GB_MAX_RATIO}]"

        summary_lines.append(f"桁架类型: {truss_type_cn} ({truss_type})")
        summary_lines.append(f"跨度: {params.get('span', 'N/A')} mm ({params.get('span', 0)/1000:.1f} m)")
        summary_lines.append(f"高度: {params.get('height', 'N/A')} mm ({params.get('height', 0)/1000:.2f} m)")
        summary_lines.append(f"高跨比: {height_span_ratio:.3f}{ratio_status}")
        summary_lines.append(f"节间数: {params.get('segments', 'N/A')}")

        # 荷载信息
        if 'loads' in params:
            loads = params['loads']
            v_load = loads.get('vertical_load', 0)
            summary_lines.append(f"竖向荷载: {v_load} N ({v_load/1000:.1f} kN)")

        # 材料信息
        if 'material' in params:
            summary_lines.append(f"材料: {params['material']}")
        if 'section' in params and isinstance(params['section'], dict):
            section = params['section']
            if 'area' in section:
                summary_lines.append(f"截面面积: {section['area']} mm^2")
    else:
        summary_lines.append("[INFO] 无参数信息")
    summary_lines.append("")

    # Phase 6: 材料明细 (新增)
    summary_lines.append("-"*70)
    summary_lines.append("  材料明细")
    summary_lines.append("-"*70)
    if 'truss_params' in final_state and final_state['truss_params']:
        try:
            calc = MaterialCalculator(final_state['truss_params'])
            material_detail = calc.generate_material_detail()

            # 材料信息
            mat = material_detail['material']
            summary_lines.append(f"材料牌号: {mat['name']}")
            summary_lines.append(f"设计标准: {mat['standard']}")
            summary_lines.append(f"屈服强度: {mat['yield_strength']} MPa")
            summary_lines.append(f"抗拉强度: {mat['tensile_strength']} MPa")
            summary_lines.append(f"弹性模量: {mat['elastic_modulus']} MPa")
            summary_lines.append(f"密度: {mat['density']} kg/m^3")
            summary_lines.append("")

            # 杆件截面规格
            sec = material_detail['section']
            summary_lines.append(f"截面类型: 圆管")
            summary_lines.append(f"外径: {sec['outer_diameter']:.1f} mm")
            summary_lines.append(f"壁厚: {sec['thickness']:.1f} mm")
            summary_lines.append(f"截面面积: {sec['area']:.1f} mm^2")
            summary_lines.append(f"惯性矩: {sec['moment_of_inertia']:.1f} mm^4")
            summary_lines.append(f"截面模量: {sec['section_modulus']:.1f} mm^3")
        except Exception as e:
            summary_lines.append(f"[INFO] 材料明细计算失败: {str(e)}")
    else:
        summary_lines.append("[INFO] 无参数信息")
    summary_lines.append("")

    # 结构分析结果
    summary_lines.append("-"*70)
    summary_lines.append("  结构分析结果")
    summary_lines.append("-"*70)
    if 'ansys_result' in final_state and final_state['ansys_result']:
        ansys = final_state['ansys_result']
        if ansys.get('success'):
            analysis = ansys.get('analysis_result', {})

            # 应力
            max_stress = analysis.get('max_stress', 0)
            stress_limit = analysis.get('stress_limit', 215)
            stress_ratio = analysis.get('stress_ratio', 0)
            summary_lines.append(f"最大应力: {max_stress:.2f} MPa")
            summary_lines.append(f"允许应力: {stress_limit:.2f} MPa")
            summary_lines.append(f"应力利用率: {stress_ratio*100:.1f}%")
            summary_lines.append("")

            # 挠度
            max_disp = analysis.get('max_displacement', 0)
            disp_limit = analysis.get('displacement_limit', 0)
            disp_ratio = analysis.get('displacement_ratio', 0)
            summary_lines.append(f"最大位移: {max_disp:.3f} mm")
            summary_lines.append(f"允许位移: {disp_limit:.2f} mm")
            summary_lines.append(f"挠度利用率: {disp_ratio*100:.1f}%")
            summary_lines.append("")

            # 验算结论
            is_valid = analysis.get('is_valid', False)
            if is_valid:
                summary_lines.append("验算结论: [OK] 满足规范要求 (GB 50017-2017)")
            else:
                summary_lines.append("验算结论: [FAIL] 不满足规范要求")
        else:
            summary_lines.append("[ERROR] 结构分析失败")
    else:
        summary_lines.append("[INFO] 无分析结果")
    summary_lines.append("")

    # 优化信息 - 表格化展示
    if 'optimization_history' in final_state and final_state['optimization_history']:
        opt_history = final_state['optimization_history']
        iteration_count = final_state.get('iteration_count', len(opt_history))

        if len(opt_history) > 0:
            summary_lines.append("-"*70)
            summary_lines.append("  优化过程")
            summary_lines.append("-"*70)
            summary_lines.append(f"执行了{iteration_count+1}轮Ansys分析 + {len(opt_history)}轮优化")
            summary_lines.append("")

            # 表格化展示每轮优化的关键参数和结果
            # 表头
            summary_lines.append("| 轮次  | Height (mm)    | Area (mm^2)    | 应力利用率 | 挠度利用率 | 优化类型    |")
            summary_lines.append("|-------|----------------|----------------|-----------|-----------|---------|")

            # 初始状态
            if len(opt_history) > 0:
                first_iter = opt_history[0]
                params_before = first_iter.get('params_before', {})
                diagnosis_before = first_iter.get('diagnosis', {})

                height_before = params_before.get('height', 0)
                section_before = params_before.get('section', {})
                area_before = section_before.get('area', 0) if isinstance(section_before, dict) else 0
                stress_ratio_before = diagnosis_before.get('stress_ratio', 0) * 100
                disp_ratio_before = diagnosis_before.get('displacement_ratio', 0) * 100

                summary_lines.append(f"| 初始  | {height_before:<14.1f} | {area_before:<14.1f} | {stress_ratio_before:>8.1f}% | {disp_ratio_before:>8.1f}% | 初始状态    |")

            # 每轮优化后的状态
            for i, opt_iter in enumerate(opt_history, 1):
                params_after = opt_iter.get('params_after', {})
                adjustments = opt_iter.get('adjustments', [])

                height_after = params_after.get('height', 0)
                section_after = params_after.get('section', {})
                area_after = section_after.get('area', 0) if isinstance(section_after, dict) else 0

                # 获取下一轮的诊断结果,如果是最后一轮则使用final_state中的diagnosis_result
                if i < len(opt_history):
                    next_diagnosis = opt_history[i].get('diagnosis', {})
                else:
                    next_diagnosis = final_state.get('diagnosis_result', {})

                stress_ratio_after = next_diagnosis.get('stress_ratio', 0) * 100
                disp_ratio_after = next_diagnosis.get('displacement_ratio', 0) * 100

                # 判断优化类型
                opt_type = "未知"
                is_valid = next_diagnosis.get('is_valid', False)
                has_opt_potential = next_diagnosis.get('has_optimization_potential', False)

                if is_valid and not has_opt_potential:
                    opt_type = "完成"
                elif is_valid and has_opt_potential:
                    opt_type = "减材优化"
                elif not is_valid:
                    # 检查是增材还是减材
                    has_increase = False
                    has_decrease = False
                    for adj in adjustments:
                        opt_dir = adj.get('optimization_direction', '')
                        if opt_dir == 'increase':
                            has_increase = True
                        elif opt_dir == 'decrease':
                            has_decrease = True

                    if has_increase and has_decrease:
                        opt_type = "增减材混合"
                    elif has_increase:
                        opt_type = "增材优化"
                    elif has_decrease:
                        opt_type = "减材优化"
                    else:
                        opt_type = "参数调整"

                summary_lines.append(f"| 第{i}轮 | {height_after:<14.1f} | {area_after:<14.1f} | {stress_ratio_after:>8.1f}% | {disp_ratio_after:>8.1f}% | {opt_type:<10} |")

            summary_lines.append("")

            # 优化策略总结
            summary_lines.append("优化策略:")

            # 分析最终状态
            final_diagnosis = final_state.get('diagnosis_result', {})
            is_valid = final_diagnosis.get('is_valid', False)
            has_opt_potential = final_diagnosis.get('has_optimization_potential', False)

            if is_valid and not has_opt_potential:
                summary_lines.append("  - 系统识别为\"最优设计\" -> 设计合格且经济")
            elif is_valid and has_opt_potential:
                summary_lines.append("  - 系统识别为\"过度设计\" -> 进行减材优化（经济性优化）")
            elif not is_valid:
                safety_problems = final_diagnosis.get('safety_problems', [])
                if safety_problems:
                    summary_lines.append("  - 系统识别为\"不合格\" -> 进行增材优化（安全性优化）")

            # 参数变化统计
            if len(opt_history) > 0:
                first_params = opt_history[0].get('params_before', {})
                last_params = opt_history[-1].get('params_after', {})

                height_initial = first_params.get('height', 0)
                height_final = last_params.get('height', 0)

                section_initial = first_params.get('section', {})
                section_final = last_params.get('section', {})
                area_initial = section_initial.get('area', 0) if isinstance(section_initial, dict) else 0
                area_final = section_final.get('area', 0) if isinstance(section_final, dict) else 0

                if height_initial > 0:
                    height_change = ((height_final / height_initial) - 1) * 100
                    summary_lines.append(f"  - Height从{height_initial:.1f}mm调整到{height_final:.1f}mm（{'+' if height_change > 0 else ''}{height_change:.1f}%）")

                if area_initial > 0:
                    area_change = ((area_final / area_initial) - 1) * 100
                    summary_lines.append(f"  - Area从{area_initial:.1f}mm^2调整到{area_final:.1f}mm^2（{'+' if area_change > 0 else ''}{area_change:.1f}%）")

            summary_lines.append("")

    # Phase 6: 用钢量与造价 (新增)
    summary_lines.append("-"*70)
    summary_lines.append("  用钢量与造价")
    summary_lines.append("-"*70)
    if 'truss_params' in final_state and final_state['truss_params']:
        try:
            calc = MaterialCalculator(final_state['truss_params'])
            steel_weight = calc.calculate_steel_weight()
            cost_info = calc.estimate_cost(steel_weight)
            member_stats = calc.get_member_statistics()

            # 结构统计
            summary_lines.append(f"结构统计:")
            summary_lines.append(f"  总节点数: {member_stats['total_nodes']} 个")
            summary_lines.append(f"  总杆件数: {member_stats['total_members']} 根")
            if 'upper_chord_count' in member_stats:
                summary_lines.append(f"    - 上弦杆: {member_stats['upper_chord_count']} 根")
                summary_lines.append(f"    - 下弦杆: {member_stats['lower_chord_count']} 根")
                summary_lines.append(f"    - 腹杆: {member_stats['web_count']} 根")
            summary_lines.append("")

            # 用钢量
            summary_lines.append(f"用钢量统计:")
            summary_lines.append(f"  理论用钢量: {steel_weight['theoretical_weight']:.3f} 吨")
            summary_lines.append(f"  考虑损耗({(steel_weight['loss_factor']-1)*100:.0f}%): {steel_weight['total_weight_with_loss']:.3f} 吨")
            summary_lines.append(f"  建筑面积: {steel_weight['building_area']:.2f} m^2")
            summary_lines.append(f"  单位用钢量: {steel_weight['unit_steel_weight']:.2f} kg/m^2")
            summary_lines.append("")

            # 造价估算
            summary_lines.append(f"工程造价估算:")
            summary_lines.append(f"  材料费: {cost_info['material_cost']:,.2f} 元")
            summary_lines.append(f"  加工费: {cost_info['fabrication_cost']:,.2f} 元")
            summary_lines.append(f"  安装费: {cost_info['installation_cost']:,.2f} 元")
            summary_lines.append(f"  涂装费: {cost_info['coating_cost']:,.2f} 元")
            summary_lines.append(f"  综合造价: {cost_info['total_cost']:,.2f} 元")
            summary_lines.append(f"  单位造价: {cost_info['unit_cost']:.2f} 元/m^2")

            # 与初始设计对比（如果有优化历史）
            if 'optimization_history' in final_state and final_state['optimization_history']:
                opt_history = final_state['optimization_history']
                if len(opt_history) > 0:
                    summary_lines.append("")
                    summary_lines.append(f"优化效果:")
                    # 计算初始设计的用钢量
                    initial_params = opt_history[0].get('params_before', {})
                    if initial_params:
                        try:
                            calc_initial = MaterialCalculator(initial_params)
                            steel_initial = calc_initial.calculate_steel_weight()
                            cost_initial = calc_initial.estimate_cost(steel_initial)

                            weight_savings = steel_initial['total_weight_with_loss'] - steel_weight['total_weight_with_loss']
                            weight_savings_pct = (weight_savings / steel_initial['total_weight_with_loss']) * 100
                            cost_savings = cost_initial['total_cost'] - cost_info['total_cost']
                            cost_savings_pct = (cost_savings / cost_initial['total_cost']) * 100

                            if weight_savings > 0:
                                summary_lines.append(f"  用钢量节省: {weight_savings:.3f} 吨 ({weight_savings_pct:+.1f}%)")
                                summary_lines.append(f"  造价节省: {cost_savings:,.2f} 元 ({cost_savings_pct:+.1f}%)")
                            else:
                                summary_lines.append(f"  用钢量增加: {-weight_savings:.3f} 吨 ({weight_savings_pct:+.1f}%)")
                                summary_lines.append(f"  造价增加: {-cost_savings:,.2f} 元 ({cost_savings_pct:+.1f}%)")
                        except:
                            pass

        except Exception as e:
            summary_lines.append(f"[INFO] 用钢量计算失败: {str(e)}")
    else:
        summary_lines.append("[INFO] 无参数信息")
    summary_lines.append("")

    # CAD 图纸
    summary_lines.append("-"*70)
    summary_lines.append("  CAD 图纸")
    summary_lines.append("-"*70)
    if 'cad_result' in final_state and final_state['cad_result']:
        cad = final_state['cad_result']
        if cad.get('success'):
            # CAD工具返回的字段是 dwg_files 而不是 files
            files = cad.get('dwg_files', cad.get('files', []))
            summary_lines.append(f"生成图纸: {len(files)} 个文件")
            if files:
                for file_path in files:
                    file_name = file_path.split('\\')[-1] if '\\' in file_path else file_path.split('/')[-1]
                    summary_lines.append(f"  - {file_name}")
            else:
                summary_lines.append("[INFO] 文件列表为空")
        else:
            summary_lines.append("[ERROR] CAD生成失败")
    else:
        summary_lines.append("[INFO] 无CAD结果")
    summary_lines.append("")

    # 结果文件位置
    summary_lines.append("="*70)
    summary_lines.append("  详细结果文件")
    summary_lines.append("="*70)
    summary_lines.append(f"结果文件夹: {logger.log_dir}")
    summary_lines.append("")
    summary_lines.append("包含文件:")
    summary_lines.append("  - design_summary.txt      (本摘要文件)")
    summary_lines.append("  - workflow_main.log       (详细执行日志)")
    summary_lines.append("  - final_result.json       (完整结果数据)")
    summary_lines.append("  - state_history.json      (状态历史)")

    # CAD文件位置
    if 'cad_output_dir' in final_state and final_state['cad_output_dir']:
        summary_lines.append("  - cad_output/             (CAD图纸文件夹)")

    summary_lines.append("")
    summary_lines.append("="*70)

    # 保存到文件
    summary_file = logger.log_dir / "design_summary.txt"
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(summary_lines))

    logger.log(f"[INFO] 结果摘要已保存: {summary_file}")
    return summary_lines


def print_summary(logger, final_state, success):
    """打印测试总结 - 控制台简要版"""
    # 先生成完整的结果摘要文件
    summary_lines = generate_result_summary(logger, final_state, success)

    # 在控制台显示简要版
    logger.log_console("\n\n" + "="*70)
    logger.log_console("  最终设计结果")
    logger.log_console("="*70)

    # 整体状态
    if success:
        logger.log_console("\n[OK] 设计完成！")
    else:
        logger.log_console("\n[FAIL] 设计失败")

    # 用户需求
    if 'user_query' in final_state and final_state['user_query']:
        logger.log_console(f"\n[需求] {final_state['user_query']}")

    # 关键参数
    logger.log_console("\n[关键参数]")
    if 'truss_params' in final_state and final_state['truss_params']:
        params = final_state['truss_params']
        truss_type = params.get('truss_type', 'N/A')
        truss_type_cn = {
            'plane': '平面桁架',
            'simple': '简单桁架',
            'bridge': '桥梁桁架',
            'roof': '屋顶桁架'
        }.get(truss_type, truss_type)

        # 计算并显示高跨比
        span = params.get('span', 0)
        height = params.get('height', 0)
        height_span_ratio = height / span if span > 0 else 0

        # 判断是否符合规范
        GB_MIN = 0.1
        GB_MAX = 0.2
        ratio_mark = "[OK]" if GB_MIN <= height_span_ratio <= GB_MAX else "[!]"

        logger.log_console(f"  类型: {truss_type_cn}, 跨度: {params.get('span', 0)/1000:.1f}m, 高度: {params.get('height', 0)/1000:.2f}m")
        logger.log_console(f"  高跨比: {height_span_ratio:.3f} {ratio_mark} (GB 50017建议: {GB_MIN}-{GB_MAX})")

    # 关键结果
    logger.log_console("\n[结构性能]")
    if 'ansys_result' in final_state and final_state['ansys_result']:
        ansys = final_state['ansys_result']
        if ansys.get('success'):
            analysis = ansys.get('analysis_result', {})
            max_stress = analysis.get('max_stress', 0)
            stress_ratio = analysis.get('stress_ratio', 0)
            max_disp = analysis.get('max_displacement', 0)
            disp_ratio = analysis.get('displacement_ratio', 0)
            is_valid = analysis.get('is_valid', False)

            logger.log_console(f"  应力: {max_stress:.2f} MPa (利用率 {stress_ratio*100:.1f}%)")
            logger.log_console(f"  位移: {max_disp:.3f} mm (利用率 {disp_ratio*100:.1f}%)")
            logger.log_console(f"  验算: {'[OK] 满足规范' if is_valid else '[FAIL] 不满足规范'}")

    # CAD 结果
    if 'cad_result' in final_state and final_state['cad_result']:
        cad = final_state['cad_result']
        if cad.get('success'):
            # CAD工具返回的字段是 dwg_files 而不是 files
            files = cad.get('dwg_files', cad.get('files', []))
            logger.log_console(f"\n[CAD图纸] 已生成 {len(files)} 个文件")

    # 详细结果位置
    logger.log_console("\n" + "="*70)
    logger.log_console("  详细结果查看")
    logger.log_console("="*70)
    logger.log_console(f"  结果文件夹: {logger.log_dir}")
    logger.log_console(f"  结果摘要: {logger.log_dir / 'design_summary.txt'}")
    logger.log_console("="*70)


def main():
    """主函数"""
    logger = None

    try:
        # 创建日志记录器
        logger = WorkflowTestLogger("full_workflow_test")

        # 打印欢迎横幅
        print_banner(logger)

        # 获取测试输入
        test_input = get_test_input(logger)

        # 确认开始
        logger.log_console("\n" + "="*70)
        confirm = input("确认开始测试? (y/n) [y]: ").strip().lower() or 'y'
        if confirm not in ['y', 'yes']:
            logger.log("[INFO] 用户取消测试")
            logger.finish()
            return

        # 运行工作流
        final_state, success = run_workflow(logger, test_input)

        if final_state:
            # 保存最终结果
            logger.save_final_result(final_state, success)

            # 打印总结
            print_summary(logger, final_state, success)
        else:
            logger.log("[ERROR] 工作流执行失败，未获得最终状态")
            logger.save_final_result({}, False)

        # 完成
        logger.finish()

        # 显示日志位置
        logger.log_console("\n" + "="*70)
        logger.log_console("  所有日志已保存")
        logger.log_console("="*70)
        logger.log_console(f"\n日志目录: {logger.log_dir}")
        logger.log_console(f"\n主要文件:")
        logger.log_console(f"  - 主日志: {logger.main_log.name}")
        logger.log_console(f"  - 控制台: {logger.console_log.name}")
        logger.log_console(f"  - 状态历史: {logger.state_log.name}")
        logger.log_console(f"  - 最终结果: {logger.result_log.name}")
        if logger.errors:
            logger.log_console(f"  - 错误日志: {logger.error_log.name}")
        logger.log_console("\n" + "="*70)

    except KeyboardInterrupt:
        if logger:
            logger.log("[INFO] 测试被用户中断")
            logger.finish()
        print("\n\n测试被用户中断")

    except Exception as e:
        if logger:
            logger.log_error(f"测试失败: {str(e)}", e)
            logger.finish()
        else:
            print(f"\n\n测试失败: {e}")
            traceback.print_exc()


if __name__ == "__main__":
    main()
    input("\n按回车退出...")
