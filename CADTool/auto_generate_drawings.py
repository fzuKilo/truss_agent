"""
桁架图纸自动生成程序（修复版）
自动在桌面创建文件夹，生成独立的图纸文件
每个视图保存为单独的DWG文件，包含详细标注
"""

import os
import datetime
import time
from autocad_automation import AutoCADConnector
from truss_generator import TrussStructure, TrussDrawer


def create_output_folders():
    """
    在桌面创建输出文件夹结构
    返回主文件夹路径和各子文件夹路径
    """
    # 获取桌面路径
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")

    # 创建主文件夹（带时间戳）
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    main_folder = os.path.join(desktop, f"桁架图纸_{timestamp}")

    # 创建子文件夹
    subfolders = {
        'plan': os.path.join(main_folder, "总平面图"),
        'front': os.path.join(main_folder, "正面图"),
        'side': os.path.join(main_folder, "立面图"),
        'node': os.path.join(main_folder, "节点详图"),
        'member': os.path.join(main_folder, "杆件详图")
    }

    # 创建所有文件夹
    os.makedirs(main_folder, exist_ok=True)
    for folder in subfolders.values():
        os.makedirs(folder, exist_ok=True)

    print(f"\n[OK] 已创建输出文件夹: {main_folder}")
    print(f"  包含子文件夹:")
    for name, path in subfolders.items():
        print(f"    - {os.path.basename(path)}")

    return main_folder, subfolders


def add_detailed_dimensions(drawer, truss, offset_x=0, offset_y=0, view_type='front'):
    """
    添加详细的尺寸标注

    Args:
        drawer: TrussDrawer实例
        truss: TrussStructure实例
        offset_x, offset_y: 偏移量
        view_type: 视图类型 ('front', 'side', 'plan')
    """
    import win32com.client
    import pythoncom

    try:
        # 设置标注精度和格式
        try:
            doc = drawer.connector.doc
            dim_style = doc.ActiveDimStyle

            # 设置标注单位格式
            dim_style.PrimaryUnitsPrecision = 0  # 0位小数,显示整数
            # 注意：不要直接设置TextHeight，而是使用DIMTXT系统变量
            # dim_style.TextHeight = 100  # 此属性可能导致错误
            dim_style.ArrowheadSize = 80  # 箭头大小
            try:
                dim_style.TextGap = 30  # 文字间距
            except:
                pass

            # 通过SetVariable设置文字高度
            try:
                doc.SetVariable("DIMTXT", 100)  # 标注文字高度
            except:
                pass

        except Exception as e:
            print(f"  ! 标注参数设置警告: {e}")

        if view_type == 'front':
            # 标注总跨度
            p1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x, offset_y - truss.height * 0.3, 0])
            p2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x + truss.span, offset_y - truss.height * 0.3, 0])
            dim_line = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                              [offset_x + truss.span / 2, offset_y - truss.height * 0.3, 0])
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注桁架高度
            p1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x - truss.span * 0.1, offset_y, 0])
            p2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x - truss.span * 0.1, offset_y + truss.height, 0])
            dim_line = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                              [offset_x - truss.span * 0.1, offset_y + truss.height / 2, 0])
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注每个节间长度
            for i in range(truss.segments):
                x1 = offset_x + i * truss.segment_length
                x2 = offset_x + (i + 1) * truss.segment_length
                y_dim = offset_y - truss.height * 0.15

                p1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y_dim, 0])
                p2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y_dim, 0])
                dim_line = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                                  [(x1 + x2) / 2, y_dim, 0])
                drawer.model_space.AddDimAligned(p1, p2, dim_line)

        elif view_type == 'side':
            # 标注宽度
            p1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x, offset_y - 300, 0])
            p2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x + truss.width, offset_y - 300, 0])
            dim_line = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                              [offset_x + truss.width / 2, offset_y - 300, 0])
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注高度
            p1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x - 200, offset_y, 0])
            p2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x - 200, offset_y + truss.height, 0])
            dim_line = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                              [offset_x - 200, offset_y + truss.height / 2, 0])
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

        elif view_type == 'plan':
            # 标注总跨度
            p1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x, offset_y - 300, 0])
            p2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x + truss.span, offset_y - 300, 0])
            dim_line = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                              [offset_x + truss.span / 2, offset_y - 300, 0])
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注宽度
            p1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x - 300, offset_y, 0])
            p2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                        [offset_x - 300, offset_y + truss.width, 0])
            dim_line = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                              [offset_x - 300, offset_y + truss.width / 2, 0])
            drawer.model_space.AddDimAligned(p1, p2, dim_line)

            # 标注节间距离
            for i in range(truss.segments):
                x1 = offset_x + i * truss.segment_length
                x2 = offset_x + (i + 1) * truss.segment_length
                y_dim = offset_y + truss.width + 200

                p1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x1, y_dim, 0])
                p2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x2, y_dim, 0])
                dim_line = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                                  [(x1 + x2) / 2, y_dim, 0])
                drawer.model_space.AddDimAligned(p1, p2, dim_line)

        print(f"  [OK] 已添加详细标注")
    except Exception as e:
        print(f"  ! 标注添加失败: {e}")


def generate_single_drawing(connector, truss, project_name, drawing_type, save_path, **kwargs):
    """
    生成单个图纸

    Args:
        connector: AutoCAD连接器
        truss: 桁架结构
        project_name: 项目名称
        drawing_type: 图纸类型
        save_path: 保存路径
        **kwargs: 其他参数
    """
    import win32com.client, pythoncom

    print(f"\n{'='*70}")
    print(f"正在生成: {drawing_type}")
    print(f"{'='*70}")

    # 创建新文档
    if not connector.new_document():
        print(f"  [ERROR] 创建文档失败")
        return None

    # 等待文档创建（增加等待时间）
    time.sleep(1)

    # 重新创建drawer
    drawer = TrussDrawer(connector)

    # 再等待一下确保drawer准备好
    time.sleep(0.5)

    try:
        # 根据类型绘制
        if drawing_type == "总平面图":
            drawer.draw_plan_view(truss, 0, 0)
            add_detailed_dimensions(drawer, truss, 0, 0, 'plan')
            drawer.add_title_block(truss, f"{project_name} - 总平面图", 0, 0)

            # 添加说明
            notes = [
                f"图纸名称: 总平面图（顶视图）",
                f"桁架类型: {truss.truss_type.upper()}",
                f"比例: 1:100",
                f"单位: 毫米(mm)"
            ]
            for i, note in enumerate(notes):
                text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                                    [100, -2000 - i * 150, 0])
                drawer.add_text_with_chinese_support(note, text_point, 80)

            file_name = f"总平面图_{truss.truss_type}.dwg"

        elif drawing_type == "正面图":
            drawer.draw_front_view(truss, 0, 0)
            add_detailed_dimensions(drawer, truss, 0, 0, 'front')
            drawer.add_title_block(truss, f"{project_name} - 正面图", 0, 0)
            drawer.add_legend(0, 0)

            notes = [
                f"图纸名称: 正面图（主视图）",
                f"桁架类型: {truss.truss_type.upper()}",
                f"节间数: {truss.segments}",
                f"杆件总数: {len(truss.members)}",
                f"比例: 1:100",
                f"单位: 毫米(mm)"
            ]
            for i, note in enumerate(notes):
                text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                                    [100, -2000 - i * 150, 0])
                drawer.add_text_with_chinese_support(note, text_point, 80)

            file_name = f"正面图_{truss.truss_type}.dwg"

        elif drawing_type == "立面图":
            drawer.draw_side_view(truss, 0, 0)
            add_detailed_dimensions(drawer, truss, 0, 0, 'side')
            drawer.add_title_block(truss, f"{project_name} - 立面图", 0, 0)

            notes = [
                f"图纸名称: 立面图（侧视图）",
                f"桁架宽度: {truss.width}mm",
                f"桁架高度: {truss.height}mm",
                f"比例: 1:50",
                f"单位: 毫米(mm)"
            ]
            for i, note in enumerate(notes):
                text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                                    [100, -2000 - i * 150, 0])
                drawer.add_text_with_chinese_support(note, text_point, 80)

            file_name = f"立面图_{truss.truss_type}.dwg"

        elif drawing_type.startswith("节点详图"):
            node_index = kwargs.get('node_index', 0)
            node_type = kwargs.get('node_type', 'top')
            description = kwargs.get('description', '节点')

            drawer.draw_node_detail(truss, node_index, node_type, 0, 0, scale=8)
            drawer.add_title_block(truss, f"{project_name} - {description}", 0, 0)

            notes = [
                f"图纸名称: 节点详图 - {description}",
                f"节点编号: {node_type.upper()}-{node_index}",
                f"节点板规格: Φ250mm x 10mm",
                f"螺栓规格: M20 高强螺栓",
                f"螺栓数量: 4个",
                f"比例: 1:5",
                f"单位: 毫米(mm)"
            ]
            for i, note in enumerate(notes):
                text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                                    [100, -3000 - i * 150, 0])
                drawer.add_text_with_chinese_support(note, text_point, 80)

            file_name = f"节点详图_{description.replace('节点', '')}_{node_type}{node_index}.dwg"

        elif drawing_type.startswith("杆件详图"):
            member_index = kwargs.get('member_index', 0)
            member_name = kwargs.get('member_name', '杆件')

            drawer.draw_member_detail(truss, member_index, 0, 0)
            drawer.add_title_block(truss, f"{project_name} - {member_name}详图", 0, 0)

            import math
            member = truss.members[member_index]
            start, end = member
            dx = end[0] - start[0]
            dy = end[1] - start[1]
            length = math.sqrt(dx**2 + dy**2)

            notes = [
                f"图纸名称: 杆件详图 - {member_name}",
                f"杆件编号: #{member_index}",
                f"杆件长度: {length:.1f}mm",
                f"杆件规格: □200x200x20",
                f"材质: Q345B",
                f"焊缝等级: 二级",
                f"比例: 1:20",
                f"单位: 毫米(mm)"
            ]
            for i, note in enumerate(notes):
                text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                                    [100, -1500 - i * 150, 0])
                drawer.add_text_with_chinese_support(note, text_point, 80)

            file_name = f"杆件详图_{member_name}_#{member_index}.dwg"

        # 缩放显示
        connector.zoom_extents()
        time.sleep(0.3)

        # 保存文件
        file_path = os.path.join(save_path, file_name)
        print(f"  保存文件: {file_name}")

        if connector.save_as(file_path):
            print(f"  [OK] {drawing_type} 生成成功")
            time.sleep(0.3)
            return file_path
        else:
            print(f"  [ERROR] {drawing_type} 保存失败")
            return None

    except Exception as e:
        print(f"  [ERROR] 生成失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """主程序"""
    print("=" * 70)
    print("          桁架图纸自动生成程序")
    print("          每个视图保存为独立DWG文件")
    print("=" * 70)

    # 获取用户输入
    print("\n请输入桁架参数:")
    print("-" * 70)

    truss_type = input("桁架类型 (pratt/howe/warren/k_truss/simple) [默认pratt]: ").strip().lower() or "pratt"
    span = float(input("跨度(mm) [默认12000]: ") or "12000")
    height = float(input("高度(mm) [默认2000]: ") or "2000")
    segments = int(input("节间数量 [默认6]: ") or "6")
    width = float(input("宽度(mm) [默认1000]: ") or "1000")
    project_name = input("项目名称 [默认:桁架结构设计]: ").strip() or "桁架结构设计"

    # 创建输出文件夹
    print("\n" + "=" * 70)
    print("创建输出文件夹")
    print("=" * 70)
    main_folder, subfolders = create_output_folders()

    # 创建桁架结构
    print("\n" + "=" * 70)
    print("创建桁架结构")
    print("=" * 70)
    truss = TrussStructure(truss_type, span, height, segments, width)
    print(f"[OK] 桁架结构创建完成")
    print(f"  类型: {truss_type}")
    print(f"  杆件数: {len(truss.members)}")

    # 连接AutoCAD
    print("\n" + "=" * 70)
    print("连接AutoCAD")
    print("=" * 70)
    connector = AutoCADConnector()
    if not connector.acad:
        print("\n[ERROR] 无法连接AutoCAD，程序退出")
        input("\n按回车键退出...")
        return

    # 生成所有图纸
    generated_files = []

    try:
        # 1. 生成总平面图
        file_path = generate_single_drawing(connector, truss, project_name, "总平面图", subfolders['plan'])
        if file_path:
            generated_files.append(('总平面图', file_path))

        # 2. 生成正面图
        file_path = generate_single_drawing(connector, truss, project_name, "正面图", subfolders['front'])
        if file_path:
            generated_files.append(('正面图', file_path))

        # 3. 生成立面图
        file_path = generate_single_drawing(connector, truss, project_name, "立面图", subfolders['side'])
        if file_path:
            generated_files.append(('立面图', file_path))

        # 4. 生成节点详图
        key_nodes = [
            (0, 'bottom', '左支座节点'),
            (segments, 'bottom', '右支座节点'),
            (segments // 2, 'top', '顶部中心节点'),
            (segments // 2, 'bottom', '底部中心节点')
        ]

        for node_index, node_type, description in key_nodes:
            if node_index < len(truss.top_nodes) and node_index < len(truss.bottom_nodes):
                file_path = generate_single_drawing(
                    connector, truss, project_name, "节点详图",
                    subfolders['node'],
                    node_index=node_index,
                    node_type=node_type,
                    description=description
                )
                if file_path:
                    generated_files.append(('节点详图', file_path))

        # 5. 生成杆件详图
        member_types = [
            (0, '上弦杆'),
            (segments, '下弦杆'),
            (segments * 2, '腹杆')
        ]

        for member_index, member_name in member_types:
            if member_index < len(truss.members):
                file_path = generate_single_drawing(
                    connector, truss, project_name, "杆件详图",
                    subfolders['member'],
                    member_index=member_index,
                    member_name=member_name
                )
                if file_path:
                    generated_files.append(('杆件详图', file_path))

    except Exception as e:
        print(f"\n[ERROR] 生成过程中出错: {e}")
        import traceback
        traceback.print_exc()

    # 打印总结
    print("\n" + "=" * 70)
    print("生成完成！")
    print("=" * 70)
    print(f"\n输出文件夹: {main_folder}")
    print(f"\n共生成 {len(generated_files)} 个图纸文件:")

    by_type = {}
    for drawing_type, file_path in generated_files:
        if drawing_type not in by_type:
            by_type[drawing_type] = []
        by_type[drawing_type].append(os.path.basename(file_path))

    for drawing_type, files in by_type.items():
        print(f"\n【{drawing_type}】 {len(files)}个文件")
        for f in files:
            print(f"  [OK] {f}")

    if len(generated_files) == 0:
        print("\n[ERROR] 没有成功生成任何文件")
        print("  请检查AutoCAD是否正常运行")
        print("  查看上面的错误信息")
    else:
        print("\n" + "=" * 70)
        print("所有图纸已保存到桌面文件夹中！")
        print("=" * 70)

    input("\n按回车键退出...")


if __name__ == "__main__":
    main()
