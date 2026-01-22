"""
Truss Design AutoCAD Integration Tool
直接通过Python控制AutoCAD，避免.NET COM线程问题
"""

import sys
import os
import time
import json
import requests
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'CADTool'))

try:
    import win32com.client
    HAS_WIN32COM = True
except ImportError:
    HAS_WIN32COM = False
    print("[WARNING] pywin32 not installed. Run: pip install pywin32")


class TrussDesignApp:
    """桁架设计AutoCAD集成应用"""

    def __init__(self):
        self.backend_url = "http://127.0.0.1:8000"
        self.acad = None
        self.doc = None
        self.model_space = None

        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("Truss Design Tool - AutoCAD Integration")
        self.root.geometry("700x600")

        self.setup_ui()

    def setup_ui(self):
        """设置用户界面"""
        # 标题
        title = tk.Label(self.root, text="桁架智能设计工具",
                        font=("Arial", 16, "bold"))
        title.pack(pady=10)

        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 输入区域
        input_frame = ttk.LabelFrame(main_frame, text="设计需求", padding="10")
        input_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        tk.Label(input_frame, text="请输入桁架设计需求（自然语言）：").pack(anchor=tk.W)

        self.query_text = scrolledtext.ScrolledText(input_frame, height=6, width=60)
        self.query_text.pack(fill=tk.BOTH, expand=True, pady=5)
        self.query_text.insert(1.0, "设计一个跨度12米、高度2米的桁架")

        # 模式选择
        mode_frame = ttk.Frame(input_frame)
        mode_frame.pack(fill=tk.X, pady=5)

        tk.Label(mode_frame, text="设计模式：").pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value="nlu")
        ttk.Radiobutton(mode_frame, text="自然语言模式",
                       variable=self.mode_var, value="nlu").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="手动参数模式",
                       variable=self.mode_var, value="manual").pack(side=tk.LEFT)

        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)

        self.check_btn = ttk.Button(button_frame, text="1. 检查后端连接",
                                    command=self.check_backend)
        self.check_btn.pack(side=tk.LEFT, padx=5)

        self.connect_btn = ttk.Button(button_frame, text="2. 连接AutoCAD",
                                     command=self.connect_autocad)
        self.connect_btn.pack(side=tk.LEFT, padx=5)

        self.design_btn = ttk.Button(button_frame, text="3. 开始设计",
                                    command=self.start_design, state=tk.DISABLED)
        self.design_btn.pack(side=tk.LEFT, padx=5)

        # 进度显示
        progress_frame = ttk.LabelFrame(main_frame, text="执行进度", padding="10")
        progress_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.log_text = scrolledtext.ScrolledText(progress_frame, height=15, width=60)
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # 进度条
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=5)

        # 状态栏
        self.status_label = tk.Label(self.root, text="就绪",
                                     bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)

    def log(self, message):
        """添加日志"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.root.update()

    def set_status(self, message):
        """设置状态栏"""
        self.status_label.config(text=message)

    def check_backend(self):
        """检查后端服务器连接"""
        self.log("正在检查后端服务器...")
        self.set_status("检查后端连接中...")

        try:
            response = requests.get(f"{self.backend_url}/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.log(f"[OK] 后端服务器运行正常")
                self.log(f"     服务: {data.get('service', 'Unknown')}")
                self.log(f"     版本: {data.get('version', 'Unknown')}")
                self.set_status("后端连接成功")
                messagebox.showinfo("成功", "后端服务器运行正常！")
                return True
            else:
                self.log(f"[ERROR] 后端返回错误: {response.status_code}")
                messagebox.showerror("错误", f"后端返回错误: {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            self.log("[ERROR] 无法连接到后端服务器")
            self.log("        请确保后端服务已启动: start_api_server.bat")
            self.set_status("后端连接失败")
            messagebox.showerror("连接错误",
                               "无法连接到后端服务器！\n\n"
                               "请先运行: truss_agent\\start_api_server.bat")
            return False
        except Exception as e:
            self.log(f"[ERROR] 检查失败: {str(e)}")
            messagebox.showerror("错误", f"检查失败: {str(e)}")
            return False

    def connect_autocad(self):
        """连接到AutoCAD"""
        if not HAS_WIN32COM:
            messagebox.showerror("错误",
                               "未安装pywin32库！\n\n"
                               "请运行: pip install pywin32")
            return False

        self.log("正在连接到AutoCAD...")
        self.set_status("连接AutoCAD中...")

        try:
            # 尝试连接现有AutoCAD实例
            self.acad = win32com.client.Dispatch("AutoCAD.Application")
            self.acad.Visible = True
            self.doc = self.acad.ActiveDocument
            self.model_space = self.doc.ModelSpace

            self.log(f"[OK] 已连接到AutoCAD")
            self.log(f"     版本: {self.acad.Version}")
            self.log(f"     当前图纸: {self.doc.Name}")
            self.set_status("AutoCAD连接成功")

            # 启用设计按钮
            self.design_btn.config(state=tk.NORMAL)

            messagebox.showinfo("成功", "AutoCAD连接成功！")
            return True

        except Exception as e:
            self.log(f"[ERROR] AutoCAD连接失败: {str(e)}")
            self.log("        请确保AutoCAD已打开")
            self.set_status("AutoCAD连接失败")
            messagebox.showerror("连接错误",
                               f"AutoCAD连接失败！\n\n{str(e)}\n\n"
                               "请确保AutoCAD已打开")
            return False

    def start_design(self):
        """开始设计流程"""
        query = self.query_text.get(1.0, tk.END).strip()
        if not query:
            messagebox.showwarning("警告", "请输入设计需求！")
            return

        # 在新线程中执行，避免界面冻结
        thread = threading.Thread(target=self.design_workflow, args=(query,))
        thread.daemon = True
        thread.start()

    def design_workflow(self, query):
        """设计工作流程"""
        try:
            # 禁用按钮
            self.design_btn.config(state=tk.DISABLED)
            self.progress.start()

            # Step 1: 调用后端API
            self.log("=" * 60)
            self.log("开始桁架设计流程")
            self.log(f"设计需求: {query}")
            self.log("=" * 60)
            self.set_status("正在调用AI设计后端...")

            self.log("\n[步骤 1/3] 调用后端设计API...")
            self.log("            这可能需要1-3分钟，请耐心等待...")

            request_data = {
                "query": query,
                "mode": self.mode_var.get()
            }

            response = requests.post(
                f"{self.backend_url}/api/design/run",
                json=request_data,
                timeout=300  # 5分钟超时
            )

            if response.status_code != 200:
                raise Exception(f"API返回错误: {response.status_code}")

            result = response.json()

            if result.get('status') != 'success':
                raise Exception(f"设计失败: {result.get('message', 'Unknown error')}")

            self.log("[OK] 设计完成！")

            # Step 2: 解析结果
            self.log("\n[步骤 2/3] 解析设计结果...")
            self.set_status("解析设计结果...")

            geometry = result.get('geometry', {})
            nodes = geometry.get('nodes', [])
            members = geometry.get('members', [])
            truss_type = geometry.get('truss_type', 'unknown')

            self.log(f"     桁架类型: {truss_type}")
            self.log(f"     节点数量: {len(nodes)}")
            self.log(f"     杆件数量: {len(members)}")

            if not nodes or not members:
                raise Exception("设计结果中没有几何数据")

            # Step 3: 绘制到AutoCAD
            self.log("\n[步骤 3/3] 绘制到AutoCAD...")
            self.set_status("绘制桁架结构...")

            self.draw_truss_to_autocad(nodes, members)

            self.log("\n" + "=" * 60)
            self.log("[SUCCESS] 桁架设计完成！")
            self.log("=" * 60)
            self.set_status("设计完成")

            # 显示摘要
            summary = result.get('summary', 'No summary available')
            self.log(f"\n设计摘要:\n{summary}")

            messagebox.showinfo("成功",
                              f"桁架设计完成！\n\n"
                              f"节点: {len(nodes)}\n"
                              f"杆件: {len(members)}\n"
                              f"类型: {truss_type}")

        except requests.exceptions.Timeout:
            self.log("[ERROR] 请求超时（超过5分钟）")
            messagebox.showerror("超时", "设计请求超时，请检查后端服务")

        except Exception as e:
            self.log(f"[ERROR] 设计失败: {str(e)}")
            messagebox.showerror("错误", f"设计失败：\n\n{str(e)}")

        finally:
            self.progress.stop()
            self.design_btn.config(state=tk.NORMAL)

    def draw_truss_to_autocad(self, nodes, members):
        """绘制桁架到AutoCAD"""
        if not self.model_space:
            raise Exception("未连接到AutoCAD")

        # 创建图层
        self.log("     创建图层...")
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

        # 绘制节点
        self.log(f"     绘制 {len(nodes)} 个节点...")
        node_radius = 100  # 节点圆圈半径

        for i, node in enumerate(nodes):
            x, y, z = node['x'], node['y'], node.get('z', 0)
            center = win32com.client.VARIANT(1|8192, [x, y, z])

            circle = self.model_space.AddCircle(center, node_radius)
            circle.Layer = 'Truss-Nodes'
            circle.color = 1  # 红色

            # 添加节点编号
            text_point = win32com.client.VARIANT(1|8192, [x + node_radius*2, y, z])
            text = self.model_space.AddText(f"N{node.get('id', i+1)}",
                                           text_point, 150)
            text.Layer = 'Truss-Nodes'

        # 绘制杆件
        self.log(f"     绘制 {len(members)} 根杆件...")

        for member in members:
            start_id = member['start_node']
            end_id = member['end_node']

            # 找到起点和终点坐标
            start_node = next((n for n in nodes if n.get('id') == start_id), None)
            end_node = next((n for n in nodes if n.get('id') == end_id), None)

            if not start_node or not end_node:
                continue

            start_pt = win32com.client.VARIANT(1|8192,
                [start_node['x'], start_node['y'], start_node.get('z', 0)])
            end_pt = win32com.client.VARIANT(1|8192,
                [end_node['x'], end_node['y'], end_node.get('z', 0)])

            line = self.model_space.AddLine(start_pt, end_pt)
            line.Layer = 'Truss-Members'
            line.color = 3  # 绿色

        # 自动缩放视图
        self.log("     调整视图...")
        self.acad.ZoomExtents()

        self.log("[OK] 绘制完成")

    def run(self):
        """运行应用"""
        self.log("桁架设计工具已启动")
        self.log("请按顺序执行：1.检查后端 → 2.连接AutoCAD → 3.开始设计")
        self.log("=" * 60)
        self.root.mainloop()


def main():
    """主函数"""
    print("=" * 70)
    print("  Truss Design AutoCAD Integration Tool")
    print("  桁架智能设计 - AutoCAD集成工具")
    print("=" * 70)
    print()

    # 检查依赖
    if not HAS_WIN32COM:
        print("[ERROR] 缺少依赖: pywin32")
        print("        请运行: pip install pywin32")
        input("\n按任意键退出...")
        return

    # 启动应用
    app = TrussDesignApp()
    app.run()


if __name__ == "__main__":
    main()
