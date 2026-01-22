"""
LangGraph Nodes for Truss Design Workflow
定义工作流的各个节点
"""
import sys
from pathlib import Path
from typing import Dict, Any

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.state import TrussDesignState, add_log
from tools.ansys_tool import AnsysAnalysisTool
from tools.cad_tool import CADDrawingTool
from config import OUTPUT_PATH, VALIDATION_LIMITS


class TrussDesignNodes:
    """桁架设计工作流节点集合"""

    def __init__(self):
        """初始化节点，创建工具实例"""
        self.ansys_tool = AnsysAnalysisTool(output_dir=OUTPUT_PATH / "ansys")
        self.cad_tool = CADDrawingTool(output_dir=OUTPUT_PATH / "cad")

        print("[OK] 工作流节点初始化完成")

    # ========== Node 1: Ansys分析节点 ==========
    def ansys_analysis_node(self, state: TrussDesignState) -> TrussDesignState:
        """
        Ansys结构分析节点

        功能：
        1. 读取桁架参数
        2. 调用AnsysAnalysisTool进行分析
        3. 更新状态中的分析结果
        4. 设置下一步动作为"validate"

        Args:
            state: 当前工作流状态

        Returns:
            更新后的状态
        """
        print("\n" + "="*70)
        print("[Step 1] 节点1: Ansys结构分析")
        print("="*70)

        state = add_log(state, "开始Ansys分析")

        try:
            # 获取桁架参数
            params = state["truss_params"]
            print(f"\n桁架参数:")
            print(f"  类型: {params.get('truss_type')}")
            print(f"  跨度: {params.get('span')} mm")
            print(f"  高度: {params.get('height')} mm")
            print(f"  节间数: {params.get('segments')}")

            # 执行Ansys分析
            result = self.ansys_tool.run(params)

            # 更新状态
            state["ansys_result"] = result
            state = add_log(state, f"Ansys分析完成: 成功={result['success']}")

            if result["success"]:
                print(f"\n[OK] 分析成功")
                analysis = result["analysis_result"]
                print(f"  最大应力: {analysis['max_stress']} MPa")
                print(f"  最大位移: {analysis['max_displacement']} mm")
                print(f"  应力比: {analysis['stress_ratio']}")
                print(f"  位移比: {analysis['displacement_ratio']}")

                # 判断使用哪个验证节点
                # Phase 3: 使用diagnosis节点（更详细的诊断）
                # Phase 1-2: 使用validate节点（简单验证）
                use_diagnosis = True  # 可以通过配置控制

                if use_diagnosis:
                    state["next_action"] = "diagnose"
                    print("\n[INFO] 将使用Phase 3诊断节点")
                else:
                    state["next_action"] = "validate"
                    print("\n[INFO] 将使用Phase 1-2验证节点")
            else:
                print(f"\n[ERROR] 分析失败: {result.get('error')}")
                state["error_message"] = result.get('error')
                state["next_action"] = "error"
                state = add_log(state, f"分析失败: {result.get('error')}")

        except Exception as e:
            print(f"\n[ERROR] 节点执行出错: {e}")
            state["error_message"] = str(e)
            state["next_action"] = "error"
            state = add_log(state, f"节点执行出错: {e}")
            import traceback
            traceback.print_exc()

        return state

    # ========== Node 2: 结果验证节点 ==========
    def result_validation_node(self, state: TrussDesignState) -> TrussDesignState:
        """
        结果验证节点

        功能：
        1. 检查分析结果是否满足规范要求
        2. 诊断问题（应力超限、挠度过大等）
        3. 给出改进建议（Phase 3使用）
        4. 设置下一步动作

        Args:
            state: 当前工作流状态

        Returns:
            更新后的状态
        """
        print("\n" + "="*70)
        print("[Step 2] 节点2: 结果验证")
        print("="*70)

        state = add_log(state, "开始结果验证")

        try:
            ansys_result = state.get("ansys_result")

            if not ansys_result or not ansys_result.get("success"):
                print("[ERROR] 无有效的分析结果")
                state["validation_result"] = {
                    "is_valid": False,
                    "issues": ["没有有效的分析结果"],
                    "recommendations": []
                }
                state["next_action"] = "error"
                return state

            analysis = ansys_result["analysis_result"]

            # 验证逻辑
            is_valid = analysis.get("is_valid", False)
            issues = []
            recommendations = []

            # 计算允许值
            max_allowed_stress = VALIDATION_LIMITS["max_stress"]
            span = state["truss_params"].get("span", 6000)
            max_allowed_disp = span / 250  # 规范要求 L/250

            # 检查应力
            max_stress = analysis.get("max_stress", 0)
            if max_stress > max_allowed_stress:
                issues.append(f"应力超限: {max_stress:.2f} MPa > {max_allowed_stress} MPa")
                recommendations.append("增大杆件截面或使用更高强度材料")

            # 检查位移
            max_disp = analysis.get("max_displacement", 0)
            if max_disp > max_allowed_disp:
                issues.append(f"挠度过大: {max_disp:.2f} mm > {max_allowed_disp:.2f} mm")
                recommendations.append("增加桁架高度或减小荷载")

            # 生成验证结果
            validation_result = {
                "is_valid": len(issues) == 0,
                "issues": issues,
                "recommendations": recommendations,
                "max_stress": max_stress,
                "max_allowed_stress": max_allowed_stress,
                "max_displacement": max_disp,
                "max_allowed_displacement": max_allowed_disp
            }

            state["validation_result"] = validation_result
            state = add_log(state, f"验证完成: 合格={validation_result['is_valid']}")

            # 打印验证结果
            if validation_result["is_valid"]:
                print("\n[OK] 设计满足要求")
                print(f"  应力检查: [OK] {max_stress:.2f}/{max_allowed_stress} MPa")
                print(f"  位移检查: [OK] {max_disp:.2f}/{max_allowed_disp:.2f} mm")
                state["next_action"] = "generate_cad"
            else:
                print("\n[ERROR] 设计不满足要求")
                print("\n问题:")
                for issue in issues:
                    print(f"  - {issue}")
                print("\n建议:")
                for rec in recommendations:
                    print(f"  - {rec}")

                # Phase 1: 直接生成CAD（即使不合格）
                # Phase 3: 将进入优化循环
                print("\n[WARNING] Phase 1: 仍将生成CAD图纸")
                state["next_action"] = "generate_cad"

        except Exception as e:
            print(f"\n[ERROR] 验证出错: {e}")
            state["error_message"] = str(e)
            state["next_action"] = "error"
            state = add_log(state, f"验证出错: {e}")
            import traceback
            traceback.print_exc()

        return state

    # ========== Node 3: CAD生成节点 ==========
    def cad_generation_node(self, state: TrussDesignState) -> TrussDesignState:
        """
        CAD图纸生成节点

        功能：
        1. 读取桁架参数
        2. 调用CADDrawingTool生成图纸
        3. 更新状态中的CAD结果
        4. 设置下一步动作为"finish"

        Args:
            state: 当前工作流状态

        Returns:
            更新后的状态
        """
        print("\n" + "="*70)
        print("[Step 3] 节点3: CAD图纸生成")
        print("="*70)

        state = add_log(state, "开始CAD图纸生成")

        try:
            from pathlib import Path

            # 获取桁架参数
            params = state["truss_params"].copy()

            # 添加项目名称
            if "project_name" not in params:
                params["project_name"] = f"桁架设计_{params.get('truss_type', 'default')}"

            print(f"\n生成图纸: {params.get('project_name')}")

            # 检查是否指定了自定义CAD输出目录
            cad_output_dir = state.get("cad_output_dir")
            if cad_output_dir:
                print(f"[INFO] 使用自定义CAD输出目录: {cad_output_dir}")
                # 创建临时CAD工具实例，使用自定义输出目录
                from tools.cad_tool import CADDrawingTool
                cad_tool_temp = CADDrawingTool(output_dir=Path(cad_output_dir))
                result = cad_tool_temp.run(params)
            else:
                # 使用默认CAD工具
                result = self.cad_tool.run(params)

            # 更新状态
            state["cad_result"] = result
            state = add_log(state, f"CAD生成完成: 成功={result['success']}")

            if result["success"]:
                print(f"\n[OK] 图纸生成成功")
                print(f"  文件数量: {len(result.get('dwg_files', []))}")
                print(f"  保存位置: {result.get('save_folder')}")

                # 列出生成的文件
                for dwg_file in result.get('dwg_files', []):
                    print(f"    - {Path(dwg_file).name}")

                state["next_action"] = "finish"
            else:
                print(f"\n[ERROR] 图纸生成失败: {result.get('error')}")
                state["error_message"] = result.get('error')
                state["next_action"] = "error"
                state = add_log(state, f"图纸生成失败: {result.get('error')}")

        except Exception as e:
            print(f"\n[ERROR] 节点执行出错: {e}")
            state["error_message"] = str(e)
            state["next_action"] = "error"
            state = add_log(state, f"节点执行出错: {e}")
            import traceback
            traceback.print_exc()

        return state

    # ========== 路由函数 ==========
    def route_next_step(self, state: TrussDesignState) -> str:
        """
        路由函数：根据next_action决定下一个节点

        Args:
            state: 当前状态

        Returns:
            下一个节点的名称
        """
        next_action = state.get("next_action", "error")
        print(f"\n[Route] 路由: next_action = {next_action}")
        return next_action


# 创建单例实例
nodes = TrussDesignNodes()
