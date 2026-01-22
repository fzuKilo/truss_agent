"""
Ansys Analysis Tool - 封装AnsysTool为LangChain可用的工具
"""
import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional
import json
import tempfile
import importlib.util

# 添加AnsysTool路径到sys.path
ANSYS_TOOL_PATH = Path(__file__).parent.parent.parent / "AnsysTool"
sys.path.insert(0, str(ANSYS_TOOL_PATH))

# 添加项目根目录到sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 导入错误处理模块
from utils.error_handler import global_error_handler, AnsysError, ErrorSeverity


class AnsysAnalysisTool:
    """
    Ansys分析工具封装

    功能：
    1. 接收桁架参数（字典格式）
    2. 调用ansys_truss_builder生成APDL脚本
    3. 调用apdl_validator验证脚本
    4. 调用ansys_auto_analysis执行分析
    5. 解析并返回分析结果
    """

    def __init__(self, output_dir: Optional[Path] = None):
        """
        初始化Ansys工具

        Args:
            output_dir: 输出目录，如果为None则使用临时目录
        """
        self.ansys_tool_path = ANSYS_TOOL_PATH
        self.output_dir = output_dir or Path(tempfile.mkdtemp())
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 动态导入必要的模块
        self._load_ansys_modules()

    def _load_ansys_modules(self):
        """动态加载AnsysTool的模块"""
        try:
            # 加载ansys_truss_builder
            spec = importlib.util.spec_from_file_location(
                "ansys_truss_builder",
                self.ansys_tool_path / "ansys_truss_builder.py"
            )
            self.builder_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.builder_module)

            # 加载apdl_validator
            spec = importlib.util.spec_from_file_location(
                "apdl_validator",
                self.ansys_tool_path / "apdl_validator.py"
            )
            self.validator_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.validator_module)

            print("[OK] Ansys模块加载成功")

        except Exception as e:
            print(f"[ERROR] Ansys模块加载失败: {e}")
            raise

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        运行Ansys分析

        Args:
            params: 桁架参数字典，包含：
                - truss_type: 桁架类型 (simple/plane/bridge/roof/custom)
                - span: 跨度 (mm)
                - height: 高度 (mm)
                - segments or num_bays: 节间数
                - material: 材料参数
                - section: 截面参数
                - loads: 荷载参数

        Returns:
            分析结果字典：
                - success: 是否成功
                - apdl_file: APDL脚本路径
                - validation_passed: 验证是否通过
                - analysis_result: 分析结果（如果成功）
                - error: 错误信息（如果失败）
        """
        result = {
            "success": False,
            "apdl_file": None,
            "validation_passed": False,
            "analysis_result": None,
            "error": None
        }

        try:
            # Step 1: 生成APDL脚本
            print("\n" + "="*70)
            print("Step 1: 生成APDL脚本")
            print("="*70)

            apdl_file = self._generate_apdl(params)
            result["apdl_file"] = str(apdl_file)
            print(f"[OK] APDL脚本生成成功: {apdl_file.name}")

            # Step 2: 验证APDL脚本
            print("\n" + "="*70)
            print("Step 2: 验证APDL脚本")
            print("="*70)

            validation_result = self._validate_apdl(apdl_file)
            result["validation_passed"] = validation_result["passed"]

            if not validation_result["passed"]:
                # 使用错误处理器记录APDL验证失败
                error_msg = f"APDL验证失败: {validation_result['errors']}"
                ansys_error = AnsysError(
                    message=error_msg,
                    severity=ErrorSeverity.ERROR,
                    recoverable=False,
                    suggestions=["检查APDL脚本语法", "验证单元类型定义", "确认材料属性正确"],
                    details={"validation_errors": validation_result['errors'], "apdl_file": str(apdl_file)}
                )
                global_error_handler.handle_error(ansys_error, "APDL Validation")
                result["error"] = error_msg
                return result

            print("[OK] APDL验证通过")

            # Step 3: 执行Ansys分析（此处简化，仅解析APDL获取基本信息）
            print("\n" + "="*70)
            print("Step 3: 解析分析结果（简化版）")
            print("="*70)

            # 在Phase 1中，我们暂时不真正调用Ansys，而是返回模拟结果
            # 真实调用需要Ansys环境，将在后续集成
            analysis_result = self._simulate_analysis_result(params)
            result["analysis_result"] = analysis_result
            result["success"] = True

            print("[OK] 分析完成（模拟）")

            return result

        except Exception as e:
            # 使用全局错误处理器处理异常
            error_context = "Ansys Analysis"
            handled_result = global_error_handler.handle_error(e, error_context)

            result["error"] = str(e)
            result["error_details"] = handled_result.get("error", {})
            return result

    def _generate_apdl(self, params: Dict[str, Any]) -> Path:
        """
        生成APDL脚本（支持2D和3D桁架 - Phase 5扩展）

        Args:
            params: 桁架参数

        Returns:
            APDL文件路径
        """
        # 判断是否为3D桁架
        from workflows.state import is_3d_truss

        if is_3d_truss(params):
            # 3D桁架：使用新的3D生成方法
            return self._generate_apdl_3d(params)
        else:
            # 2D桁架：使用原有方法
            return self._generate_apdl_2d(params)

    def _generate_apdl_2d(self, params: Dict[str, Any]) -> Path:
        """
        生成2D桁架APDL脚本（原有方法）

        Args:
            params: 桁架参数

        Returns:
            APDL文件路径
        """
        # 创建builder实例
        builder = self.builder_module.AnsysTrussBuilder()

        # 填充参数
        builder.parameters = {
            'truss_type': params.get('truss_type', 'simple'),
            'span': params.get('span', 6000),
            'height': params.get('height', 1500),
        }

        # 根据桁架类型添加特定参数
        truss_type = builder.parameters['truss_type']

        if truss_type == 'plane':
            builder.parameters['num_bays'] = params.get('segments', 4)
            builder.parameters['bay_width'] = builder.parameters['span'] / builder.parameters['num_bays']
        elif truss_type == 'bridge':
            # Bridge类型需要num_panels参数（必须为偶数）
            num_panels = params.get('segments', 8)
            if num_panels % 2 != 0:
                num_panels += 1  # 确保为偶数
            builder.parameters['num_panels'] = num_panels
            builder.parameters['panel_width'] = builder.parameters['span'] / num_panels
        elif truss_type == 'roof':
            builder.parameters['num_segments'] = params.get('segments', 4)

        # 材料参数
        material = params.get('material', {})
        builder.parameters['material'] = 'steel'
        builder.parameters['E'] = material.get('elastic_modulus', 200000)  # MPa
        builder.parameters['v'] = material.get('poisson_ratio', 0.3)
        builder.parameters['density'] = material.get('density', 7850)  # kg/m³

        # 截面参数
        section = params.get('section', {})
        builder.parameters['area'] = section.get('area', 2000)
        builder.parameters['outer_diameter'] = section.get('outer_diameter', 60)
        builder.parameters['thickness'] = section.get('thickness', 5)

        # 荷载参数
        loads = params.get('loads', {})
        builder.parameters['load_magnitude'] = loads.get('vertical_load', 5000)

        # 边界条件
        builder.parameters['bc_type'] = params.get('bc_type', 'both_ends')

        # 生成节点和单元
        if truss_type == 'simple':
            builder.create_simple_truss()
        elif truss_type == 'plane':
            builder.create_plane_truss()
        elif truss_type == 'bridge':
            builder.create_bridge_truss()
        elif truss_type == 'roof':
            builder.create_roof_truss()

        # 生成APDL脚本内容
        apdl_content = builder.generate_apdl_script()

        # 保存到文件
        apdl_file = self.output_dir / f"truss_{truss_type}.txt"
        with open(apdl_file, 'w', encoding='utf-8') as f:
            f.write(apdl_content)

        return apdl_file

    def _validate_apdl(self, apdl_file: Path) -> Dict[str, Any]:
        """
        验证APDL脚本

        Args:
            apdl_file: APDL文件路径

        Returns:
            验证结果字典
        """
        try:
            # 调用validator (返回tuple: (is_valid, validator))
            is_valid, validator = self.validator_module.validate_apdl_file(str(apdl_file))
            return {
                "passed": is_valid,
                "errors": validator.errors if not is_valid else []
            }
        except Exception as e:
            return {
                "passed": False,
                "errors": [str(e)]
            }

    def _simulate_analysis_result(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        模拟分析结果（用于Phase 1测试）

        在真实环境中，这里会调用ansys_auto_analysis执行真实分析

        Args:
            params: 桁架参数

        Returns:
            模拟的分析结果
        """
        # 判断是否为3D桁架
        from workflows.state import is_3d_truss

        # v2.1.2+: 对3D网架使用span_x和span_y计算有效跨度
        if is_3d_truss(params):
            span_x = params.get('span_x', params.get('span', 24000))
            span_y = params.get('span_y', 12000)
            # 使用较大跨度作为有效跨度
            span = max(span_x, span_y)
        else:
            span = params.get('span', 6000)

        height = params.get('height', 1500)
        load = params.get('loads', {}).get('vertical_load', -5000)
        section_area = params.get('section', {}).get('area', 2000)  # mm^2
        segments = params.get('segments', 4)  # v2.1.2: 添加分段数参数

        # 确保关键参数不为None或0（防止除零错误）
        if section_area is None or section_area <= 0:
            section_area = 2000
            print(f"[WARNING] section_area无效，使用默认值: {section_area}")

        if load is None:
            load = -5000

        if height is None or height <= 0:
            # 使用跨度的1/4作为默认高度
            height = span / 4
            print(f"[WARNING] height无效，使用默认值: {height:.0f} (span/4)")

        if span is None or span <= 0:
            span = 6000
            print(f"[WARNING] span无效，使用默认值: {span}")

        if segments is None or segments <= 0:
            segments = 4
            print(f"[WARNING] segments无效，使用默认值: {segments}")

        # 简化的桁架内力估算
        # 对于简支桁架，弦杆最大轴力 ≈ (load * span) / (2 * height)
        max_axial_force = abs(load) * span / (2 * height)  # N

        # 应力 = 轴力 / 截面积
        max_stress = max_axial_force / section_area  # MPa

        # 挠度计算（简化公式 - v2.1.2: 考虑分段数影响）
        # 基础公式: δ ≈ (P * L^2) / (E * A * h)
        # 分段数影响: 使用较弱的依赖关系，避免过度敏感导致过度优化
        E = 206000  # MPa

        # 基础挠度计算（针对4分段校准）
        base_displacement = abs(load) * (span**2) / (E * section_area * height / 5)

        # v2.1.2: 分段数修正系数
        # 使用对数衰减关系: 1 - 0.15 * log2(segments/4)
        # segments=4: factor=1.0 (基准), segments=6: factor=0.912, segments=8: factor=0.850
        import math
        if segments >= 4:
            segment_factor = 1.0 - 0.15 * math.log2(segments / 4.0)
            # 确保factor不会太小
            segment_factor = max(segment_factor, 0.5)
        else:
            segment_factor = 1.0

        max_displacement = base_displacement * segment_factor  # mm

        return {
            "max_stress": round(max_stress, 2),  # MPa
            "max_displacement": round(max_displacement, 3),  # mm
            "max_allowed_stress": 215,  # MPa (Q235钢材)
            "max_allowed_displacement": round(span / 250, 2),  # mm (规范要求)
            "stress_ratio": round(max_stress / 215, 3),
            "displacement_ratio": round(max_displacement / (span / 250), 3),
            "is_valid": max_stress < 215 and max_displacement < span / 250,
            "note": "这是模拟结果，真实分析需要Ansys环境"
        }

    def _generate_apdl_3d(self, params: Dict[str, Any]) -> Path:
        """
        生成3D桁架APDL脚本 (Phase 5新增)

        Args:
            params: 3D桁架参数

        Returns:
            APDL文件路径
        """
        print("\n[3D APDL Generator] 生成3D桁架APDL脚本...")

        # 1. 使用3D几何生成器生成节点和杆件
        from utils.space_truss_generator import generate_3d_truss

        geometry = generate_3d_truss(params)

        # 2. 提取参数
        span_x = params.get('span_x', params.get('span', 24000))
        span_y = params.get('span_y', 12000)
        height = params.get('height', 4000)

        # 材料参数
        material = params.get('material', {})
        E = material.get('elastic_modulus', 206000)  # MPa
        v = material.get('poisson_ratio', 0.3)
        density = material.get('density', 7.85e-9)  # ton/mm^3

        # 截面参数
        section = params.get('section', {})
        area = section.get('area', 2000)  # mm^2

        # 荷载参数
        loads = params.get('loads', {})
        total_load = loads.get('vertical_load', -1440000)  # N (总荷载)

        # 3. 构建APDL脚本
        apdl_lines = []

        # APDL头部
        apdl_lines.append("!=====================================")
        apdl_lines.append("! 3D Space Truss Analysis")
        apdl_lines.append("! Generated by Truss Agent Phase 5")
        apdl_lines.append("!=====================================")
        apdl_lines.append("")
        apdl_lines.append("/PREP7")
        apdl_lines.append("")

        # 定义单元类型 (LINK180 - 3D Spar)
        apdl_lines.append("!--- Element Type ---")
        apdl_lines.append("ET,1,LINK180")
        apdl_lines.append("")

        # 定义材料属性
        apdl_lines.append("!--- Material Properties ---")
        apdl_lines.append(f"MP,EX,1,{E}")
        apdl_lines.append(f"MP,PRXY,1,{v}")
        apdl_lines.append(f"MP,DENS,1,{density}")
        apdl_lines.append("")

        # 定义实常数（截面积）
        apdl_lines.append("!--- Real Constants (Section Area) ---")
        apdl_lines.append(f"R,1,{area}")
        apdl_lines.append("")

        # 生成节点
        apdl_lines.append("!--- Nodes ---")
        for node in geometry['all_nodes']:
            node_id = node['id']
            x = node['x']
            y = node['y']
            z = node['z']
            apdl_lines.append(f"N,{node_id},{x},{y},{z}")
        apdl_lines.append("")

        # 生成单元
        apdl_lines.append("!--- Elements ---")
        for member in geometry['members']:
            elem_id = member['id']
            node1 = member['node1']
            node2 = member['node2']
            apdl_lines.append(f"E,{node1},{node2}")
        apdl_lines.append("")

        # 施加边界条件
        apdl_lines.append("!--- Boundary Conditions (Supports) ---")
        for support in geometry['supports']:
            node_id = support['node_id']
            apdl_lines.append(f"D,{node_id},ALL,0")
        apdl_lines.append("")

        # 施加荷载（使用影响面积法分配）
        apdl_lines.append("!--- Loads (Distributed by Influence Area Method) ---")
        node_loads = self._distribute_loads_3d(geometry, total_load, params)

        for node_id, load_value in node_loads.items():
            if abs(load_value) > 1e-6:  # 只施加非零荷载
                apdl_lines.append(f"F,{node_id},FZ,{load_value}")
        apdl_lines.append("")

        # 求解设置
        apdl_lines.append("!--- Solution ---")
        apdl_lines.append("FINISH")
        apdl_lines.append("/SOLU")
        apdl_lines.append("ANTYPE,STATIC")
        apdl_lines.append("SOLVE")
        apdl_lines.append("FINISH")
        apdl_lines.append("")

        # 后处理
        apdl_lines.append("!--- Post-Processing ---")
        apdl_lines.append("/POST1")
        apdl_lines.append("SET,LAST")
        apdl_lines.append("PLDISP,2")
        apdl_lines.append("FINISH")

        # 保存APDL脚本
        apdl_content = "\n".join(apdl_lines)
        apdl_file = self.output_dir / f"truss_3d_{params.get('truss_type', 'grid')}.txt"

        with open(apdl_file, 'w', encoding='utf-8') as f:
            f.write(apdl_content)

        print(f"[OK] 3D APDL脚本生成成功: {apdl_file.name}")
        print(f"     节点数: {len(geometry['all_nodes'])}")
        print(f"     单元数: {len(geometry['members'])}")
        print(f"     支撑数: {len(geometry['supports'])}")
        print(f"     荷载节点数: {len(node_loads)}")

        return apdl_file

    def _distribute_loads_3d(self, geometry: Dict[str, Any], total_load: float, params: Dict[str, Any]) -> Dict[int, float]:
        """
        使用影响面积法分配3D桁架荷载 (Phase 5新增)

        Args:
            geometry: 3D几何数据（包含节点、杆件）
            total_load: 总荷载 (N)
            params: 桁架参数

        Returns:
            节点荷载字典 {node_id: load_value}
        """
        from utils.space_truss_generator import SpaceTrussGenerator

        # 创建生成器实例以使用影响面积计算方法
        generator = SpaceTrussGenerator(params)

        # 计算总影响面积
        total_influence_area = 0
        node_influence_areas = {}

        segments_x = params.get('segments_x', params.get('segments', 8))
        segments_y = params.get('segments_y', 4)

        for node in geometry['upper_nodes']:
            i = node['grid_i']
            j = node['grid_j']
            influence_area = generator.calculate_influence_area(i, j)
            node_influence_areas[node['id']] = influence_area
            total_influence_area += influence_area

        # 按影响面积比例分配荷载
        node_loads = {}
        for node_id, influence_area in node_influence_areas.items():
            # 荷载比例 = 节点影响面积 / 总影响面积
            load_ratio = influence_area / total_influence_area
            node_load = total_load * load_ratio
            node_loads[node_id] = node_load

        print(f"\n[Load Distribution] 影响面积法荷载分配:")
        print(f"  总荷载: {total_load:.2f} N")
        print(f"  总影响面积: {total_influence_area:.2f} mm^2")
        print(f"  荷载节点数: {len(node_loads)}")

        return node_loads

    def get_tool_description(self) -> str:
        """返回工具描述（用于LangChain）"""
        return """
        Ansys结构分析工具（支持2D和3D桁架 - Phase 5扩展）。
        输入：桁架参数（JSON格式）
        输出：结构分析结果，包括应力、位移、是否满足要求等
        """


# LangChain Tool包装（如果需要直接在LangChain中使用）
def create_ansys_tool(output_dir: Optional[Path] = None):
    """创建可在LangChain中使用的Ansys工具"""
    from langchain.tools import StructuredTool
    from pydantic import BaseModel, Field

    class AnsysInput(BaseModel):
        params: Dict[str, Any] = Field(description="桁架参数字典")

    tool = AnsysAnalysisTool(output_dir=output_dir)

    return StructuredTool(
        name="ansys_analysis",
        description=tool.get_tool_description(),
        func=tool.run,
        args_schema=AnsysInput
    )


if __name__ == "__main__":
    # 测试代码
    print("="*70)
    print("测试AnsysAnalysisTool")
    print("="*70)

    # 测试参数
    test_params = {
        "truss_type": "simple",
        "span": 6000,
        "height": 1500,
        "segments": 4,
        "material": {
            "elastic_modulus": 206000,
            "density": 7.85e-9,
            "poisson_ratio": 0.3,
        },
        "section": {
            "area": 2000,
            "outer_diameter": 60,
            "thickness": 5,
        },
        "loads": {
            "vertical_load": -5000,
        },
    }

    # 创建工具实例
    tool = AnsysAnalysisTool()

    # 运行分析
    result = tool.run(test_params)

    # 打印结果
    print("\n" + "="*70)
    print("分析结果")
    print("="*70)
    print(json.dumps(result, indent=2, ensure_ascii=False))
