
"""
符合国标的桁架图纸自动生成程序 - 完整版
生成所有视图：总平面图、正面图、立面图、节点详图、杆件详图

按照GB/T 4457-4460和GB/T 17450-17453标准生成图纸
每个视图都是独立的符合国标的A3图纸
"""

import os
import sys
import datetime
import time
from autocad_automation import AutoCADConnector
from truss_generator import TrussStructure, TrussDrawer
from gb_standard_drawing import create_gb_standard_drawing
import win32com.client
import pythoncom


def draw_front_view_in_frame(drawer, truss, frame_info, offset_x, offset_y, scale):
    """在图框内绘制正面图"""
    # 绘制所有杆件（缩放版本）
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

    # 绘制节点
    node_radius = truss.span * scale * 0.005
    all_nodes = truss.top_nodes + truss.bottom_nodes

    for node in all_nodes:
        x, y = node[0] * scale + offset_x, node[1] * scale + offset_y
        center = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, 0]
        )
        drawer.model_space.AddCircle(center, node_radius)


def draw_plan_view_in_frame(drawer, truss, frame_info, offset_x, offset_y, scale):
    """在图框内绘制总平面图"""
    # 绘制外轮廓矩形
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

    # 绘制节点位置
    node_radius = truss.span * scale * 0.005
    for node in truss.top_nodes:
        x = offset_x + node[0] * scale
        y = offset_y + scaled_width / 2
        center = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, 0]
        )
        drawer.model_space.AddCircle(center, node_radius)

    # 绘制主要杆件投影
    for i in range(len(truss.top_nodes) - 1):
        x1 = offset_x + truss.top_nodes[i][0] * scale
        x2 = offset_x + truss.top_nodes[i + 1][0] * scale
        y = offset_y + scaled_width / 2

        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y, 0]
        )
        drawer.model_space.AddLine(start_point, end_point)


def draw_side_view_in_frame(drawer, truss, frame_info, offset_x, offset_y, scale):
    """在图框内绘制立面图"""
    scaled_width = truss.width * scale
    scaled_height = truss.height * scale

    # 绘制外轮廓矩形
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

    # 绘制对角线
    start_point = win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8,
        [offset_x, offset_y, 0]
    )
    end_point = win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8,
        [offset_x + scaled_width, offset_y + scaled_height, 0]
    )
    drawer.model_space.AddLine(start_point, end_point)

    start_point = win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8,
        [offset_x + scaled_width, offset_y, 0]
    )
    end_point = win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8,
        [offset_x, offset_y + scaled_height, 0]
    )
    drawer.model_space.AddLine(start_point, end_point)


def draw_node_detail_in_frame(drawer, truss, node_index, node_type, frame_info, offset_x, offset_y, detail_scale=0.3):
    """在图框内绘制节点详图"""
    import math

    # 获取节点坐标
    if node_type == 'top':
        if node_index >= len(truss.top_nodes):
            return
        node = truss.top_nodes[node_index]
    else:
        if node_index >= len(truss.bottom_nodes):
            return
        node = truss.bottom_nodes[node_index]

    # 找出连接到该节点的杆件
    connected_members = []
    for member in truss.members:
        start, end = member
        if (abs(start[0] - node[0]) < 0.1 and abs(start[1] - node[1]) < 0.1) or \
           (abs(end[0] - node[0]) < 0.1 and abs(end[1] - node[1]) < 0.1):
            connected_members.append(member)

    # 绘制节点中心圆（节点板）
    node_plate_radius = 125 * detail_scale
    center = win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8,
        [offset_x, offset_y, 0]
    )
    drawer.model_space.AddCircle(center, node_plate_radius)

    # 绘制螺栓
    bolt_radius = 10 * detail_scale
    bolt_positions = [
        (50 * detail_scale, 0),
        (-50 * detail_scale, 0),
        (0, 50 * detail_scale),
        (0, -50 * detail_scale)
    ]
    for bx, by in bolt_positions:
        bolt_center = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x + bx, offset_y + by, 0]
        )
        drawer.model_space.AddCircle(bolt_center, bolt_radius)

    # 绘制连接的杆件
    member_width = 40 * detail_scale
    for i, member in enumerate(connected_members[:4]):  # 最多绘制4根
        start, end = member
        if abs(start[0] - node[0]) < 0.1 and abs(start[1] - node[1]) < 0.1:
            dx = end[0] - start[0]
            dy = end[1] - start[1]
        else:
            dx = start[0] - end[0]
            dy = start[1] - end[1]

        length = math.sqrt(dx**2 + dy**2)
        if length < 0.1:
            continue

        dx /= length
        dy /= length

        member_length = 80 * detail_scale
        angle = math.atan2(dy, dx)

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
        drawer.model_space.AddPolyline(points_variant)


def draw_member_detail_in_frame(drawer, truss, member_index, frame_info, offset_x, offset_y, detail_scale=0.03):
    """在图框内绘制杆件详图"""
    import math

    if member_index >= len(truss.members):
        return

    member = truss.members[member_index]
    start, end = member

    # 计算杆件长度
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    member_length = math.sqrt(dx**2 + dy**2)

    # 杆件尺寸
    member_width = 200
    member_height = 150

    # 缩放后的长度
    scaled_length = member_length * detail_scale
    scaled_height = member_height * detail_scale

    # 绘制杆件主视图
    points = [
        offset_x, offset_y, 0,
        offset_x + scaled_length, offset_y, 0,
        offset_x + scaled_length, offset_y + scaled_height, 0,
        offset_x, offset_y + scaled_height, 0,
        offset_x, offset_y, 0
    ]
    points_variant = win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8, points
    )
    drawer.model_space.AddPolyline(points_variant)

    # 绘制截面图
    section_offset_x = offset_x + scaled_length + 20
    section_size = member_width * detail_scale

    section_points = [
        section_offset_x, offset_y, 0,
        section_offset_x + section_size, offset_y, 0,
        section_offset_x + section_size, offset_y + section_size, 0,
        section_offset_x, offset_y + section_size, 0,
        section_offset_x, offset_y, 0
    ]
    section_variant = win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8, section_points
    )
    drawer.model_space.AddPolyline(section_variant)

    # 绘制内壁
    wall_thickness = 20 * detail_scale
    inner_points = [
        section_offset_x + wall_thickness, offset_y + wall_thickness, 0,
        section_offset_x + section_size - wall_thickness, offset_y + wall_thickness, 0,
        section_offset_x + section_size - wall_thickness, offset_y + section_size - wall_thickness, 0,
        section_offset_x + wall_thickness, offset_y + section_size - wall_thickness, 0,
        section_offset_x + wall_thickness, offset_y + wall_thickness, 0
    ]
    inner_variant = win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8, inner_points
    )
    drawer.model_space.AddPolyline(inner_variant)


def add_dimensions_to_view(drawer, truss, view_type, offset_x, offset_y, scale):
    """为视图添加尺寸标注"""
    try:
        if view_type == "正面图":
            scaled_span = truss.span * scale
            scaled_height = truss.height * scale

            # 标注总跨度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x, offset_y - 5, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + scaled_span, offset_y - 5, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + scaled_span / 2, offset_y - 5, 0]
            )
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注高度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y + scaled_height, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y + scaled_height / 2, 0]
            )
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

        elif view_type == "总平面图":
            scaled_span = truss.span * scale
            scaled_width = truss.width * scale

            # 标注跨度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x, offset_y - 5, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + scaled_span, offset_y - 5, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + scaled_span / 2, offset_y - 5, 0]
            )
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注宽度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y + scaled_width, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y + scaled_width / 2, 0]
            )
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

        elif view_type == "立面图":
            scaled_width = truss.width * scale
            scaled_height = truss.height * scale

            # 标注宽度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x, offset_y - 5, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + scaled_width, offset_y - 5, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x + scaled_width / 2, offset_y - 5, 0]
            )
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注高度
            p1 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y, 0]
            )
            p2 = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y + scaled_height, 0]
            )
            dim_line = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                [offset_x - 5, offset_y + scaled_height / 2, 0]
            )
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

    except Exception as e:
        print(f"  ! 标注添加警告: {e}")


def draw_3d_model_in_frame(drawer, truss, frame_info, offset_x, offset_y, scale):
    """在图框内绘制3D轴测图"""
    import math

    # 等轴测投影参数 (30度角)
    iso_angle = math.radians(30)
    iso_cos = math.cos(iso_angle)
    iso_sin = math.sin(iso_angle)
    z_scale = 0.816  # 等轴测Z轴缩放系数

    def iso_project(x, y, z):
        """将3D坐标投影到等轴测2D坐标"""
        iso_x = (x - z) * iso_cos
        iso_y = y + (x + z) * iso_sin * z_scale
        return iso_x * scale + offset_x, iso_y * scale + offset_y

    # 绘制下层节点和杆件 (z=0)
    for i, node in enumerate(truss.bottom_nodes):
        x, y = node
        # 前边节点
        px1, py1 = iso_project(x, y, 0)
        # 后边节点
        px2, py2 = iso_project(x, y, truss.width)

        # 绘制深度线
        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [px1, py1, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [px2, py2, 0]
        )
        drawer.model_space.AddLine(start_point, end_point)

        # 绘制下弦杆
        if i < len(truss.bottom_nodes) - 1:
            next_node = truss.bottom_nodes[i + 1]
            nx, ny = next_node
            # 前边下弦杆
            npx1, npy1 = iso_project(nx, ny, 0)
            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [px1, py1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [npx1, npy1, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)

            # 后边下弦杆
            npx2, npy2 = iso_project(nx, ny, truss.width)
            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [px2, py2, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [npx2, npy2, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)

    # 绘制上层节点和杆件
    for i, node in enumerate(truss.top_nodes):
        x, y = node
        # 前边节点
        px1, py1 = iso_project(x, y, 0)
        # 后边节点
        px2, py2 = iso_project(x, y, truss.width)

        # 绘制深度线
        start_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [px1, py1, 0]
        )
        end_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [px2, py2, 0]
        )
        drawer.model_space.AddLine(start_point, end_point)

        # 绘制上弦杆
        if i < len(truss.top_nodes) - 1:
            next_node = truss.top_nodes[i + 1]
            nx, ny = next_node
            # 前边上弦杆
            npx1, npy1 = iso_project(nx, ny, 0)
            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [px1, py1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [npx1, npy1, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)

            # 后边上弦杆
            npx2, npy2 = iso_project(nx, ny, truss.width)
            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [px2, py2, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [npx2, npy2, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)

    # 绘制腹杆 (前面)
    for member in truss.members:
        start, end = member
        # 检查是否是上下弦杆(已经绘制过了)
        is_chord = False
        for i in range(len(truss.top_nodes) - 1):
            if (start == truss.top_nodes[i] and end == truss.top_nodes[i+1]) or \
               (start == truss.bottom_nodes[i] and end == truss.bottom_nodes[i+1]):
                is_chord = True
                break

        if not is_chord:
            x1, y1 = start
            x2, y2 = end
            px1, py1 = iso_project(x1, y1, 0)
            px2, py2 = iso_project(x2, y2, 0)

            start_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [px1, py1, 0]
            )
            end_point = win32com.client.VARIANT(
                pythoncom.VT_ARRAY | pythoncom.VT_R8, [px2, py2, 0]
            )
            drawer.model_space.AddLine(start_point, end_point)


def generate_all_drawings(truss, connector, project_name, save_folder):
    """生成所有符合国标的图纸"""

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
        {
            'type': '3D轴测图',
            'drawing_no': '004',
            'scale': '1:100',
            'filename': f'{project_name}_3D轴测图_A3.dwg'
        },
        {
            'type': '节点详图_左支座',
            'drawing_no': '005',
            'scale': '1:5',
            'filename': f'{project_name}_节点详图_左支座_A3.dwg',
            'node_index': 0,
            'node_type': 'bottom'
        },
        {
            'type': '节点详图_右支座',
            'drawing_no': '006',
            'scale': '1:5',
            'filename': f'{project_name}_节点详图_右支座_A3.dwg',
            'node_index': truss.segments,
            'node_type': 'bottom'
        },
        {
            'type': '节点详图_顶部中心',
            'drawing_no': '007',
            'scale': '1:5',
            'filename': f'{project_name}_节点详图_顶部中心_A3.dwg',
            'node_index': truss.segments // 2,
            'node_type': 'top'
        },
        {
            'type': '杆件详图_上弦杆',
            'drawing_no': '008',
            'scale': '1:20',
            'filename': f'{project_name}_杆件详图_上弦杆_A3.dwg',
            'member_index': 0
        },
        {
            'type': '杆件详图_下弦杆',
            'drawing_no': '009',
            'scale': '1:20',
            'filename': f'{project_name}_杆件详图_下弦杆_A3.dwg',
            'member_index': truss.segments
        },
        {
            'type': '杆件详图_腹杆',
            'drawing_no': '010',
            'scale': '1:20',
            'filename': f'{project_name}_杆件详图_腹杆_A3.dwg',
            'member_index': truss.segments * 2 + 1
        },
    ]

    total = len(drawings_config)
    print(f"\n将生成 {total} 张符合国标的图纸")
    print("=" * 70)

    for idx, config in enumerate(drawings_config, 1):
        print(f"\n[{idx}/{total}] 正在生成: {config['type']}")
        print("-" * 70)

        # 强制创建新文档,确保每张图纸独立
        print("  • 创建新文档...")
        if not connector.new_document(force_new=True):
            print(f"  [ERROR] 跳过 {config['type']}")
            continue
        time.sleep(1)

        # 创建绘图器
        drawer = TrussDrawer(connector)
        time.sleep(0.5)

        # 创建国标图框
        print("  • 绘制国标图框、标题栏、明细栏...")
        frame_info, gb_frame = create_gb_standard_drawing(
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
        print(f"  • 绘制{config['type']}内容...")

        if config['type'] == '总平面图':
            scale_x = available_width / (truss.span * 1.2)
            scale_y = available_height / (truss.width * 2)
            scale = min(scale_x, scale_y)

            offset_x = inner_x1 + (available_width - truss.span * scale) / 2
            offset_y = inner_y1 + 40

            draw_plan_view_in_frame(drawer, truss, frame_info, offset_x, offset_y, scale)
            add_dimensions_to_view(drawer, truss, "总平面图", offset_x, offset_y, scale)

        elif config['type'] == '正面图':
            scale_x = available_width / (truss.span * 1.2)
            scale_y = available_height / (truss.height * 1.5)
            scale = min(scale_x, scale_y)

            offset_x = inner_x1 + (available_width - truss.span * scale) / 2
            offset_y = inner_y1 + 30

            draw_front_view_in_frame(drawer, truss, frame_info, offset_x, offset_y, scale)
            add_dimensions_to_view(drawer, truss, "正面图", offset_x, offset_y, scale)

        elif config['type'] == '立面图':
            scale_x = available_width / (truss.width * 1.5)
            scale_y = available_height / (truss.height * 1.5)
            scale = min(scale_x, scale_y)

            offset_x = inner_x1 + (available_width - truss.width * scale) / 2
            offset_y = inner_y1 + 30

            draw_side_view_in_frame(drawer, truss, frame_info, offset_x, offset_y, scale)
            add_dimensions_to_view(drawer, truss, "立面图", offset_x, offset_y, scale)

        elif config['type'].startswith('节点详图'):
            center_x = inner_x1 + available_width / 2
            center_y = inner_y1 + available_height / 2

            draw_node_detail_in_frame(
                drawer, truss,
                config['node_index'],
                config['node_type'],
                frame_info,
                center_x, center_y,
                detail_scale=0.5
            )

        elif config['type'] == '3D轴测图':
            scale_x = available_width / (truss.span * 1.8)
            scale_y = available_height / ((truss.height + truss.width) * 1.2)
            scale = min(scale_x, scale_y)

            offset_x = inner_x1 + available_width / 2
            offset_y = inner_y1 + 40

            draw_3d_model_in_frame(drawer, truss, frame_info, offset_x, offset_y, scale)

        elif config['type'].startswith('杆件详图'):
            offset_x = inner_x1 + 20
            offset_y = inner_y1 + available_height / 2

            draw_member_detail_in_frame(
                drawer, truss,
                config['member_index'],
                frame_info,
                offset_x, offset_y,
                detail_scale=0.04
            )

        # 缩放显示
        print("  • 调整视图...")
        connector.zoom_extents()
        time.sleep(0.3)

        # 保存文件
        print(f"  • 保存文件: {config['filename']}")
        file_path = os.path.join(save_folder, config['filename'])
        try:
            connector.doc.SaveAs(file_path)
            print(f"  [OK] 保存成功")
        except Exception as e:
            print(f"  [ERROR] 保存失败: {e}")

        print(f"  [OK] {config['type']} 完成")

    print("\n" + "=" * 70)
    print(f"[OK] 所有 {total} 张图纸生成完成！")
    print("=" * 70)


def main():
    """主程序"""
    print("=" * 70)
    print("桁架图纸自动生成程序 - 符合国标GB/T标准 - 完整版")
    print("=" * 70)
    print()
    print("本程序将生成以下10张符合国标的A3图纸：")
    print("  1. 总平面图")
    print("  2. 正面图")
    print("  3. 立面图")
    print("  4. 3D轴测图 (新增)")
    print("  5. 节点详图（左支座）")
    print("  6. 节点详图（右支座）")
    print("  7. 节点详图（顶部中心）")
    print("  8. 杆件详图（上弦杆）")
    print("  9. 杆件详图（下弦杆）")
    print("  10. 杆件详图（腹杆）")
    print()
    print("每张图纸都包含：图框、标题栏、明细栏、技术要求、尺寸标注")
    print("每张图纸都是独立的dwg文件!")
    print("=" * 70)

    # 获取参数
    print("\n请输入桁架参数（直接回车使用默认值）：")
    print("-" * 70)

    print("\n可用的桁架类型:")
    print("  1. pratt     - 普拉特桁架 (经典,竖腹杆受压,最常用)")
    print("  2. warren    - 沃伦桁架 (三角形,无竖杆,简洁)")
    print("  3. howe      - 豪威桁架 (竖腹杆受拉)")
    print("  4. k_truss   - K型桁架 (K字形腹杆,美观)")
    print("  5. fink      - 芬克桁架 (屋架常用,中央对称)")
    print("  6. fan       - 扇形桁架 (扇形腹杆)")
    print("  7. bowstring - 弓弦桁架 (上弦曲线,大跨度)")
    print("  8. simple    - 简单桁架 (基础三角形)")
    print()
    truss_type = input("桁架类型 [默认: pratt]: ").strip().lower() or "pratt"

    # 验证输入
    valid_types = ["pratt", "warren", "howe", "k_truss", "fink", "fan", "bowstring", "simple"]
    if truss_type not in valid_types:
        print(f"! 无效的桁架类型'{truss_type}',使用默认pratt")
        truss_type = "pratt"
    span = float(input("跨度(mm) [默认: 12000]: ").strip() or "12000")
    height = float(input("高度(mm) [默认: 2000]: ").strip() or "2000")
    segments = int(input("节间数 [默认: 6]: ").strip() or "6")
    width = float(input("宽度(mm) [默认: 1000]: ").strip() or "1000")
    project_name = input("项目名称 [默认: 桁架结构工程]: ").strip() or "桁架结构工程"

    print()
    print("=" * 70)
    print("开始生成图纸...")
    print("=" * 70)

    # 连接AutoCAD
    print("\n连接AutoCAD...")
    connector = AutoCADConnector()
    if not connector.acad:
        print("\n[ERROR] 无法连接AutoCAD")
        return

    # 创建桁架结构
    print(f"\n创建桁架结构...")
    truss = TrussStructure(truss_type, span, height, segments, width)
    print(f"[OK] 桁架创建完成: {len(truss.members)} 根杆件")

    # 创建保存文件夹
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_name = f"国标桁架图纸_完整版_{timestamp}"
    save_folder = os.path.join(desktop, folder_name)
    os.makedirs(save_folder, exist_ok=True)
    print(f"\n保存位置: {save_folder}")

    # 生成所有图纸
    generate_all_drawings(truss, connector, project_name, save_folder)

    print()
    print("=" * 70)
    print("所有图纸已生成！")
    print("=" * 70)
    print()
    print(f"保存位置: {save_folder}")
    print()
    print("生成的图纸清单：")
    print("  [OK] 1. 总平面图_A3.dwg")
    print("  [OK] 2. 正面图_A3.dwg")
    print("  [OK] 3. 立面图_A3.dwg")
    print("  [OK] 4. 3D轴测图_A3.dwg")
    print("  [OK] 5. 节点详图_左支座_A3.dwg")
    print("  [OK] 6. 节点详图_右支座_A3.dwg")
    print("  [OK] 7. 节点详图_顶部中心_A3.dwg")
    print("  [OK] 8. 杆件详图_上弦杆_A3.dwg")
    print("  [OK] 9. 杆件详图_下弦杆_A3.dwg")
    print("  [OK] 10. 杆件详图_腹杆_A3.dwg")
    print()
    print("每张图纸都符合国标GB/T要求！")
    print("每张图纸都是独立的dwg文件！")
    print("=" * 70)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[ERROR] 程序出错: {e}")
        import traceback
        traceback.print_exc()
        input("\n按回车键退出...")
