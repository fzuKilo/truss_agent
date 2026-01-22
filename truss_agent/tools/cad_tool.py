"""
CAD Drawing Tool - 封装CADTool为LangChain可用的工具
"""
import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
import json
import datetime
import importlib.util

# 添加CADTool路径到sys.path
CAD_TOOL_PATH = Path(__file__).parent.parent.parent / "CADTool"
sys.path.insert(0, str(CAD_TOOL_PATH))

# 添加项目根目录到sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 导入错误处理模块
from utils.error_handler import global_error_handler, CADError, ErrorSeverity


class CADDrawingTool:
    """
    CAD图纸生成工具封装

    功能：
    1. 接收桁架参数（字典格式）
    2. 调用run_gb_standard_all自动生成符合国标的CAD图纸
    3. 返回生成的图纸文件路径列表
    """

    def __init__(self, output_dir: Optional[Path] = None):
        """
        初始化CAD工具

        Args:
            output_dir: 输出目录，如果为None则使用桌面的时间戳文件夹
        """
        self.cad_tool_path = CAD_TOOL_PATH
        self.output_dir = output_dir
        self._load_cad_modules()

    def _load_cad_modules(self):
        """动态加载CADTool的模块"""
        try:
            # 加载autocad_automation
            spec = importlib.util.spec_from_file_location(
                "autocad_automation",
                self.cad_tool_path / "autocad_automation.py"
            )
            self.autocad_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.autocad_module)

            # 加载truss_generator
            spec = importlib.util.spec_from_file_location(
                "truss_generator",
                self.cad_tool_path / "truss_generator.py"
            )
            self.truss_gen_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.truss_gen_module)

            # 加载gb_standard_drawing
            spec = importlib.util.spec_from_file_location(
                "gb_standard_drawing",
                self.cad_tool_path / "gb_standard_drawing.py"
            )
            self.gb_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.gb_module)

            print("[OK] CAD模块加载成功")

        except Exception as e:
            print(f"[ERROR] CAD模块加载失败: {e}")
            raise

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成CAD图纸

        Args:
            params: 桁架参数字典，包含：
                2D桁架参数:
                - truss_type: 桁架类型 (pratt/warren/howe/k_truss/simple等)
                - span: 跨度 (mm)
                - height: 高度 (mm)
                - segments: 节间数
                - width: 宽度 (mm)

                3D桁架参数 (Phase 5):
                - span_x: x方向跨度 (mm)
                - span_y: y方向跨度 (mm)
                - segments_x: x方向分段数
                - segments_y: y方向分段数
                - grid_pattern: 网格模式
                - support_type: 支撑类型

                通用参数:
                - project_name: 项目名称

        Returns:
            生成结果字典：
                - success: 是否成功
                - dwg_files: DWG文件路径列表
                - save_folder: 保存文件夹路径
                - error: 错误信息（如果失败）
        """
        result = {
            "success": False,
            "dwg_files": [],
            "save_folder": None,
            "error": None
        }

        try:
            print("\n" + "="*70)
            print("开始生成CAD图纸")
            print("="*70)

            # 检测是否为3D桁架 (Phase 5)
            from workflows.state import is_3d_truss
            is_3d = is_3d_truss(params)
            if is_3d:
                print("[Phase 5] 检测到3D桁架，使用3D绘图模式")
            else:
                print("使用2D桁架绘图模式")

            # Step 1: 连接AutoCAD
            print("\n连接AutoCAD...")
            connector = self.autocad_module.AutoCADConnector()

            if not connector.acad:
                # 使用错误处理器记录AutoCAD连接失败
                error_msg = "无法连接AutoCAD，请确保AutoCAD已安装并可访问"
                cad_error = CADError(
                    message=error_msg,
                    severity=ErrorSeverity.CRITICAL,
                    recoverable=False,
                    suggestions=["检查AutoCAD是否已安装", "确认AutoCAD COM组件已注册", "尝试重启AutoCAD"],
                    details={"connector_status": "failed"}
                )
                global_error_handler.handle_error(cad_error, "AutoCAD Connection")
                result["error"] = error_msg
                return result

            print("[OK] AutoCAD连接成功")

            # Step 2: 创建桁架结构
            project_name = params.get('project_name', '桁架结构工程')

            if is_3d:
                # 3D桁架：生成空间桁架几何 (Phase 5)
                print("\n生成3D空间桁架几何...")
                from utils.space_truss_generator import SpaceTrussGenerator
                generator = SpaceTrussGenerator(params)
                geometry_data = generator.generate()
                truss = None  # 3D桁架不使用TrussStructure对象
                print(f"[OK] 3D桁架生成完成: {geometry_data['stats']['total_nodes']} 节点, {geometry_data['stats']['total_members']} 杆件")
            else:
                # 2D桁架：使用原有逻辑
                print("\n创建桁架结构...")
                truss_type = self._map_truss_type(params.get('truss_type', 'simple'))
                span = params.get('span', 12000)
                height = params.get('height', 2000)
                segments = params.get('segments', 6)
                width = params.get('width', 1000)

                truss = self.truss_gen_module.TrussStructure(
                    truss_type, span, height, segments, width
                )
                geometry_data = None
                print(f"[OK] 桁架创建完成: {len(truss.members)} 根杆件")

            # Step 3: 创建保存文件夹
            if self.output_dir:
                save_folder = self.output_dir
            else:
                desktop = Path.home() / "Desktop"
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                folder_name = f"国标桁架图纸_{timestamp}"
                save_folder = desktop / folder_name

            save_folder.mkdir(parents=True, exist_ok=True)
            result["save_folder"] = str(save_folder)
            print(f"\n保存位置: {save_folder}")

            # Step 4: 生成所有图纸
            print("\n开始生成图纸...")
            if is_3d:
                dwg_files = self._generate_drawings_3d(
                    geometry_data, params, connector, project_name, save_folder
                )
            else:
                dwg_files = self._generate_drawings(
                    truss, connector, project_name, save_folder
                )

            result["dwg_files"] = [str(f) for f in dwg_files]
            result["success"] = True

            print("\n" + "="*70)
            print(f"[OK] 成功生成 {len(dwg_files)} 张图纸")
            print("="*70)

            return result

        except Exception as e:
            # 使用全局错误处理器处理异常
            error_context = "CAD Generation"
            handled_result = global_error_handler.handle_error(e, error_context)

            result["error"] = str(e)
            result["error_details"] = handled_result.get("error", {})
            return result

    def _map_truss_type(self, truss_type: str) -> str:
        """
        将Ansys的桁架类型映射到CAD的桁架类型

        Args:
            truss_type: Ansys桁架类型 (simple/plane/bridge/roof等)

        Returns:
            CAD桁架类型 (pratt/warren/howe等)
        """
        mapping = {
            'simple': 'simple',
            'plane': 'pratt',  # 平面桁架映射为pratt
            'bridge': 'warren',  # 桥式桁架映射为warren
            'roof': 'fink',  # 屋顶桁架映射为fink
            'custom': 'pratt',
            # 直接支持的类型
            'pratt': 'pratt',
            'warren': 'warren',
            'howe': 'howe',
            'k_truss': 'k_truss',
            'fink': 'fink',
            'fan': 'fan',
            'bowstring': 'bowstring',
        }
        return mapping.get(truss_type.lower(), 'simple')

    def _generate_drawings(
        self,
        truss,
        connector,
        project_name: str,
        save_folder: Path
    ) -> List[Path]:
        """
        生成所有图纸

        Args:
            truss: 桁架结构对象
            connector: AutoCAD连接器
            project_name: 项目名称
            save_folder: 保存文件夹

        Returns:
            生成的DWG文件路径列表
        """
        import time
        import win32com.client

        # 图纸配置（简化版，仅生成主要图纸）
        drawings_config = [
            {
                'type': '总平面图',
                'drawing_no': '001',
                'scale': '1:100',
                'filename': f'{project_name}_总平面图_A3.dwg'
            },
            {
                'type': '正面图',
                'drawing_no': '002',
                'scale': '1:100',
                'filename': f'{project_name}_正面图_A3.dwg'
            },
            {
                'type': '立面图',
                'drawing_no': '003',
                'scale': '1:50',
                'filename': f'{project_name}_立面图_A3.dwg'
            },
        ]

        dwg_files = []
        total = len(drawings_config)

        print(f"\n将生成 {total} 张符合国标的图纸")
        print("="*70)

        for idx, config in enumerate(drawings_config, 1):
            try:
                print(f"\n[{idx}/{total}] 正在生成: {config['type']}")
                print("-"*70)

                # 创建新文档
                print("  - 创建新文档...")
                if not connector.new_document(force_new=True):
                    print(f"  [ERROR] 跳过 {config['type']}")
                    continue
                time.sleep(1)

                # 创建绘图器
                drawer = self.truss_gen_module.TrussDrawer(connector)
                time.sleep(0.5)

                # 创建国标图框
                print("  - 绘制国标图框...")
                frame_info, gb_frame = self.gb_module.create_gb_standard_drawing(
                    drawer.model_space,
                    connector.doc,
                    truss,
                    drawing_type=config['type'],
                    project_name=project_name,
                    drawing_no=config['drawing_no']
                )

                # 计算绘制区域
                inner_x1 = frame_info['inner_x1']
                inner_y1 = frame_info['inner_y1'] + 70
                inner_x2 = frame_info['inner_x2'] - 185
                inner_y2 = frame_info['inner_y2'] - 10

                available_width = inner_x2 - inner_x1
                available_height = inner_y2 - inner_y1

                # 根据图纸类型绘制内容
                print(f"  - 绘制{config['type']}内容...")
                self._draw_view_content(
                    drawer, truss, config['type'],
                    inner_x1, inner_y1, available_width, available_height
                )

                # 缩放显示
                print("  - 调整视图...")
                connector.zoom_extents()
                time.sleep(0.3)

                # 保存文件
                print(f"  - 保存文件: {config['filename']}")
                file_path = save_folder / config['filename']
                connector.doc.SaveAs(str(file_path))
                dwg_files.append(file_path)
                print(f"  [OK] {config['type']} 完成")

            except Exception as e:
                print(f"  [ERROR] 生成 {config['type']} 失败: {e}")
                continue

        return dwg_files

    def _draw_view_content(
        self,
        drawer,
        truss,
        view_type: str,
        offset_x: float,
        offset_y: float,
        available_width: float,
        available_height: float
    ):
        """绘制视图内容（简化版）"""
        import win32com.client
        import pythoncom

        if view_type == '总平面图':
            scale_x = available_width / (truss.span * 1.2)
            scale_y = available_height / (truss.width * 2)
            scale = min(scale_x, scale_y)

            offset_x = offset_x + (available_width - truss.span * scale) / 2
            offset_y = offset_y + 40

            self._draw_plan_view(drawer, truss, offset_x, offset_y, scale)

        elif view_type == '正面图':
            scale_x = available_width / (truss.span * 1.2)
            scale_y = available_height / (truss.height * 1.5)
            scale = min(scale_x, scale_y)

            offset_x = offset_x + (available_width - truss.span * scale) / 2
            offset_y = offset_y + 30

            self._draw_front_view(drawer, truss, offset_x, offset_y, scale)

        elif view_type == '立面图':
            scale_x = available_width / (truss.width * 1.5)
            scale_y = available_height / (truss.height * 1.5)
            scale = min(scale_x, scale_y)

            offset_x = offset_x + (available_width - truss.width * scale) / 2
            offset_y = offset_y + 30

            self._draw_side_view(drawer, truss, offset_x, offset_y, scale)

    def _draw_plan_view(self, drawer, truss, offset_x, offset_y, scale):
        """绘制总平面图"""
        import win32com.client
        import pythoncom

        # 绘制外轮廓
        scaled_span = truss.span * scale
        scaled_width = truss.width * scale

        points = [
            offset_x, offset_y, 0,
            offset_x + scaled_span, offset_y, 0,
            offset_x + scaled_span, offset_y + scaled_width, 0,
            offset_x, offset_y + scaled_width, 0,
            offset_x, offset_y, 0
        ]
        points_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, points
        )
        drawer.model_space.AddPolyline(points_variant)

    def _draw_front_view(self, drawer, truss, offset_x, offset_y, scale):
        """绘制正面图"""
        import win32com.client
        import pythoncom

        # 绘制所有杆件
        for member in truss.members:
            start, end = member
            x1, y1 = start[0] * scale + offset_x, start[1] * scale + offset_y
            x2, y2 = end[0] * scale + offset_x, end[1] * scale + offset_y

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y2, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)

        # Phase 6: 添加尺寸标注 (已禁用 - 占用绘图空间导致图形溢出)
        # self._add_front_view_dimensions(drawer, truss, offset_x, offset_y, scale)

    def _draw_side_view(self, drawer, truss, offset_x, offset_y, scale):
        """绘制立面图"""
        import win32com.client
        import pythoncom

        scaled_width = truss.width * scale
        scaled_height = truss.height * scale

        # 绘制外轮廓
        points = [
            offset_x, offset_y, 0,
            offset_x + scaled_width, offset_y, 0,
            offset_x + scaled_width, offset_y + scaled_height, 0,
            offset_x, offset_y + scaled_height, 0,
            offset_x, offset_y, 0
        ]
        points_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, points
        )
        drawer.model_space.AddPolyline(points_variant)

    # ========== Phase 6: 尺寸标注辅助函数 ==========

    def _add_front_view_dimensions(self, drawer, truss, offset_x, offset_y, scale):
        """在正面图添加尺寸标注（跨度和高度）"""
        import win32com.client
        import pythoncom

        try:
            # 标注跨度（水平方向）
            span_scaled = truss.span * scale
            height_scaled = truss.height * scale

            # 跨度标注：从左下到右下，标注在下方
            dim_offset = 500  # 标注线偏移距离（图纸单位）

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x, offset_y - dim_offset, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + span_scaled, offset_y - dim_offset, 0]
            )
            text_pos = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + span_scaled/2, offset_y - dim_offset - 200, 0]
            )

            # 添加水平标注
            drawer.model_space.AddDimAligned(start_point, end_point, text_pos)

            # 高度标注：从左下到左上，标注在左侧
            start_point_h = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - dim_offset, offset_y, 0]
            )
            end_point_h = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - dim_offset, offset_y + height_scaled, 0]
            )
            text_pos_h = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - dim_offset - 300, offset_y + height_scaled/2, 0]
            )

            # 添加垂直标注
            drawer.model_space.AddDimAligned(start_point_h, end_point_h, text_pos_h)

        except Exception as e:
            # 标注失败不影响图纸生成
            print(f"[WARNING] 添加正面图尺寸标注失败: {e}")

    def _add_3d_view_dimensions(self, drawer, span_value, height_value, center_offset_x, center_offset_y, scale, view_name):
        """为3D网架的正面图或侧面图添加尺寸标注（Phase 6修复版本）

        Args:
            drawer: AutoCAD绘图对象
            span_value: 跨度值（span_x或span_y，原始mm值）
            height_value: 高度值（原始mm值）
            center_offset_x: 图形左边界X坐标（图纸坐标）
            center_offset_y: 图形下边界Y坐标（图纸坐标）
            scale: 缩放比例
            view_name: 视图名称（用于日志）
        """
        import win32com.client
        import pythoncom

        try:
            # 计算图形在图纸上的实际尺寸
            scaled_span = span_value * scale
            scaled_height = height_value * scale

            # Phase 6修复: 动态计算标注偏移量
            # 确保标注线距离图形边界合理，且不小于300，不大于1000
            min_offset = 300
            max_offset = 1000
            dim_offset_horizontal = max(min_offset, min(max_offset, scaled_height * 0.1))
            dim_offset_vertical = max(min_offset, min(max_offset, scaled_span * 0.1))

            # Phase 6修复: 安全检查，确保标注Y坐标为正数
            # 如果center_offset_y太小，将标注放在图形上方而不是下方
            if center_offset_y - dim_offset_horizontal < 0:
                # 标注放在图形上方
                horizontal_dim_y = center_offset_y + scaled_height + dim_offset_horizontal
                text_offset_y = 200  # 文字在标注线上方
                print(f"    [INFO] {view_name}: 底部空间不足，水平标注放置在图形上方")
            else:
                # 标注放在图形下方（默认）
                horizontal_dim_y = center_offset_y - dim_offset_horizontal
                text_offset_y = -200  # 文字在标注线下方

            # 水平方向跨度标注
            start_x = center_offset_x
            start_y = horizontal_dim_y
            end_x = center_offset_x + scaled_span
            end_y = horizontal_dim_y
            text_x = center_offset_x + scaled_span / 2
            text_y = horizontal_dim_y + text_offset_y

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [start_x, start_y, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [end_x, end_y, 0]
            )
            text_pos = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [text_x, text_y, 0]
            )

            drawer.model_space.AddDimAligned(start_point, end_point, text_pos)

            # Phase 6修复: 垂直标注同样检查左侧空间
            if center_offset_x - dim_offset_vertical < 0:
                # 标注放在图形右侧
                vertical_dim_x = center_offset_x + scaled_span + dim_offset_vertical
                text_offset_x = 300  # 文字在标注线右侧
                print(f"    [INFO] {view_name}: 左侧空间不足，垂直标注放置在图形右侧")
            else:
                # 标注放在图形左侧（默认）
                vertical_dim_x = center_offset_x - dim_offset_vertical
                text_offset_x = -300  # 文字在标注线左侧

            # 垂直方向高度标注
            start_x_v = vertical_dim_x
            start_y_v = center_offset_y
            end_x_v = vertical_dim_x
            end_y_v = center_offset_y + scaled_height
            text_x_v = vertical_dim_x + text_offset_x
            text_y_v = center_offset_y + scaled_height / 2

            start_point_v = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [start_x_v, start_y_v, 0]
            )
            end_point_v = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [end_x_v, end_y_v, 0]
            )
            text_pos_v = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [text_x_v, text_y_v, 0]
            )

            drawer.model_space.AddDimAligned(start_point_v, end_point_v, text_pos_v)

            print(f"    [INFO] {view_name}尺寸标注添加成功")

        except Exception as e:
            print(f"[WARNING] 添加{view_name}尺寸标注失败: {e}")

    # ========== Phase 5: 3D桁架绘图方法 ==========

    def _generate_drawings_3d(
        self,
        geometry_data: Dict[str, Any],
        params: Dict[str, Any],
        connector,
        project_name: str,
        save_folder: Path
    ) -> List[Path]:
        """
        生成3D桁架的所有图纸 (Phase 5)

        5个视图:
        1. 等轴测图 (主视图，3D效果)
        2. 正面图 (X-Z平面)
        3. 侧面图 (Y-Z平面)
        4. 上弦平面图 (X-Y平面，z=height)
        5. 下弦平面图 (X-Y平面，z=0)

        Args:
            geometry_data: 3D桁架几何数据
            params: 桁架参数
            connector: AutoCAD连接器
            project_name: 项目名称
            save_folder: 保存文件夹

        Returns:
            生成的DWG文件路径列表
        """
        import time

        # 5个视图配置
        drawings_config = [
            {
                'type': '等轴测图',
                'drawing_no': '001',
                'scale': '1:100',
                'filename': f'{project_name}_等轴测图_A3.dwg',
                'description': '3D空间桁架等轴测视图'
            },
            {
                'type': '正面图',
                'drawing_no': '002',
                'scale': '1:100',
                'filename': f'{project_name}_正面图_A3.dwg',
                'description': 'X-Z平面投影'
            },
            {
                'type': '侧面图',
                'drawing_no': '003',
                'scale': '1:100',
                'filename': f'{project_name}_侧面图_A3.dwg',
                'description': 'Y-Z平面投影'
            },
            {
                'type': '上弦平面图',
                'drawing_no': '004',
                'scale': '1:100',
                'filename': f'{project_name}_上弦平面图_A3.dwg',
                'description': '上弦节点平面布置'
            },
            {
                'type': '下弦平面图',
                'drawing_no': '005',
                'scale': '1:100',
                'filename': f'{project_name}_下弦平面图_A3.dwg',
                'description': '下弦节点平面布置'
            },
        ]

        dwg_files = []
        total = len(drawings_config)

        print(f"\n将生成 {total} 张3D桁架图纸")
        print("="*70)

        for idx, config in enumerate(drawings_config, 1):
            try:
                print(f"\n[{idx}/{total}] 正在生成: {config['type']}")
                print(f"  {config['description']}")
                print("-"*70)

                # 创建新文档
                print("  - 创建新文档...")
                if not connector.new_document(force_new=True):
                    print(f"  [ERROR] 跳过 {config['type']}")
                    continue
                time.sleep(1)

                # 创建绘图器
                drawer = self.truss_gen_module.TrussDrawer(connector)
                time.sleep(0.5)

                # 创建国标图框
                print("  - 绘制国标图框...")

                # 为3D网架创建临时truss对象（仅包含GB图框需要的属性）
                class TrussProxy:
                    def __init__(self, segments):
                        self.segments = segments

                # 使用segments_x作为segments值
                truss_proxy = TrussProxy(params.get('segments_x', 8))

                frame_info, gb_frame = self.gb_module.create_gb_standard_drawing(
                    drawer.model_space,
                    connector.doc,
                    truss_proxy,  # 传入代理对象
                    drawing_type=config['type'],
                    project_name=project_name,
                    drawing_no=config['drawing_no']
                )

                # 计算绘制区域
                inner_x1 = frame_info['inner_x1']
                inner_y1 = frame_info['inner_y1'] + 70
                inner_x2 = frame_info['inner_x2'] - 185
                inner_y2 = frame_info['inner_y2'] - 10

                available_width = inner_x2 - inner_x1
                available_height = inner_y2 - inner_y1

                # 根据图纸类型绘制内容
                print(f"  - 绘制{config['type']}内容...")
                self._draw_3d_view_content(
                    drawer, geometry_data, params, config['type'],
                    inner_x1, inner_y1, available_width, available_height
                )

                # 缩放显示
                print("  - 调整视图...")
                connector.zoom_extents()
                time.sleep(0.3)

                # 保存文件
                print(f"  - 保存文件: {config['filename']}")
                file_path = save_folder / config['filename']
                connector.doc.SaveAs(str(file_path))
                dwg_files.append(file_path)
                print(f"  [OK] {config['type']} 完成")

            except Exception as e:
                print(f"  [ERROR] 生成 {config['type']} 失败: {e}")
                print(f"  [DEBUG] 图纸类型: {config['type']}")
                print(f"  [DEBUG] 异常类型: {type(e).__name__}")
                import traceback
                error_trace = traceback.format_exc()
                print(f"  [DEBUG] 完整错误堆栈:")
                print(error_trace)

                # 记录到日志文件
                error_log_path = save_folder / f"cad_error_{config['type']}.log"
                with open(error_log_path, 'w', encoding='utf-8') as f:
                    f.write(f"图纸类型: {config['type']}\n")
                    f.write(f"异常: {e}\n")
                    f.write(f"堆栈:\n{error_trace}\n")
                print(f"  [INFO] 错误详情已保存到: {error_log_path.name}")
                continue

        return dwg_files

    def _draw_3d_view_content(
        self,
        drawer,
        geometry_data: Dict[str, Any],
        params: Dict[str, Any],
        view_type: str,
        offset_x: float,
        offset_y: float,
        available_width: float,
        available_height: float
    ):
        """
        绘制3D桁架视图内容 (Phase 5)

        Args:
            drawer: CAD绘图器
            geometry_data: 3D桁架几何数据
            params: 桁架参数
            view_type: 视图类型
            offset_x, offset_y: 绘制偏移量
            available_width, available_height: 可用绘制区域
        """
        span_x = params.get("span_x", 24000)
        span_y = params.get("span_y", 12000)
        height = params.get("height", 4000)

        if view_type == '等轴测图':
            # 等轴测图：使用30度角投影
            self._draw_isometric_view(
                drawer, geometry_data, params,
                offset_x, offset_y, available_width, available_height
            )

        elif view_type == '正面图':
            # X-Z平面投影
            self._draw_front_view_3d(
                drawer, geometry_data, params,
                offset_x, offset_y, available_width, available_height
            )

        elif view_type == '侧面图':
            # Y-Z平面投影
            self._draw_side_view_3d(
                drawer, geometry_data, params,
                offset_x, offset_y, available_width, available_height
            )

        elif view_type == '上弦平面图':
            # 上弦节点平面图 (X-Y平面)
            self._draw_chord_plan_view(
                drawer, geometry_data, params, 'upper',
                offset_x, offset_y, available_width, available_height
            )

        elif view_type == '下弦平面图':
            # 下弦节点平面图 (X-Y平面)
            self._draw_chord_plan_view(
                drawer, geometry_data, params, 'lower',
                offset_x, offset_y, available_width, available_height
            )

    def _draw_isometric_view(
        self, drawer, geometry_data, params,
        offset_x, offset_y, available_width, available_height
    ):
        """
        绘制等轴测图 (30度投影)

        等轴测投影规则:
        - X轴: 向右30度
        - Y轴: 向左30度
        - Z轴: 垂直向上
        """
        import win32com.client
        import pythoncom
        import math

        span_x = params.get("span_x", 24000)
        span_y = params.get("span_y", 12000)
        height = params.get("height", 4000)

        # 计算等轴测投影的边界框
        # 30度角的系数
        cos30 = math.cos(math.radians(30))  # 0.866
        sin30 = math.sin(math.radians(30))  # 0.5

        # 获取所有节点以计算实际边界
        members = geometry_data.get('members', [])
        upper_nodes = geometry_data.get('upper_nodes', [])
        lower_nodes = geometry_data.get('lower_nodes', [])
        all_nodes = upper_nodes + lower_nodes

        # 计算投影后的实际边界
        if all_nodes:
            proj_coords = []
            for node in all_nodes:
                x, y, z = node['x'], node['y'], node['z']
                proj_x = x * cos30 - y * cos30
                proj_y = x * sin30 + y * sin30 + z
                proj_coords.append((proj_x, proj_y))

            min_proj_x = min(px for px, py in proj_coords)
            max_proj_x = max(px for px, py in proj_coords)
            min_proj_y = min(py for px, py in proj_coords)
            max_proj_y = max(py for px, py in proj_coords)

            proj_width = max_proj_x - min_proj_x
            proj_height = max_proj_y - min_proj_y
        else:
            # 备用方案:使用理论尺寸
            proj_width = span_x * cos30 + span_y * cos30
            proj_height = span_x * sin30 + span_y * sin30 + height
            min_proj_x = 0
            min_proj_y = 0

        # 计算缩放比例
        scale_x = available_width / (proj_width * 1.2)
        scale_y = available_height / (proj_height * 1.2)
        scale = min(scale_x, scale_y)

        # 居中偏移(考虑投影坐标系的最小值)
        center_offset_x = offset_x + (available_width - proj_width * scale) / 2 - min_proj_x * scale
        center_offset_y = offset_y + (available_height - proj_height * scale) / 2 - min_proj_y * scale

        # 等轴测投影函数
        def iso_project(x, y, z):
            """将3D坐标投影到等轴测视图"""
            iso_x = (x * cos30 - y * cos30) * scale + center_offset_x
            iso_y = (x * sin30 + y * sin30 + z) * scale + center_offset_y
            return iso_x, iso_y

        # 绘制所有杆件 (节点已在上面获取)
        # 构建节点ID到索引的映射 (节点ID从1开始，列表索引从0开始)
        node_id_to_idx = {}
        for idx, node in enumerate(all_nodes):
            node_id_to_idx[node['id']] = idx

        for member in members:
            node1_id, node2_id = member['nodes']
            # 使用映射获取正确的节点
            node1_idx = node_id_to_idx.get(node1_id)
            node2_idx = node_id_to_idx.get(node2_id)

            if node1_idx is None or node2_idx is None:
                print(f"    [WARNING] 杆件节点ID无效: {node1_id}, {node2_id}")
                continue

            node1 = all_nodes[node1_idx]
            node2 = all_nodes[node2_idx]

            x1, y1 = iso_project(node1['x'], node1['y'], node1['z'])
            x2, y2 = iso_project(node2['x'], node2['y'], node2['z'])

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y2, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)

    def _draw_front_view_3d(
        self, drawer, geometry_data, params,
        offset_x, offset_y, available_width, available_height
    ):
        """绘制正面图 (X-Z投影)"""
        import win32com.client
        import pythoncom

        print("    [DEBUG] 正面图绘制开始")

        span_x = params.get("span_x", 24000)
        height = params.get("height", 4000)

        # 计算缩放比例
        scale_x = available_width / (span_x * 1.2)
        scale_y = available_height / (height * 1.5)
        scale = min(scale_x, scale_y)

        print(f"    [DEBUG] span_x={span_x}, height={height}, scale={scale:.4f}")

        # 居中
        center_offset_x = offset_x + (available_width - span_x * scale) / 2
        center_offset_y = offset_y + 30

        # 绘制杆件（仅绘制X-Z平面的投影）
        members = geometry_data.get('members', [])
        upper_nodes = geometry_data.get('upper_nodes', [])
        lower_nodes = geometry_data.get('lower_nodes', [])
        all_nodes = upper_nodes + lower_nodes

        print(f"    [DEBUG] 节点数: {len(all_nodes)}, 杆件数: {len(members)}")

        if len(all_nodes) == 0:
            print("    [WARNING] 节点数为0，跳过绘制")
            return

        # 构建节点ID到索引的映射 (节点ID从1开始，列表索引从0开始)
        node_id_to_idx = {}
        for idx, node in enumerate(all_nodes):
            node_id_to_idx[node['id']] = idx

        # 计算实际节点坐标范围（用于标注）
        min_x = float('inf')
        max_x = float('-inf')
        min_z = float('inf')
        max_z = float('-inf')

        for node in all_nodes:
            min_x = min(min_x, node['x'])
            max_x = max(max_x, node['x'])
            min_z = min(min_z, node['z'])
            max_z = max(max_z, node['z'])

        for i, member in enumerate(members):
            node1_id, node2_id = member['nodes']

            # 使用映射获取正确的节点
            node1_idx = node_id_to_idx.get(node1_id)
            node2_idx = node_id_to_idx.get(node2_id)

            if node1_idx is None or node2_idx is None:
                print(f"    [WARNING] 杆件{i}节点ID无效: {node1_id}, {node2_id}")
                continue

            node1 = all_nodes[node1_idx]
            node2 = all_nodes[node2_idx]

            x1 = node1['x'] * scale + center_offset_x
            y1 = node1['z'] * scale + center_offset_y
            x2 = node2['x'] * scale + center_offset_x
            y2 = node2['z'] * scale + center_offset_y

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y2, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)

        print(f"    [DEBUG] 正面图绘制完成，共绘制{len(members)}根杆件")

        # Phase 6: 添加尺寸标注
        # 使用实际节点坐标范围
        actual_width = max_x - min_x
        actual_height = max_z - min_z
        actual_left_x = min_x * scale + center_offset_x
        actual_bottom_y = min_z * scale + center_offset_y

        # Phase 6: 添加尺寸标注 (已禁用 - 占用绘图空间导致图形溢出)
        # self._add_3d_view_dimensions(
        #     drawer,
        #     actual_width,
        #     actual_height,
        #     actual_left_x,
        #     actual_bottom_y,
        #     scale,
        #     "3D正面图"
        # )

    def _draw_side_view_3d(
        self, drawer, geometry_data, params,
        offset_x, offset_y, available_width, available_height
    ):
        """绘制侧面图 (Y-Z投影)"""
        import win32com.client
        import pythoncom

        print("    [DEBUG] 侧面图绘制开始")

        span_y = params.get("span_y", 12000)
        height = params.get("height", 4000)

        # 计算缩放比例
        scale_x = available_width / (span_y * 1.2)
        scale_y = available_height / (height * 1.5)
        scale = min(scale_x, scale_y)

        print(f"    [DEBUG] span_y={span_y}, height={height}, scale={scale:.4f}")

        # 居中
        center_offset_x = offset_x + (available_width - span_y * scale) / 2
        center_offset_y = offset_y + 30

        # 绘制杆件（仅绘制Y-Z平面的投影）
        members = geometry_data.get('members', [])
        upper_nodes = geometry_data.get('upper_nodes', [])
        lower_nodes = geometry_data.get('lower_nodes', [])
        all_nodes = upper_nodes + lower_nodes

        print(f"    [DEBUG] 节点数: {len(all_nodes)}, 杆件数: {len(members)}")

        if len(all_nodes) == 0:
            print("    [WARNING] 节点数为0，跳过绘制")
            return

        # 构建节点ID到索引的映射 (节点ID从1开始，列表索引从0开始)
        node_id_to_idx = {}
        for idx, node in enumerate(all_nodes):
            node_id_to_idx[node['id']] = idx

        # 计算实际节点坐标范围（用于标注）
        min_y = float('inf')
        max_y = float('-inf')
        min_z = float('inf')
        max_z = float('-inf')

        for node in all_nodes:
            min_y = min(min_y, node['y'])
            max_y = max(max_y, node['y'])
            min_z = min(min_z, node['z'])
            max_z = max(max_z, node['z'])

        for i, member in enumerate(members):
            node1_id, node2_id = member['nodes']

            # 使用映射获取正确的节点
            node1_idx = node_id_to_idx.get(node1_id)
            node2_idx = node_id_to_idx.get(node2_id)

            if node1_idx is None or node2_idx is None:
                print(f"    [WARNING] 杆件{i}节点ID无效: {node1_id}, {node2_id}")
                continue

            node1 = all_nodes[node1_idx]
            node2 = all_nodes[node2_idx]

            x1 = node1['y'] * scale + center_offset_x
            y1 = node1['z'] * scale + center_offset_y
            x2 = node2['y'] * scale + center_offset_x
            y2 = node2['z'] * scale + center_offset_y

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y2, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)

        print(f"    [DEBUG] 侧面图绘制完成，共绘制{len(members)}根杆件")

        # Phase 6: 添加尺寸标注
        # 使用实际节点坐标范围
        actual_width = max_y - min_y
        actual_height = max_z - min_z
        actual_left_x = min_y * scale + center_offset_x
        actual_bottom_y = min_z * scale + center_offset_y

        # Phase 6: 添加尺寸标注 (已禁用 - 占用绘图空间导致图形溢出)
        # self._add_3d_view_dimensions(
        #     drawer,
        #     actual_width,
        #     actual_height,
        #     actual_left_x,
        #     actual_bottom_y,
        #     scale,
        #     "3D侧面图"
        # )

    def _draw_chord_plan_view(
        self, drawer, geometry_data, params, chord_type,
        offset_x, offset_y, available_width, available_height
    ):
        """
        绘制弦杆平面图 (X-Y平面)

        Args:
            chord_type: 'upper' 或 'lower'
        """
        import win32com.client
        import pythoncom

        span_x = params.get("span_x", 24000)
        span_y = params.get("span_y", 12000)

        # 计算缩放比例
        scale_x = available_width / (span_x * 1.2)
        scale_y = available_height / (span_y * 1.2)
        scale = min(scale_x, scale_y)

        # 居中
        center_offset_x = offset_x + (available_width - span_x * scale) / 2
        center_offset_y = offset_y + (available_height - span_y * scale) / 2

        # 获取对应弦层的节点和杆件
        members = geometry_data.get('members', [])
        upper_nodes = geometry_data.get('upper_nodes', [])
        lower_nodes = geometry_data.get('lower_nodes', [])

        target_z = params.get("height", 4000) if chord_type == 'upper' else 0
        chord_members = [m for m in members if m['type'] in ['upper_chord', 'lower_chord']]

        # 绘制弦杆平面的杆件
        all_nodes = upper_nodes + lower_nodes

        for member in chord_members:
            node1_id, node2_id = member['nodes']
            node1 = all_nodes[node1_id]
            node2 = all_nodes[node2_id]

            # 只绘制目标层的杆件
            if node1['z'] == target_z and node2['z'] == target_z:
                x1 = node1['x'] * scale + center_offset_x
                y1 = node1['y'] * scale + center_offset_y
                x2 = node2['x'] * scale + center_offset_x
                y2 = node2['y'] * scale + center_offset_y

                start_point = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y1, 0]
                )
                end_point = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y2, 0]
                )
                drawer.model_space.AddLine(start_point, end_point)

        # 绘制节点（小圆圈）
        node_list = upper_nodes if chord_type == 'upper' else lower_nodes
        for node in node_list:
            x = node['x'] * scale + center_offset_x
            y = node['y'] * scale + center_offset_y

            center_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, 0]
            )
            # 绘制小圆表示节点（半径100mm按比例缩放）
            drawer.model_space.AddCircle(center_point, 100 * scale)

    def get_tool_description(self) -> str:
        """返回工具描述（用于LangChain）"""
        return """
        CAD图纸自动生成工具。
        输入：桁架参数（JSON格式）
        输出：符合国标的CAD图纸文件路径列表（DWG格式）
        """


# LangChain Tool包装
def create_cad_tool(output_dir: Optional[Path] = None):
    """创建可在LangChain中使用的CAD工具"""
    from langchain.tools import StructuredTool
    from pydantic import BaseModel, Field

    class CADInput(BaseModel):
        params: Dict[str, Any] = Field(description="桁架参数字典")

    tool = CADDrawingTool(output_dir=output_dir)

    return StructuredTool(
        name="cad_drawing",
        description=tool.get_tool_description(),
        func=tool.run,
        args_schema=CADInput
    )


if __name__ == "__main__":
    # 测试代码
    print("="*70)
    print("测试CADDrawingTool")
    print("="*70)

    # 测试参数
    test_params = {
        "truss_type": "simple",
        "span": 12000,
        "height": 2000,
        "segments": 6,
        "width": 1000,
        "project_name": "测试桁架工程"
    }

    # 创建工具实例
    tool = CADDrawingTool()

    # 运行CAD生成
    result = tool.run(test_params)

    # 打印结果
    print("\n" + "="*70)
    print("生成结果")
    print("="*70)
    print(json.dumps(result, indent=2, ensure_ascii=False))
