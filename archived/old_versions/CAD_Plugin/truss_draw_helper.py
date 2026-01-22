"""
Truss Drawing Helper - LISP插件的绘制辅助工具
解决AutoLISP的JSON解析限制，提供完整的CAD绘制功能
"""

import sys
import os
import json
import requests

# 添加CADTool路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'CADTool'))

try:
    import win32com.client
    HAS_WIN32COM = True
except ImportError:
    HAS_WIN32COM = False
    print("[ERROR] pywin32未安装: pip install pywin32")


class TrussDrawHelper:
    """桁架绘制辅助类 - 配合LISP插件使用"""

    def __init__(self):
        self.backend_url = "http://127.0.0.1:8000"
        self.acad = None
        self.doc = None
        self.model_space = None

    def connect_autocad(self):
        """连接到AutoCAD"""
        if not HAS_WIN32COM:
            print("[ERROR] 缺少pywin32库")
            return False

        try:
            self.acad = win32com.client.Dispatch("AutoCAD.Application")
            self.acad.Visible = True
            self.doc = self.acad.ActiveDocument
            self.model_space = self.doc.ModelSpace
            print(f"[OK] 已连接到AutoCAD {self.acad.Version}")
            return True
        except Exception as e:
            print(f"[ERROR] AutoCAD连接失败: {e}")
            return False

    def get_last_design(self):
        """从后端获取最后一次设计结果"""
        try:
            # 这里可以添加一个endpoint来获取最后的设计
            # 暂时返回None，实际使用时需要后端支持
            print("[INFO] 请使用TRUSSDESIGN命令的返回结果")
            return None
        except Exception as e:
            print(f"[ERROR] 获取设计结果失败: {e}")
            return None

    def draw_from_json(self, geometry):
        """从JSON几何数据绘制到AutoCAD"""
        if not self.model_space:
            print("[ERROR] 未连接到AutoCAD")
            return False

        try:
            nodes = geometry.get('nodes', [])
            members = geometry.get('members', [])
            truss_type = geometry.get('truss_type', 'unknown')

            print(f"\n[绘制信息]")
            print(f"  桁架类型: {truss_type}")
            print(f"  节点数: {len(nodes)}")
            print(f"  杆件数: {len(members)}")

            # 创建图层
            self._create_layers()

            # 绘制节点
            print("\n[绘制节点]")
            for node in nodes:
                self._draw_node(node)

            # 绘制杆件
            print("[绘制杆件]")
            for member in members:
                self._draw_member(member, nodes)

            # 自动缩放
            self.acad.ZoomExtents()

            print("\n[OK] 绘制完成!")
            return True

        except Exception as e:
            print(f"[ERROR] 绘制失败: {e}")
            return False

    def _create_layers(self):
        """创建图层"""
        layers = {
            'Truss-Nodes': 1,      # 红色
            'Truss-Members': 3,    # 绿色
            'Truss-Support': 5     # 蓝色
        }

        for layer_name, color_index in layers.items():
            try:
                layer = self.doc.Layers.Add(layer_name)
                layer.color = color_index
            except:
                pass  # 图层已存在

    def _draw_node(self, node):
        """绘制节点"""
        x, y, z = node['x'], node['y'], node.get('z', 0)
        node_id = node.get('id', 0)

        # 绘制圆圈
        center = win32com.client.VARIANT(1|8192, [x, y, z])
        circle = self.model_space.AddCircle(center, 100.0)
        circle.Layer = 'Truss-Nodes'
        circle.color = 1

        # 添加节点编号
        text_point = win32com.client.VARIANT(1|8192, [x + 200, y, z])
        text = self.model_space.AddText(f"N{node_id}", text_point, 150)
        text.Layer = 'Truss-Nodes'

    def _draw_member(self, member, nodes):
        """绘制杆件"""
        start_id = member['start_node']
        end_id = member['end_node']

        # 查找节点
        start_node = next((n for n in nodes if n.get('id') == start_id), None)
        end_node = next((n for n in nodes if n.get('id') == end_id), None)

        if not start_node or not end_node:
            return

        # 绘制直线
        start_pt = win32com.client.VARIANT(1|8192,
            [start_node['x'], start_node['y'], start_node.get('z', 0)])
        end_pt = win32com.client.VARIANT(1|8192,
            [end_node['x'], end_node['y'], end_node.get('z', 0)])

        line = self.model_space.AddLine(start_pt, end_pt)
        line.Layer = 'Truss-Members'
        line.color = 3

    def draw_from_response(self, response_json):
        """从完整的响应JSON绘制"""
        try:
            response = json.loads(response_json)
            if response.get('status') == 'success':
                geometry = response.get('geometry')
                if geometry:
                    return self.draw_from_json(geometry)
            else:
                print(f"[ERROR] 设计失败: {response.get('message')}")
                return False
        except Exception as e:
            print(f"[ERROR] 解析响应失败: {e}")
            return False


def main():
    """命令行入口"""
    print("=" * 70)
    print("  Truss Drawing Helper")
    print("  桁架绘制辅助工具 - 配合LISP插件使用")
    print("=" * 70)
    print()

    if len(sys.argv) > 1:
        # 从文件读取JSON
        json_file = sys.argv[1]
        if os.path.exists(json_file):
            with open(json_file, 'r', encoding='utf-8') as f:
                response_json = f.read()

            helper = TrussDrawHelper()
            if helper.connect_autocad():
                helper.draw_from_response(response_json)
        else:
            print(f"[ERROR] 文件不存在: {json_file}")
    else:
        print("用法:")
        print("  python truss_draw_helper.py <response.json>")
        print()
        print("或在Python中:")
        print("  from truss_draw_helper import TrussDrawHelper")
        print("  helper = TrussDrawHelper()")
        print("  helper.connect_autocad()")
        print("  helper.draw_from_json(geometry_data)")


if __name__ == "__main__":
    main()
