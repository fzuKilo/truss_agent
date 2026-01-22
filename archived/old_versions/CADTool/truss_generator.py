"""
桁架结构自动生成程序
支持多种桁架类型，自动生成正面图、立面图和3D模型
"""

import win32com.client
import pythoncom
import math


class TrussStructure:
    """桁架结构数据模型"""

    def __init__(self, truss_type, span, height, segments, width=1000):
        """
        初始化桁架结构

        Args:
            truss_type: 桁架类型 (pratt, howe, warren, k_truss, simple)
            span: 跨度 (mm)
            height: 桁架高度 (mm)
            segments: 节间数量
            width: 桁架宽度/厚度 (mm)，用于3D模型
        """
        self.truss_type = truss_type
        self.span = span
        self.height = height
        self.segments = segments
        self.width = width
        self.segment_length = span / segments

        # 节点和杆件
        self.top_nodes = []  # 上弦节点
        self.bottom_nodes = []  # 下弦节点
        self.members = []  # 杆件 (起点, 终点)

        self._generate_nodes()
        self._generate_members()

    def _generate_nodes(self):
        """生成节点坐标"""
        # 下弦节点 (从左到右)
        for i in range(self.segments + 1):
            x = i * self.segment_length
            y = 0
            self.bottom_nodes.append((x, y))

        # 上弦节点 (从左到右)
        for i in range(self.segments + 1):
            x = i * self.segment_length
            y = self.height
            self.top_nodes.append((x, y))

    def _generate_members(self):
        """根据桁架类型生成杆件连接"""
        if self.truss_type == "pratt":
            self._generate_pratt_truss()
        elif self.truss_type == "howe":
            self._generate_howe_truss()
        elif self.truss_type == "warren":
            self._generate_warren_truss()
        elif self.truss_type == "k_truss":
            self._generate_k_truss()
        elif self.truss_type == "simple":
            self._generate_simple_truss()
        elif self.truss_type == "fink":
            self._generate_fink_truss()
        elif self.truss_type == "fan":
            self._generate_fan_truss()
        elif self.truss_type == "bowstring":
            self._generate_bowstring_truss()
        else:
            raise ValueError(f"不支持的桁架类型: {self.truss_type}")

    def _generate_pratt_truss(self):
        """生成普拉特桁架 (竖腹杆受压，斜腹杆受拉)"""
        # 上弦杆
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.top_nodes[i + 1]))

        # 下弦杆
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.bottom_nodes[i + 1]))

        # 竖腹杆
        for i in range(self.segments + 1):
            self.members.append((self.bottom_nodes[i], self.top_nodes[i]))

        # 斜腹杆 (从下到上，向右倾斜)
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.top_nodes[i + 1]))

    def _generate_howe_truss(self):
        """生成豪威桁架 (竖腹杆受拉，斜腹杆受压)"""
        # 上弦杆
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.top_nodes[i + 1]))

        # 下弦杆
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.bottom_nodes[i + 1]))

        # 竖腹杆
        for i in range(self.segments + 1):
            self.members.append((self.bottom_nodes[i], self.top_nodes[i]))

        # 斜腹杆 (从上到下，向右倾斜)
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.bottom_nodes[i + 1]))

    def _generate_warren_truss(self):
        """生成沃伦桁架 (三角形腹杆系统，无竖杆)"""
        # 上弦杆
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.top_nodes[i + 1]))

        # 下弦杆
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.bottom_nodes[i + 1]))

        # 斜腹杆 (交替方向)
        for i in range(self.segments):
            if i % 2 == 0:
                # 向上倾斜
                self.members.append((self.bottom_nodes[i], self.top_nodes[i + 1]))
            else:
                # 向下倾斜
                self.members.append((self.top_nodes[i], self.bottom_nodes[i + 1]))

    def _generate_k_truss(self):
        """生成K型桁架"""
        # 上弦杆
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.top_nodes[i + 1]))

        # 下弦杆
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.bottom_nodes[i + 1]))

        # K型腹杆
        for i in range(self.segments):
            mid_height = self.height / 2
            mid_x = (i + 0.5) * self.segment_length

            # 中间节点
            mid_node = (mid_x, mid_height)

            # 从下弦到中间节点
            self.members.append((self.bottom_nodes[i], mid_node))
            # 从中间节点到上弦
            self.members.append((mid_node, self.top_nodes[i]))
            # 从中间节点到下一个下弦
            if i < self.segments:
                self.members.append((mid_node, self.bottom_nodes[i + 1]))

    def _generate_simple_truss(self):
        """生成简单三角形桁架"""
        # 上弦杆
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.top_nodes[i + 1]))

        # 下弦杆
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.bottom_nodes[i + 1]))

        # 简单斜杆
        for i in range(self.segments + 1):
            if i < len(self.top_nodes):
                self.members.append((self.bottom_nodes[i], self.top_nodes[i]))

    def _generate_fink_truss(self):
        """生成芬克桁架 (屋架常用,中央对称)"""
        # 上弦杆
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.top_nodes[i + 1]))

        # 下弦杆
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.bottom_nodes[i + 1]))

        # 芬克桁架特点:中央对称,腹杆呈扇形
        mid_segment = self.segments // 2

        # 左半部分:从左支座到中心顶点
        for i in range(mid_segment):
            # 从下弦到中心顶点
            self.members.append((self.bottom_nodes[i], self.top_nodes[mid_segment]))

        # 右半部分:从中心顶点到右支座
        for i in range(mid_segment, self.segments + 1):
            # 从中心顶点到下弦
            self.members.append((self.top_nodes[mid_segment], self.bottom_nodes[i]))

        # 竖腹杆在两端
        self.members.append((self.bottom_nodes[0], self.top_nodes[0]))
        self.members.append((self.bottom_nodes[self.segments], self.top_nodes[self.segments]))

    def _generate_fan_truss(self):
        """生成扇形桁架 (所有腹杆从一个支点发出)"""
        # 上弦杆
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.top_nodes[i + 1]))

        # 下弦杆
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.bottom_nodes[i + 1]))

        # 扇形腹杆:从左支座发出
        for i in range(1, self.segments + 1):
            self.members.append((self.bottom_nodes[0], self.top_nodes[i]))

        # 右侧竖杆
        self.members.append((self.bottom_nodes[self.segments], self.top_nodes[self.segments]))

    def _generate_bowstring_truss(self):
        """生成弓弦桁架 (上弦为曲线,适合大跨度)"""
        import math

        # 重新生成上弦节点(抛物线形)
        self.top_nodes = []
        for i in range(self.segments + 1):
            x = i * self.segment_length
            # 抛物线方程: y = h * (1 - 4*(x/L - 0.5)^2)
            normalized_x = x / self.span
            y = self.height * (1 - 4 * (normalized_x - 0.5) ** 2)
            self.top_nodes.append((x, y))

        # 清空已有杆件
        self.members = []

        # 上弦杆(曲线)
        for i in range(self.segments):
            self.members.append((self.top_nodes[i], self.top_nodes[i + 1]))

        # 下弦杆(直线)
        for i in range(self.segments):
            self.members.append((self.bottom_nodes[i], self.bottom_nodes[i + 1]))

        # 竖腹杆
        for i in range(self.segments + 1):
            self.members.append((self.bottom_nodes[i], self.top_nodes[i]))

        # 斜腹杆
        for i in range(self.segments):
            if i % 2 == 0:
                self.members.append((self.bottom_nodes[i], self.top_nodes[i + 1]))
            else:
                self.members.append((self.top_nodes[i], self.bottom_nodes[i + 1]))


class TrussDrawer:
    """桁架绘图类"""

    def __init__(self, connector):
        """
        初始化桁架绘图器

        Args:
            connector: AutoCADConnector实例
        """
        self.connector = connector
        self.model_space = connector.model_space
        self.acad = connector.acad
        self.doc = connector.doc

    def add_text_with_chinese_support(self, text, point, height):
        """
        添加支持中文显示的文字对象 - 加强版

        Args:
            text: 文字内容
            point: 插入点坐标
            height: 文字高度

        Returns:
            文字对象
        """
        # 创建文字对象
        text_obj = self.model_space.AddText(str(text), point, height)

        # 设置文字样式为Standard（已配置中文字体）
        try:
            text_obj.StyleName = "Standard"
        except:
            pass

        # 强制设置中文字体 - 多重保险机制
        font_set = False

        # 方法1: 直接设置文字对象的字体文件（最有效）
        try:
            text_styles = self.doc.TextStyles
            std_style = text_styles.Item("Standard")

            # 确保Standard样式使用中文字体
            if std_style.BigFontFile == "":
                # 如果没有设置大字体，强制设置
                shx_configs = [
                    ("txt.shx", "gbcbig.shx"),
                    ("simplex.shx", "gbcbig.shx"),
                ]
                for font_file, big_font in shx_configs:
                    try:
                        std_style.fontFile = font_file
                        std_style.BigFontFile = big_font
                        font_set = True
                        break
                    except:
                        continue
        except:
            pass

        # 方法2: 使用.shx + 大字体（强制设置）
        if not font_set:
            shx_configs = [
                ("txt.shx", "gbcbig.shx"),      # 国标仿宋，最推荐
                ("txt.shx", "gbenor.shx"),      # 国标等线
                ("simplex.shx", "gbcbig.shx"),  # 简化体+国标
                ("romans.shx", "gbcbig.shx"),   # 罗马体+国标
                ("txt.shx", "chineset.shx"),    # 繁体中文
            ]

            for font_file, big_font in shx_configs:
                try:
                    # 尝试直接设置文字对象字体
                    text_obj.SetFont(font_file, False, False, 134, 0)  # 134=GB2312
                    # 同时设置样式的大字体
                    try:
                        text_styles = self.doc.TextStyles
                        std_style = text_styles.Item("Standard")
                        std_style.fontFile = font_file
                        std_style.BigFontFile = big_font
                    except:
                        pass
                    font_set = True
                    break
                except:
                    continue

        # 方法3: 使用TrueType字体（备用方案）
        if not font_set:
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
                    font_set = True
                    break
                except:
                    continue

        # 方法4: 最后的保险 - 直接修改文字对象属性
        if not font_set:
            try:
                # 尝试设置字体名称属性
                text_obj.Font = "SimSun"
            except:
                pass

        return text_obj

    def draw_front_view(self, truss, offset_x=0, offset_y=0):
        """
        绘制桁架正面图 (主视图)

        Args:
            truss: TrussStructure实例
            offset_x: X方向偏移
            offset_y: Y方向偏移
        """
        print(f"\n正在绘制正面图...")

        # 绘制所有杆件
        for member in truss.members:
            start, end = member
            x1, y1 = start[0] + offset_x, start[1] + offset_y
            x2, y2 = end[0] + offset_x, end[1] + offset_y

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y2, 0]
            )
            self.model_space.AddLine(start_point, end_point)

        # 绘制节点 (用小圆表示)
        node_radius = truss.span * 0.005  # 节点半径为跨度的0.5%
        all_nodes = truss.top_nodes + truss.bottom_nodes

        for node in all_nodes:
            x, y = node[0] + offset_x, node[1] + offset_y
            center = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, 0]
            )
            self.model_space.AddCircle(center, node_radius)

        print(f"[OK] 正面图绘制完成: 跨度{truss.span}mm, 高度{truss.height}mm")

    def draw_side_view(self, truss, offset_x=0, offset_y=0):
        """
        绘制桁架立面图 (侧视图)

        Args:
            truss: TrussStructure实例
            offset_x: X方向偏移
            offset_y: Y方向偏移
        """
        print(f"\n正在绘制立面图...")

        # 立面图显示桁架的宽度和高度
        # 绘制外轮廓矩形
        points = [
            offset_x, offset_y, 0,
            offset_x + truss.width, offset_y, 0,
            offset_x + truss.width, offset_y + truss.height, 0,
            offset_x, offset_y + truss.height, 0,
            offset_x, offset_y, 0
        ]
        points_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, points
        )
        self.model_space.AddPolyline(points_variant)

        # 绘制节点位置的垂直线 (表示杆件截面)
        for node in truss.top_nodes:
            x = offset_x + truss.width / 2
            y1 = offset_y + truss.height
            y2 = offset_y

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y2, 0]
            )
            line = self.model_space.AddLine(start_point, end_point)

        # 绘制对角线表示桁架内部
        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x, offset_y, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x + truss.width, offset_y + truss.height, 0]
        )
        self.model_space.AddLine(start_point, end_point)

        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x + truss.width, offset_y, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x, offset_y + truss.height, 0]
        )
        self.model_space.AddLine(start_point, end_point)

        print(f"[OK] 立面图绘制完成: 宽度{truss.width}mm, 高度{truss.height}mm")

    def draw_plan_view(self, truss, offset_x=0, offset_y=0):
        """
        绘制桁架总平面图 (顶视图)

        Args:
            truss: TrussStructure实例
            offset_x: X方向偏移
            offset_y: Y方向偏移
        """
        print(f"\n正在绘制总平面图...")

        # 绘制外轮廓矩形 (从上往下看，显示跨度和宽度)
        points = [
            offset_x, offset_y, 0,
            offset_x + truss.span, offset_y, 0,
            offset_x + truss.span, offset_y + truss.width, 0,
            offset_x, offset_y + truss.width, 0,
            offset_x, offset_y, 0
        ]
        points_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, points
        )
        self.model_space.AddPolyline(points_variant)

        # 绘制节点位置 (上弦节点和下弦节点在平面图中重合)
        node_radius = truss.span * 0.005
        for node in truss.top_nodes:
            x = offset_x + node[0]
            y = offset_y + truss.width / 2
            center = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, 0]
            )
            self.model_space.AddCircle(center, node_radius)

        # 绘制主要杆件的投影 (简化显示)
        # 上弦杆
        for i in range(len(truss.top_nodes) - 1):
            x1 = offset_x + truss.top_nodes[i][0]
            x2 = offset_x + truss.top_nodes[i + 1][0]
            y = offset_y + truss.width / 2

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y, 0]
            )
            self.model_space.AddLine(start_point, end_point)

        # 绘制两侧边界线
        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x, offset_y, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x + truss.span, offset_y, 0]
        )
        self.model_space.AddLine(start_point, end_point)

        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x, offset_y + truss.width, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x + truss.span, offset_y + truss.width, 0]
        )
        self.model_space.AddLine(start_point, end_point)

        print(f"[OK] 总平面图绘制完成: 跨度{truss.span}mm, 宽度{truss.width}mm")

    def draw_node_detail(self, truss, node_index, node_type, offset_x=0, offset_y=0, scale=5):
        """
        绘制节点详图 (放大显示节点连接细节)

        Args:
            truss: TrussStructure实例
            node_index: 节点索引
            node_type: 节点类型 ('top' 或 'bottom')
            offset_x: X方向偏移
            offset_y: Y方向偏移
            scale: 放大倍数
        """
        print(f"\n正在绘制节点详图...")

        # 获取节点坐标
        if node_type == 'top':
            if node_index >= len(truss.top_nodes):
                print(f"! 节点索引超出范围")
                return
            node = truss.top_nodes[node_index]
        else:
            if node_index >= len(truss.bottom_nodes):
                print(f"! 节点索引超出范围")
                return
            node = truss.bottom_nodes[node_index]

        # 找出所有连接到该节点的杆件
        connected_members = []
        for member in truss.members:
            start, end = member
            if (abs(start[0] - node[0]) < 0.1 and abs(start[1] - node[1]) < 0.1) or \
               (abs(end[0] - node[0]) < 0.1 and abs(end[1] - node[1]) < 0.1):
                connected_members.append(member)

        # 绘制节点中心圆
        node_plate_radius = 50 * scale  # 节点板半径
        center = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x, offset_y, 0]
        )
        self.model_space.AddCircle(center, node_plate_radius)

        # 绘制连接螺栓
        bolt_radius = 10 * scale
        bolt_positions = [
            (20 * scale, 0),
            (-20 * scale, 0),
            (0, 20 * scale),
            (0, -20 * scale)
        ]
        for bx, by in bolt_positions:
            bolt_center = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + bx, offset_y + by, 0]
            )
            self.model_space.AddCircle(bolt_center, bolt_radius)

        # 绘制连接的杆件 (简化表示)
        member_width = 30 * scale
        for i, member in enumerate(connected_members):
            start, end = member
            # 确定杆件方向
            if abs(start[0] - node[0]) < 0.1 and abs(start[1] - node[1]) < 0.1:
                dx = end[0] - start[0]
                dy = end[1] - start[1]
            else:
                dx = start[0] - end[0]
                dy = start[1] - end[1]

            length = math.sqrt(dx**2 + dy**2)
            if length < 0.1:
                continue

            # 归一化方向
            dx /= length
            dy /= length

            # 绘制杆件 (矩形表示)
            member_length = 150 * scale
            angle = math.atan2(dy, dx)

            # 矩形的四个角点
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
            hw = member_width / 2

            p1x = offset_x - hw * sin_a
            p1y = offset_y + hw * cos_a
            p2x = offset_x + hw * sin_a
            p2y = offset_y - hw * cos_a
            p3x = offset_x + hw * sin_a + member_length * cos_a
            p3y = offset_y - hw * cos_a + member_length * sin_a
            p4x = offset_x - hw * sin_a + member_length * cos_a
            p4y = offset_y + hw * cos_a + member_length * sin_a

            points = [p1x, p1y, 0, p2x, p2y, 0, p3x, p3y, 0, p4x, p4y, 0, p1x, p1y, 0]
            points_variant = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, points
            )
            self.model_space.AddPolyline(points_variant)

        # 添加节点编号文本（使用中文字体支持）
        text_height = 30 * scale
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x - 50 * scale, offset_y + 80 * scale, 0]
        )
        text_content = f"节点 {node_type.upper()}-{node_index}"
        text_obj = self.add_text_with_chinese_support(text_content, text_point, text_height)

        # 添加说明文本（使用中文字体支持）
        detail_text_height = 20 * scale
        detail_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x - 50 * scale, offset_y + 120 * scale, 0]
        )
        detail_content = f"连接杆件数: {len(connected_members)}"
        self.add_text_with_chinese_support(detail_content, detail_point, detail_text_height)

        print(f"[OK] 节点详图绘制完成: {node_type.upper()}-{node_index}, 连接{len(connected_members)}根杆件")

    def draw_member_detail(self, truss, member_index, offset_x=0, offset_y=0):
        """
        绘制杆件详图 (显示杆件截面和尺寸)

        Args:
            truss: TrussStructure实例
            member_index: 杆件索引
            offset_x: X方向偏移
            offset_y: Y方向偏移
        """
        print(f"\n正在绘制杆件详图...")

        if member_index >= len(truss.members):
            print(f"! 杆件索引超出范围")
            return

        member = truss.members[member_index]
        start, end = member

        # 计算杆件长度
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        member_length = math.sqrt(dx**2 + dy**2)

        # 绘制杆件立面图 (简化为矩形)
        member_width = 200  # 杆件宽度
        member_height = 150  # 杆件高度

        # 主视图 - 杆件长度视图
        main_view_y = offset_y
        points = [
            offset_x, main_view_y, 0,
            offset_x + member_length, main_view_y, 0,
            offset_x + member_length, main_view_y + member_height, 0,
            offset_x, main_view_y + member_height, 0,
            offset_x, main_view_y, 0
        ]
        points_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, points
        )
        self.model_space.AddPolyline(points_variant)

        # 绘制截面图 (方形或圆形钢管)
        section_offset_x = offset_x + member_length + 500
        section_offset_y = main_view_y

        # 方形截面
        section_points = [
            section_offset_x, section_offset_y, 0,
            section_offset_x + member_width, section_offset_y, 0,
            section_offset_x + member_width, section_offset_y + member_width, 0,
            section_offset_x, section_offset_y + member_width, 0,
            section_offset_x, section_offset_y, 0
        ]
        section_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, section_points
        )
        self.model_space.AddPolyline(section_variant)

        # 绘制内壁 (显示管壁厚度)
        wall_thickness = 20
        inner_points = [
            section_offset_x + wall_thickness, section_offset_y + wall_thickness, 0,
            section_offset_x + member_width - wall_thickness, section_offset_y + wall_thickness, 0,
            section_offset_x + member_width - wall_thickness, section_offset_y + member_width - wall_thickness, 0,
            section_offset_x + wall_thickness, section_offset_y + member_width - wall_thickness, 0,
            section_offset_x + wall_thickness, section_offset_y + wall_thickness, 0
        ]
        inner_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, inner_points
        )
        self.model_space.AddPolyline(inner_variant)

        # 绘制对角线 (表示截面)
        diag1_start = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [section_offset_x, section_offset_y, 0]
        )
        diag1_end = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [section_offset_x + member_width, section_offset_y + member_width, 0]
        )
        self.model_space.AddLine(diag1_start, diag1_end)

        diag2_start = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [section_offset_x + member_width, section_offset_y, 0]
        )
        diag2_end = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [section_offset_x, section_offset_y + member_width, 0]
        )
        self.model_space.AddLine(diag2_start, diag2_end)

        # 添加尺寸标注
        try:
            # 标注杆件长度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x, main_view_y - 200, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + member_length, main_view_y - 200, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + member_length / 2, main_view_y - 200, 0]
            )
            self.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注截面宽度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [section_offset_x, section_offset_y - 150, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [section_offset_x + member_width, section_offset_y - 150, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [section_offset_x + member_width / 2, section_offset_y - 150, 0]
            )
            self.model_space.AddDimAligned(p1, p2, dim_line)
        except Exception as e:
            print(f"! 标注添加失败: {e}")

        # 添加文本说明（使用中文字体支持）
        text_height = 100
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x, main_view_y + member_height + 150, 0]
        )
        text_content = f"杆件 #{member_index}"
        self.add_text_with_chinese_support(text_content, text_point, text_height)

        # 添加详细信息（使用中文字体支持）
        detail_text_height = 70
        detail_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x, main_view_y + member_height + 280, 0]
        )
        detail_content = f"长度: {member_length:.1f}mm, 规格: {member_width}x{member_width}x{wall_thickness}"
        self.add_text_with_chinese_support(detail_content, detail_point, detail_text_height)

        # 添加截面标题（使用中文字体支持）
        section_text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [section_offset_x, section_offset_y + member_width + 100, 0]
        )
        section_text = "截面图"
        self.add_text_with_chinese_support(section_text, section_text_point, text_height)

        print(f"[OK] 杆件详图绘制完成: 杆件#{member_index}, 长度{member_length:.1f}mm")

    def draw_3d_model(self, truss, offset_x=0, offset_y=0, offset_z=0):
        """
        绘制桁架3D模型

        Args:
            truss: TrussStructure实例
            offset_x, offset_y, offset_z: 三维偏移
        """
        print(f"\n正在绘制3D模型...")

        member_diameter = truss.span * 0.01  # 杆件直径为跨度的1%

        # 绘制所有杆件为3D圆柱
        for i, member in enumerate(truss.members):
            start, end = member
            x1, y1 = start[0] + offset_x, start[1] + offset_y
            x2, y2 = end[0] + offset_x, end[1] + offset_y

            # 计算杆件长度和方向
            dx = x2 - x1
            dy = y2 - y1
            length = math.sqrt(dx**2 + dy**2)

            if length < 1:  # 跳过长度太小的杆件
                continue

            # 计算旋转角度
            angle = math.atan2(dy, dx)

            # 绘制圆柱体 (沿Z轴)
            center = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [x1, y1, offset_z]
            )

            try:
                # 创建圆柱
                cylinder = self.model_space.AddCylinder(
                    center, member_diameter / 2, length
                )

                # 旋转圆柱到正确的方向
                # 旋转轴
                axis_start = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8,
                    [x1, y1, offset_z]
                )
                axis_end = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8,
                    [x1, y1, offset_z + 1]
                )

                # 绕Y轴旋转
                cylinder.Rotate3D(axis_start, axis_end, math.pi/2 - angle)

            except Exception as e:
                # 如果3D操作失败，使用3D线代替
                start_3d = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8,
                    [x1, y1, offset_z]
                )
                end_3d = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8,
                    [x2, y2, offset_z]
                )
                self.model_space.AddLine(start_3d, end_3d)

        # 在节点处绘制球体
        node_radius = member_diameter * 0.8
        all_nodes = list(set(truss.top_nodes + truss.bottom_nodes))

        for node in all_nodes:
            x, y = node[0] + offset_x, node[1] + offset_y
            center = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [x, y, offset_z]
            )
            try:
                self.model_space.AddSphere(center, node_radius)
            except:
                pass  # 如果球体创建失败，跳过

        print(f"[OK] 3D模型绘制完成")

    def add_dimensions(self, truss, offset_x=0, offset_y=0):
        """
        添加尺寸标注

        Args:
            truss: TrussStructure实例
            offset_x: X方向偏移
            offset_y: Y方向偏移
        """
        print(f"\n正在添加尺寸标注...")

        try:
            # 标注总跨度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x, offset_y - truss.height * 0.3, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + truss.span, offset_y - truss.height * 0.3, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + truss.span / 2, offset_y - truss.height * 0.3, 0]
            )
            self.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注高度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - truss.span * 0.1, offset_y, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - truss.span * 0.1, offset_y + truss.height, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - truss.span * 0.1, offset_y + truss.height / 2, 0]
            )
            self.model_space.AddDimAligned(p1, p2, dim_line)

            print(f"[OK] 尺寸标注添加完成")
        except Exception as e:
            print(f"! 标注添加失败: {e}")

    def add_title_block(self, truss, project_name="桁架结构设计", offset_x=0, offset_y=0):
        """
        添加图纸标题栏

        Args:
            truss: TrussStructure实例
            project_name: 项目名称
            offset_x: X方向偏移
            offset_y: Y方向偏移
        """
        print(f"\n正在添加图纸标题栏...")

        # 标题栏尺寸
        block_width = 3000
        block_height = 800
        block_x = offset_x
        block_y = offset_y - 1500

        # 绘制标题栏外框
        points = [
            block_x, block_y, 0,
            block_x + block_width, block_y, 0,
            block_x + block_width, block_y + block_height, 0,
            block_x, block_y + block_height, 0,
            block_x, block_y, 0
        ]
        points_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, points
        )
        self.model_space.AddPolyline(points_variant)

        # 添加分隔线
        line_y = block_y + block_height / 2
        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [block_x, line_y, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [block_x + block_width, line_y, 0]
        )
        self.model_space.AddLine(start_point, end_point)

        # 添加标题文本（使用中文字体支持）
        title_height = 150
        title_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [block_x + 150, block_y + block_height - 200, 0]
        )
        self.add_text_with_chinese_support(project_name, title_point, title_height)

        # 添加项目信息（使用中文字体支持）
        info_height = 80
        info_texts = [
            f"桁架类型: {truss.truss_type.upper()}",
            f"跨度: {truss.span}mm",
            f"高度: {truss.height}mm",
            f"宽度: {truss.width}mm",
            f"节间数: {truss.segments}",
            f"杆件总数: {len(truss.members)}"
        ]

        x_offset = block_x + 150
        y_start = block_y + block_height / 2 - 150
        for i, text in enumerate(info_texts):
            text_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [x_offset + (i % 3) * 900, y_start - (i // 3) * 120, 0]
            )
            self.add_text_with_chinese_support(text, text_point, info_height)

        # 添加日期和生成信息（使用中文字体支持）
        import datetime
        date_text = f"生成日期: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}"
        date_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [block_x + 150, block_y + 100, 0]
        )
        self.add_text_with_chinese_support(date_text, date_point, 60)

        print(f"[OK] 图纸标题栏添加完成")

    def add_legend(self, offset_x=0, offset_y=0):
        """
        添加图例

        Args:
            offset_x: X方向偏移
            offset_y: Y方向偏移
        """
        print(f"\n正在添加图例...")

        legend_width = 1500
        legend_height = 600
        legend_x = offset_x
        legend_y = offset_y - 2500

        # 绘制图例外框
        points = [
            legend_x, legend_y, 0,
            legend_x + legend_width, legend_y, 0,
            legend_x + legend_width, legend_y + legend_height, 0,
            legend_x, legend_y + legend_height, 0,
            legend_x, legend_y, 0
        ]
        points_variant = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, points
        )
        self.model_space.AddPolyline(points_variant)

        # 添加图例标题（使用中文字体支持）
        title_height = 100
        title_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [legend_x + 100, legend_y + legend_height - 150, 0]
        )
        self.add_text_with_chinese_support("图例", title_point, title_height)

        # 添加图例项（使用中文字体支持）
        item_height = 70
        items = [
            ("━━", "上弦杆/下弦杆"),
            ("╱", "斜腹杆"),
            ("│", "竖腹杆"),
            ("●", "节点")
        ]

        y_pos = legend_y + legend_height - 300
        for symbol, description in items:
            # 符号
            symbol_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [legend_x + 100, y_pos, 0]
            )
            self.add_text_with_chinese_support(symbol, symbol_point, item_height)

            # 说明
            desc_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [legend_x + 400, y_pos, 0]
            )
            self.add_text_with_chinese_support(description, desc_point, item_height)

            y_pos -= 120

        print(f"[OK] 图例添加完成")


def main():
    """主程序"""
    print("=" * 70)
    print("桁架结构自动生成程序")
    print("=" * 70)

    # 导入AutoCAD连接器
    from autocad_automation import AutoCADConnector

    # 连接到AutoCAD
    connector = AutoCADConnector()
    if not connector.acad:
        print("\n无法连接到AutoCAD，程序退出")
        return

    drawer = TrussDrawer(connector)

    print("\n可用的桁架类型:")
    print("1. pratt    - 普拉特桁架 (竖腹杆受压，斜腹杆受拉)")
    print("2. howe     - 豪威桁架 (竖腹杆受拉，斜腹杆受压)")
    print("3. warren   - 沃伦桁架 (三角形腹杆系统)")
    print("4. k_truss  - K型桁架")
    print("5. simple   - 简单三角形桁架")

    while True:
        try:
            print("\n" + "=" * 70)

            # 获取用户输入
            truss_type = input("\n桁架类型 (pratt/howe/warren/k_truss/simple): ").strip().lower()
            if truss_type not in ["pratt", "howe", "warren", "k_truss", "simple"]:
                print("无效的桁架类型，请重新输入")
                continue

            span = float(input("跨度 (mm): "))
            height = float(input("高度 (mm): "))
            segments = int(input("节间数量: "))
            width = float(input("桁架宽度 (mm) [默认1000]: ") or "1000")

            # 创建桁架结构
            print(f"\n正在生成 {truss_type} 桁架结构...")
            truss = TrussStructure(truss_type, span, height, segments, width)
            print(f"[OK] 桁架结构计算完成: {len(truss.members)} 根杆件")

            # 询问绘制选项
            print("\n请选择要绘制的视图:")
            draw_plan = input("1. 绘制总平面图? (y/n) [默认y]: ").strip().lower() or "y"
            draw_front = input("2. 绘制正面图? (y/n) [默认y]: ").strip().lower() or "y"
            draw_side = input("3. 绘制立面图? (y/n) [默认y]: ").strip().lower() or "y"
            draw_node = input("4. 绘制节点详图? (y/n) [默认n]: ").strip().lower() or "n"
            draw_member = input("5. 绘制杆件详图? (y/n) [默认n]: ").strip().lower() or "n"
            draw_3d = input("6. 绘制3D模型? (y/n) [默认n]: ").strip().lower() or "n"
            add_dims = input("7. 添加尺寸标注? (y/n) [默认y]: ").strip().lower() or "y"

            # 计算布局偏移 - 使用更合理的排列方式
            offset_x = 0
            offset_y = 0
            col_spacing = span * 1.5  # 列间距
            row_spacing = max(height * 2.5, 3000)  # 行间距

            current_row = 0
            current_col = 0

            # 第一行：总平面图和正面图
            if draw_plan == "y":
                drawer.draw_plan_view(truss, current_col * col_spacing, current_row * row_spacing)
                current_col += 1

            if draw_front == "y":
                drawer.draw_front_view(truss, current_col * col_spacing, current_row * row_spacing)
                if add_dims == "y":
                    drawer.add_dimensions(truss, current_col * col_spacing, current_row * row_spacing)
                current_col += 1

            # 第二行：立面图
            if draw_side == "y":
                current_row += 1
                current_col = 0
                drawer.draw_side_view(truss, current_col * col_spacing, current_row * row_spacing)
                current_col += 1

            # 第三行：节点详图和杆件详图
            if draw_node == "y":
                print("\n请选择要绘制的节点:")
                node_type = input("节点类型 (top/bottom) [默认top]: ").strip().lower() or "top"
                node_index = int(input(f"节点索引 (0-{len(truss.top_nodes)-1}): ") or "0")

                current_row += 1
                current_col = 0
                drawer.draw_node_detail(truss, node_index, node_type,
                                      current_col * col_spacing, current_row * row_spacing)
                current_col += 1

            if draw_member == "y":
                print("\n请选择要绘制的杆件:")
                member_index = int(input(f"杆件索引 (0-{len(truss.members)-1}): ") or "0")

                if draw_node != "y":
                    current_row += 1
                    current_col = 0
                drawer.draw_member_detail(truss, member_index,
                                        current_col * col_spacing, current_row * row_spacing)

            # 绘制3D模型（单独布局）
            if draw_3d == "y":
                drawer.draw_3d_model(truss, span * 2, 0, 0)

            # 添加标题栏和图例
            print("\n" + "=" * 70)
            add_title = input("是否添加图纸标题栏? (y/n) [默认y]: ").strip().lower() or "y"
            if add_title == "y":
                project_name = input("项目名称 [默认:桁架结构设计]: ").strip() or "桁架结构设计"
                drawer.add_title_block(truss, project_name, 0, 0)

            add_leg = input("是否添加图例? (y/n) [默认y]: ").strip().lower() or "y"
            if add_leg == "y":
                drawer.add_legend(0, 0)

            # 缩放显示
            connector.zoom_extents()

            print("\n" + "=" * 70)
            print("[OK] 桁架生成完成！")
            print("=" * 70)
            print(f"\n已生成视图:")
            if draw_plan == "y":
                print("  [OK] 总平面图")
            if draw_front == "y":
                print("  [OK] 正面图")
            if draw_side == "y":
                print("  [OK] 立面图")
            if draw_node == "y":
                print(f"  [OK] 节点详图 ({node_type.upper()}-{node_index})")
            if draw_member == "y":
                print(f"  [OK] 杆件详图 (#{member_index})")
            if draw_3d == "y":
                print("  [OK] 3D模型")
            if add_title == "y":
                print("  [OK] 图纸标题栏")
            if add_leg == "y":
                print("  [OK] 图例")
            print("=" * 70)

            # 询问是否继续
            cont = input("\n是否继续生成其他桁架? (y/n): ").strip().lower()
            if cont != "y":
                break

        except ValueError as e:
            print(f"输入错误: {e}")
        except Exception as e:
            print(f"发生错误: {e}")
            import traceback
            traceback.print_exc()

    print("\n程序已退出")


if __name__ == "__main__":
    main()
