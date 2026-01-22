"""
符合国标GB/T的桁架图纸绘制模块
严格遵循《GB/T 4457-4460》和《GB/T 17450-17453》等国家制图标准
"""

import win32com.client
import pythoncom
import datetime


class GBStandardFrame:
    """国标图框和标题栏绘制类"""

    def __init__(self, model_space, doc):
        """
        初始化国标图框

        Args:
            model_space: AutoCAD模型空间
            doc: AutoCAD文档对象
        """
        self.model_space = model_space
        self.doc = doc

    def add_text_with_style(self, text, point, height):
        """
        添加文字并设置样式,确保中文正确显示

        Args:
            text: 文字内容
            point: 插入点
            height: 文字高度

        Returns:
            文字对象
        """
        # 创建文字对象
        text_obj = self.model_space.AddText(str(text), point, height)

        # 设置文字样式为Standard，确保使用配置的中文字体
        try:
            text_obj.StyleName = "Standard"
        except:
            pass

        # 多重保险：尝试多种方式设置中文字体，确保显示正常 - 加强版
        font_set_success = False

        # 方法1: 先检查并强制设置样式的大字体
        try:
            text_styles = self.doc.TextStyles
            std_style = text_styles.Item("Standard")
            # 如果没有大字体，强制设置
            if std_style.BigFontFile == "":
                try:
                    std_style.fontFile = "txt.shx"
                    std_style.BigFontFile = "gbcbig.shx"
                    font_set_success = True
                except:
                    pass
        except:
            pass

        # 方法2: 尝试使用.shx字体 + 中文大字体（最可靠，推荐）
        if not font_set_success:
            shx_configs = [
                ("txt.shx", "gbcbig.shx"),      # 国标仿宋，最推荐
                ("txt.shx", "gbenor.shx"),      # 国标等线
                ("simplex.shx", "gbcbig.shx"),  # 简化体+国标
                ("romans.shx", "gbcbig.shx"),   # 罗马体+国标
                ("txt.shx", "chineset.shx"),    # 繁体中文
            ]

            for font_file, big_font in shx_configs:
                try:
                    text_obj.SetFont(font_file, False, False, 134, 0)  # 134是GB2312字符集
                    # 设置大字体文件（关键！）
                    try:
                        # 通过文字样式设置大字体
                        text_styles = self.doc.TextStyles
                        std_style = text_styles.Item("Standard")
                        std_style.fontFile = font_file
                        std_style.BigFontFile = big_font
                        font_set_success = True
                        break
                    except:
                        pass
                except:
                    continue

        # 方法3: 如果.shx失败，尝试Windows TrueType字体
        if not font_set_success:
            ttf_fonts = [
                "SimSun",           # 宋体（最常用）
                "宋体",
                "SimHei",           # 黑体
                "黑体",
                "Microsoft YaHei",  # 微软雅黑
                "微软雅黑",
                "FangSong",         # 仿宋
                "仿宋",
                "KaiTi",            # 楷体
                "楷体",
                "Arial Unicode MS", # 通用Unicode字体
            ]
            for font_name in ttf_fonts:
                try:
                    text_obj.SetFont(font_name, False, False, 134, 0)
                    font_set_success = True
                    break
                except:
                    continue

        # 方法4: 最后的保险
        if not font_set_success:
            try:
                text_obj.Font = "SimSun"
            except:
                pass

        return text_obj

    def draw_a3_frame(self, offset_x=0, offset_y=0):
        """
        绘制A3图幅(420x297mm)的标准图框
        按照GB/T 14689-2008标准

        Args:
            offset_x, offset_y: 图框偏移
        """
        # A3图幅尺寸（横向）
        width = 420
        height = 297

        # 图框边距（GB标准：左侧25mm用于装订，其他边10mm）
        margin_left = 25
        margin_right = 10
        margin_top = 10
        margin_bottom = 10

        # 外框
        outer_points = [
            offset_x, offset_y, 0,
            offset_x + width, offset_y, 0,
            offset_x + width, offset_y + height, 0,
            offset_x, offset_y + height, 0,
            offset_x, offset_y, 0
        ]
        outer_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, outer_points
        )
        outer_line = self.model_space.AddPolyline(outer_variant)
        outer_line.ConstantWidth = 0.7  # 外框线宽0.7mm

        # 内框
        inner_x1 = offset_x + margin_left
        inner_y1 = offset_y + margin_bottom
        inner_x2 = offset_x + width - margin_right
        inner_y2 = offset_y + height - margin_top

        inner_points = [
            inner_x1, inner_y1, 0,
            inner_x2, inner_y1, 0,
            inner_x2, inner_y2, 0,
            inner_x1, inner_y2, 0,
            inner_x1, inner_y1, 0
        ]
        inner_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, inner_points
        )
        inner_line = self.model_space.AddPolyline(inner_variant)
        inner_line.ConstantWidth = 0.5  # 内框线宽0.5mm

        return {
            'outer': (offset_x, offset_y, width, height),
            'inner': (inner_x1, inner_y1, inner_x2 - inner_x1, inner_y2 - inner_y1),
            'inner_x1': inner_x1,
            'inner_y1': inner_y1,
            'inner_x2': inner_x2,
            'inner_y2': inner_y2
        }

    def draw_title_block(self, frame_info, project_name="桁架结构",
                         drawing_name="正面图", drawing_no="001",
                         designer="", checker="", approver="",
                         company="", scale="1:100", material="Q345B"):
        """
        绘制符合GB/T 10609.1标准的标题栏
        位置：图框右下角

        Args:
            frame_info: 图框信息字典
            project_name: 项目名称
            drawing_name: 图纸名称
            drawing_no: 图号
            designer: 设计人
            checker: 校对人
            approver: 审核人
            company: 单位名称
            scale: 比例
            material: 材料
        """
        # 标题栏尺寸（GB标准）
        title_block_width = 180
        title_block_height = 56

        # 标题栏位置（右下角）
        x = frame_info['inner_x2'] - title_block_width
        y = frame_info['inner_y1']

        # 绘制标题栏外框
        block_points = [
            x, y, 0,
            x + title_block_width, y, 0,
            x + title_block_width, y + title_block_height, 0,
            x, y + title_block_height, 0,
            x, y, 0
        ]
        block_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, block_points
        )
        block_line = self.model_space.AddPolyline(block_variant)
        block_line.ConstantWidth = 0.5

        # 分隔线
        # 水平分隔线
        h_lines = [
            y + 7,   # 第1条
            y + 14,  # 第2条
            y + 42,  # 第3条（大标题上方）
        ]
        for ly in h_lines:
            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, ly, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x + title_block_width, ly, 0]
            )
            self.model_space.AddLine(start_point, end_point)

        # 垂直分隔线
        v_positions = [
            x + 18,  # 第1列
            x + 36,  # 第2列
            x + 54,  # 第3列
            x + 90,  # 第4列（项目名称右侧）
        ]

        for lx in v_positions[:-1]:  # 前3条线从底到第3水平线
            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [lx, y, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [lx, y + 14, 0]
            )
            self.model_space.AddLine(start_point, end_point)

        # 第4条线（项目名称右侧）
        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [v_positions[-1], y, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [v_positions[-1], y + 42, 0]
        )
        self.model_space.AddLine(start_point, end_point)

        # 填写标题栏内容
        # 使用add_text_with_style方法确保中文正确显示

        # 图名（最大字体，顶部居中）
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [x + 5, y + 46, 0]
        )
        self.add_text_with_style(drawing_name, text_point, 7)

        # 项目名称
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [x + 5, y + 30, 0]
        )
        self.add_text_with_style(project_name, text_point, 5)

        # 图号
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [x + 95, y + 30, 0]
        )
        self.add_text_with_style(f"图号: {drawing_no}", text_point, 3.5)

        # 比例
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [x + 95, y + 20, 0]
        )
        self.add_text_with_style(f"比例: {scale}", text_point, 3.5)

        # 材料
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [x + 95, y + 10, 0]
        )
        self.add_text_with_style(f"材料: {material}", text_point, 3.5)

        # 底部行（设计、校对、审核、日期）
        labels = ["设计", "校对", "审核"]
        values = [designer, checker, approver]

        for i, (label, value) in enumerate(zip(labels, values)):
            # 标签
            text_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [x + 2 + i * 18, y + 8.5, 0]
            )
            self.add_text_with_style(label, text_point, 2.5)

            # 值
            if value:
                text_point = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8,
                    [x + 2 + i * 18, y + 2, 0]
                )
                self.add_text_with_style(value, text_point, 2.5)

        # 日期
        date_str = datetime.datetime.now().strftime("%Y-%m-%d")
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [x + 56, y + 8.5, 0]
        )
        self.add_text_with_style("日期", text_point, 2.5)

        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [x + 56, y + 2, 0]
        )
        self.add_text_with_style(date_str, text_point, 2.5)

        # 单位名称（如果有）
        if company:
            text_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [x + 5, y + 16, 0]
            )
            self.add_text_with_style(company, text_point, 3.5)

    def draw_parts_list(self, frame_info, parts_data):
        """
        绘制明细栏（位于标题栏上方）
        按照GB/T 10609.2标准

        Args:
            frame_info: 图框信息
            parts_data: 零部件数据列表，格式：
                       [{'no': '1', 'name': '上弦杆', 'spec': '□200x200x20',
                         'material': 'Q345B', 'qty': '7', 'note': ''}]
        """
        if not parts_data:
            return

        # 明细栏尺寸
        list_width = 180
        row_height = 7
        header_height = 7

        # 列宽分配
        col_widths = [15, 40, 45, 30, 20, 30]  # 序号、名称、规格、材料、数量、备注

        # 明细栏位置（标题栏上方）
        x = frame_info['inner_x2'] - list_width
        title_top = frame_info['inner_y1'] + 56  # 标题栏高度
        y = title_top

        total_height = header_height + len(parts_data) * row_height

        # 外框
        frame_points = [
            x, y, 0,
            x + list_width, y, 0,
            x + list_width, y + total_height, 0,
            x, y + total_height, 0,
            x, y, 0
        ]
        frame_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, frame_points
        )
        self.model_space.AddPolyline(frame_variant)

        # 表头
        headers = ["序号", "名称", "规格", "材料", "数量", "备注"]
        current_x = x

        # 垂直分隔线
        for width in col_widths[:-1]:
            current_x += width
            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [current_x, y, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [current_x, y + total_height, 0]
            )
            self.model_space.AddLine(start_point, end_point)

        # 表头水平线
        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y + header_height, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x + list_width, y + header_height, 0]
        )
        self.model_space.AddLine(start_point, end_point)

        # 填写表头文字
        current_x = x
        for i, header in enumerate(headers):
            text_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [current_x + 2, y + total_height - header_height + 2, 0]
            )
            self.add_text_with_style(header, text_point, 2.5)
            current_x += col_widths[i]

        # 数据行水平线
        for i in range(1, len(parts_data) + 1):
            ly = y + total_height - header_height - i * row_height
            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, ly, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x + list_width, ly, 0]
            )
            self.model_space.AddLine(start_point, end_point)

        # 填写数据
        for i, part in enumerate(parts_data):
            current_y = y + total_height - header_height - (i + 1) * row_height + 2
            current_x = x

            values = [
                part.get('no', ''),
                part.get('name', ''),
                part.get('spec', ''),
                part.get('material', ''),
                part.get('qty', ''),
                part.get('note', '')
            ]

            for j, value in enumerate(values):
                text_point = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8,
                    [current_x + 2, current_y, 0]
                )
                self.add_text_with_style(str(value), text_point, 2.5)
                current_x += col_widths[j]

    def draw_technical_requirements(self, frame_info, requirements):
        """
        绘制技术要求栏
        位置：图框左下角

        Args:
            frame_info: 图框信息
            requirements: 技术要求列表
        """
        if not requirements:
            # 默认技术要求
            requirements = [
                "1. 未注明倒角均为C2",
                "2. 未注明圆角均为R3",
                "3. 焊缝质量等级：二级",
                "4. 焊后去除焊渣、飞溅，打磨平整",
                "5. 所有焊接材料应与母材匹配",
                "6. 除锈等级：Sa2.5级",
                "7. 防腐涂层：环氧富锌底漆+面漆",
            ]

        # 技术要求栏尺寸
        req_width = 120
        req_height = min(7 * len(requirements) + 10, 60)  # 限制最大高度

        x = frame_info['inner_x1']
        y = frame_info['inner_y1']

        # 外框
        frame_points = [
            x, y, 0,
            x + req_width, y, 0,
            x + req_width, y + req_height, 0,
            x, y + req_height, 0,
            x, y, 0
        ]
        frame_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, frame_points
        )
        self.model_space.AddPolyline(frame_variant)

        # 标题
        title_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [x + 2, y + req_height - 7, 0]
        )
        self.add_text_with_style("技术要求", title_point, 3.5)

        # 标题下划线
        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y + req_height - 8, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x + req_width, y + req_height - 8, 0]
        )
        self.model_space.AddLine(start_point, end_point)

        # 填写要求内容
        current_y = y + req_height - 12
        for req in requirements:
            if current_y < y + 2:  # 空间不足则停止
                break
            text_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [x + 2, current_y, 0]
            )
            self.add_text_with_style(req, text_point, 2.5)
            current_y -= 5


def create_gb_standard_drawing(model_space, doc, truss, drawing_type="正面图",
                                project_name="桁架结构工程", drawing_no="001"):
    """
    创建符合国标的完整图纸

    Args:
        model_space: AutoCAD模型空间
        doc: AutoCAD文档
        truss: 桁架结构对象
        drawing_type: 图纸类型
        project_name: 项目名称
        drawing_no: 图号

    Returns:
        frame_info: 图框信息，用于后续在图框内绘图
    """
    gb_frame = GBStandardFrame(model_space, doc)

    # 绘制A3图框
    frame_info = gb_frame.draw_a3_frame(0, 0)

    # 准备明细栏数据
    parts_data = []
    if drawing_type == "正面图":
        # 计算杆件数量
        top_chord_count = truss.segments
        bottom_chord_count = truss.segments
        vertical_count = truss.segments + 1
        diagonal_count = truss.segments

        parts_data = [
            {'no': '1', 'name': '上弦杆', 'spec': '□200×200×20',
             'material': 'Q345B', 'qty': str(top_chord_count), 'note': '焊接'},
            {'no': '2', 'name': '下弦杆', 'spec': '□200×200×20',
             'material': 'Q345B', 'qty': str(bottom_chord_count), 'note': '焊接'},
            {'no': '3', 'name': '腹杆', 'spec': '□150×150×16',
             'material': 'Q345B', 'qty': str(vertical_count + diagonal_count), 'note': '焊接'},
            {'no': '4', 'name': '节点板', 'spec': 'δ10',
             'material': 'Q345B', 'qty': str((truss.segments + 1) * 2), 'note': ''},
            {'no': '5', 'name': '高强螺栓', 'spec': 'M20',
             'material': '10.9S', 'qty': '若干', 'note': 'GB/T1228'},
        ]

    # 绘制明细栏
    gb_frame.draw_parts_list(frame_info, parts_data)

    # 绘制技术要求
    requirements = [
        "1. 未注明倒角均为C2",
        "2. 焊缝质量等级：二级，按GB/T 5185",
        "3. 焊后去除焊渣、飞溅，打磨平整",
        "4. 焊接材料应与母材匹配",
        "5. 除锈等级：Sa2.5级",
        "6. 防腐：环氧富锌底漆80μm+面漆60μm",
        "7. 尺寸单位：毫米(mm)",
    ]
    gb_frame.draw_technical_requirements(frame_info, requirements)

    # 绘制标题栏
    scale_dict = {
        "正面图": "1:100",
        "立面图": "1:50",
        "总平面图": "1:100",
        "节点详图": "1:5",
        "杆件详图": "1:20"
    }

    gb_frame.draw_title_block(
        frame_info,
        project_name=project_name,
        drawing_name=drawing_type,
        drawing_no=drawing_no,
        designer="",
        checker="",
        approver="",
        company="",
        scale=scale_dict.get(drawing_type, "1:100"),
        material="Q345B"
    )

    return frame_info, gb_frame
