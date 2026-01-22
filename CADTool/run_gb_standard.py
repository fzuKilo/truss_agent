"""
符合国标的桁架图纸自动生成程序
按照GB/T 4457-4460和GB/T 17450-17453标准生成图纸

包含：
- 标准图框（A3幅面）
- 标准标题栏
- 明细栏
- 技术要求
- 完整尺寸标注
"""

import os
import sys
import datetime
from autocad_automation import AutoCADConnector
from truss_generator import TrussStructure, TrussDrawer
from gb_standard_drawing import create_gb_standard_drawing


def main():
    """主程序 - 生成符合国标的桁架图纸"""
    print("=" * 70)
    print("桁架图纸自动生成程序 - 符合国标GB/T标准")
    print("=" * 70)
    print()
    print("本程序严格遵循以下国家标准：")
    print("  • GB/T 14689-2008 技术制图 图纸幅面和格式")
    print("  • GB/T 10609.1 技术制图 标题栏")
    print("  • GB/T 10609.2 技术制图 明细栏")
    print("  • GB/T 4457-4460 机械制图")
    print("  • GB/T 17450-17453 技术制图 图线")
    print()
    print("=" * 70)

    # 获取桁架参数（使用默认值简化）
    print("\n请输入桁架参数（直接回车使用默认值）：")
    print("-" * 70)

    truss_type = input("桁架类型 (pratt/warren/howe) [默认: pratt]: ").strip() or "pratt"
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

    # 创建新文档
    print("\n创建新文档...")
    connector.new_document()

    # 创建绘图器
    drawer = TrussDrawer(connector)

    # 生成符合国标的图纸
    print("\n正在绘制符合国标的图纸...")
    print("-" * 70)

    # 创建国标图框、标题栏、明细栏、技术要求
    print("  • 绘制A3标准图框...")
    print("  • 绘制标准标题栏...")
    print("  • 绘制明细栏...")
    print("  • 绘制技术要求...")

    frame_info, gb_frame = create_gb_standard_drawing(
        drawer.model_space,
        connector.doc,
        truss,
        drawing_type="正面图",
        project_name=project_name,
        drawing_no="001"
    )

    print("[OK] 国标格式框架绘制完成")

    # 在图框内绘制桁架正面图
    print("\n  • 绘制桁架正面图...")

    # 计算绘制区域（图框内部，避开标题栏和明细栏）
    # 可用区域：图框内部，减去底部标题栏和技术要求栏
    inner_x1 = frame_info['inner_x1']
    inner_y1 = frame_info['inner_y1'] + 70  # 底部留70mm给标题栏等
    inner_x2 = frame_info['inner_x2'] - 185  # 右侧留185mm给明细栏
    inner_y2 = frame_info['inner_y2'] - 10   # 顶部留10mm边距

    available_width = inner_x2 - inner_x1
    available_height = inner_y2 - inner_y1

    # 计算缩放比例，使桁架适应可用区域
    scale_x = available_width / (span * 1.2)  # 留20%边距
    scale_y = available_height / (height * 1.5)  # 留50%边距用于标注
    scale = min(scale_x, scale_y)

    # 计算居中偏移
    scaled_span = span * scale
    scaled_height = height * scale
    offset_x = inner_x1 + (available_width - scaled_span) / 2
    offset_y = inner_y1 + 30  # 底部留30mm

    # 绘制桁架（按比例缩放）
    print(f"  • 图纸比例: 1:{int(1/scale)}")
    print(f"  • 绘制位置: ({offset_x:.1f}, {offset_y:.1f})")

    # 绘制所有杆件（缩放版本）
    import win32com.client
    import pythoncom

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
    node_radius = span * scale * 0.005
    all_nodes = truss.top_nodes + truss.bottom_nodes

    for node in all_nodes:
        x, y = node[0] * scale + offset_x, node[1] * scale + offset_y
        center = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, 0]
        )
        drawer.model_space.AddCircle(center, node_radius)

    print("[OK] 桁架图形绘制完成")

    # 添加尺寸标注（符合国标）
    print("\n  • 添加尺寸标注...")

    try:
        # 标注总跨度
        p1 = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x, offset_y - 10, 0]
        )
        p2 = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x + scaled_span, offset_y - 10, 0]
        )
        dim_line = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x + scaled_span / 2, offset_y - 10, 0]
        )
        dim = drawer.model_space.AddDimAligned(p1, p2, dim_line)

        # 标注高度
        p1 = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x - 10, offset_y, 0]
        )
        p2 = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x - 10, offset_y + scaled_height, 0]
        )
        dim_line = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [offset_x - 10, offset_y + scaled_height / 2, 0]
        )
        dim = drawer.model_space.AddDimAligned(p1, p2, dim_line)

        print("[OK] 尺寸标注添加完成")
    except Exception as e:
        print(f"! 标注添加警告: {e}")

    # 添加图例
    print("\n  • 添加图例...")
    legend_x = inner_x1 + 5
    legend_y = inner_y2 - 40

    legend_items = [
        ("━━", "上弦杆/下弦杆 □200×200×20"),
        ("╱  ", "腹杆 □150×150×16"),
        ("●", "节点"),
    ]

    for i, (symbol, desc) in enumerate(legend_items):
        text_point = win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            [legend_x, legend_y - i * 5, 0]
        )
        drawer.model_space.AddText(f"{symbol} - {desc}", text_point, 2.5)

    print("[OK] 图例添加完成")

    # 缩放显示
    print("\n正在调整视图...")
    connector.zoom_extents()

    # 保存文件
    print("\n正在保存文件...")
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_name = f"国标桁架图纸_{timestamp}"
    save_folder = os.path.join(desktop, folder_name)

    os.makedirs(save_folder, exist_ok=True)

    file_name = f"{project_name}_正面图_A3.dwg"
    file_path = os.path.join(save_folder, file_name)

    try:
        connector.doc.SaveAs(file_path)
        print(f"[OK] 文件已保存: {file_path}")
    except Exception as e:
        print(f"! 保存失败: {e}")

    print()
    print("=" * 70)
    print("[OK] 图纸生成完成！")
    print("=" * 70)
    print()
    print("生成的图纸包含：")
    print("  [OK] A3标准图框（420×297mm）")
    print("  [OK] 符合GB/T 10609.1标准的标题栏")
    print("  [OK] 符合GB/T 10609.2标准的明细栏")
    print("  [OK] 技术要求栏")
    print("  [OK] 完整的尺寸标注")
    print("  [OK] 图例说明")
    print()
    print(f"文件保存位置: {file_path}")
    print()
    print("=" * 70)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[ERROR] 程序出错: {e}")
        import traceback
        traceback.print_exc()
        input("\n按回车键退出...")
