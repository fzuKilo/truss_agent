"""
LangGraph工作流可视化工具

使用方法:
1. 生成Mermaid图: python visualize_graph.py --format mermaid
2. 生成PNG图: python visualize_graph.py --format png
3. 在浏览器打开: python visualize_graph.py --browser
"""
import sys
import io
from pathlib import Path

# 设置标准输出为UTF-8编码（修复Windows控制台中文显示问题）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.graph import create_truss_design_workflow


def visualize_mermaid():
    """生成Mermaid图（文本格式）"""
    print("\n" + "="*70)
    print("生成 Mermaid 图")
    print("="*70)

    # 创建工作流
    workflow = create_truss_design_workflow()

    try:
        # 获取图对象
        graph = workflow.get_graph()

        # 导出Mermaid格式
        mermaid_code = graph.draw_mermaid()

        # 保存到文件
        output_file = PROJECT_ROOT / "workflow_graph.mmd"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(mermaid_code)

        print(f"\n[OK] Mermaid图已保存到: {output_file}")
        print("\n可以使用以下方式查看:")
        print("1. 在线查看: https://mermaid.live/")
        print("2. VS Code安装Mermaid插件查看")
        print("3. 使用mermaid-cli生成图片: mmdc -i workflow_graph.mmd -o workflow_graph.png")

        print("\n" + "-"*70)
        print("Mermaid代码:")
        print("-"*70)
        print(mermaid_code)
        print("-"*70)

        return mermaid_code

    except Exception as e:
        print(f"生成Mermaid图失败: {e}")
        return None


def visualize_mermaid_with_pygraphviz():
    """使用pygraphviz生成PNG图"""
    print("\n" + "="*70)
    print("生成 PNG 图（使用 Graphviz）")
    print("="*70)

    try:
        import pygraphviz as pgv
    except ImportError:
        print("错误: 需要安装pygraphviz")
        print("安装方法: pip install pygraphviz")
        print("注意: Windows下需要先安装Graphviz: https://graphviz.org/download/")
        return None

    # 创建工作流
    workflow = create_truss_design_workflow()

    try:
        # 获取图对象
        graph = workflow.get_graph()

        # 导出为PNG
        output_file = PROJECT_ROOT / "workflow_graph.png"
        graph.draw_png(output_file)

        print(f"\n[OK] PNG图已保存到: {output_file}")

        return str(output_file)

    except Exception as e:
        print(f"生成PNG图失败: {e}")
        return None


def visualize_ascii():
    """生成ASCII艺术图（简化版）"""
    print("\n" + "="*70)
    print("ASCII 工作流图")
    print("="*70)

    ascii_graph = """
+---------------------------------------------------------------+
|                    Truss Agent 工作流                         |
+---------------------------------------------------------------+

                           START
                             |
                    +--------+--------+
                    |                 |
              [NLU Node]      [Ansys Analysis]
           (自然语言理解)        (有限元分析)
                    |                 |
                    v                 |
        [Parameter Validation] <------+
           (参数验证与修正)
                    |
                    v
          [Ansys Analysis Node]
           (有限元计算 2D/3D)
                    |
                    v
           [Diagnosis Node] <------------+
          (规范验证+DQS评分)              |
                    |                    |
        +-----------+-----------+        |
        |           |           |        |
        v           v           v        |
    [Optimize] [Generate] [End/Error]   |
        |         CAD                    |
        v           |                    |
[Hybrid Optimization] |                 |
  (LLM+传统算法)      |                 |
        |             |                 |
        +-------------+-----------------+
         (循环最多12次)
                      |
                      v
                     END

+---------------------------------------------------------------+
| 图例:                                                         |
|  [ ] = 节点 (Node)                                           |
|  --> = 无条件边 (Edge)                                       |
|  +-- = 条件分支 (Conditional)                                |
|  <-- = 循环 (Loop)                                           |
+---------------------------------------------------------------+
"""

    print(ascii_graph)

    # 保存到文件
    output_file = PROJECT_ROOT / "workflow_graph.txt"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(ascii_graph)

    print(f"\n[OK] ASCII图已保存到: {output_file}")

    return ascii_graph


def create_html_visualization():
    """创建交互式HTML可视化"""
    print("\n" + "="*70)
    print("Generate Interactive HTML Visualization")
    print("="*70)

    # 创建工作流
    workflow = create_truss_design_workflow()

    try:
        # 获取Mermaid代码
        graph = workflow.get_graph()
        mermaid_code = graph.draw_mermaid()

        # 创建HTML文件
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Truss Agent 工作流可视化</title>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #4CAF50;
            padding-bottom: 10px;
        }}
        .mermaid {{
            background-color: white;
            padding: 20px;
            border-radius: 5px;
            margin: 20px 0;
        }}
        .legend {{
            background-color: #f9f9f9;
            padding: 15px;
            border-left: 4px solid #4CAF50;
            margin-top: 20px;
        }}
        .legend h3 {{
            margin-top: 0;
            color: #4CAF50;
        }}
        .legend ul {{
            list-style-type: none;
            padding-left: 0;
        }}
        .legend li {{
            margin: 5px 0;
            padding-left: 20px;
        }}
        .legend li:before {{
            content: "▸ ";
            color: #4CAF50;
            font-weight: bold;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🏗️ Truss Agent 工作流可视化</h1>

        <div class="mermaid">
{mermaid_code}
        </div>

        <div class="legend">
            <h3>📋 节点说明</h3>
            <ul>
                <li><strong>NLU Node</strong>: 自然语言理解，解析用户输入</li>
                <li><strong>Parameter Validation</strong>: 参数验证与智能修正</li>
                <li><strong>Ansys Analysis</strong>: 有限元分析（支持2D/3D桁架）</li>
                <li><strong>Diagnosis</strong>: GB 50017规范验证 + DQS评分（0-100分）</li>
                <li><strong>Optimization</strong>: 混合优化（LLM优化 + 传统算法兜底）</li>
                <li><strong>CAD Generation</strong>: AutoCAD自动出图</li>
            </ul>

            <h3>🔄 控制流</h3>
            <ul>
                <li>最多循环 <strong>12次</strong> 迭代优化</li>
                <li>DQS评分 <strong>≥60分</strong> 且无严重问题时生成CAD</li>
                <li>连续2次满足要求时提前终止（早停机制1）</li>
                <li>DQS单轮下降 <strong>&gt;15分</strong> 时回退到最优轮次（早停机制2）</li>
                <li>12次后仍不合格则停止，<strong>不生成图纸</strong></li>
            </ul>

            <h3>⭐ 核心特性</h3>
            <ul>
                <li><strong>LangGraph状态机</strong>: 支持复杂循环和条件分支</li>
                <li><strong>混合优化</strong>: 85% LLM成功率 + 100%传统算法兜底</li>
                <li><strong>3D桁架支持</strong>: 正交/对角/双向网格模式</li>
                <li><strong>DQS评分系统</strong>: A(90+) / B(75-90) / C(60-75) / D(&lt;60)</li>
            </ul>
        </div>
    </div>

    <script>
        mermaid.initialize({{
            startOnLoad: true,
            theme: 'default',
            flowchart: {{
                useMaxWidth: true,
                htmlLabels: true,
                curve: 'basis'
            }}
        }});
    </script>
</body>
</html>
"""

        # 保存HTML文件
        output_file = PROJECT_ROOT / "workflow_graph.html"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html_content)

        print(f"\n[OK] HTML可视化已保存到: {output_file}")
        print("  在浏览器中打开此文件即可查看交互式图表")

        return str(output_file)

    except Exception as e:
        print(f"生成HTML可视化失败: {e}")
        return None


def open_in_browser(html_file):
    """在浏览器中打开HTML文件"""
    import webbrowser
    webbrowser.open(f"file://{html_file}")
    print(f"\n[OK] 已在浏览器中打开: {html_file}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="LangGraph工作流可视化工具")
    parser.add_argument(
        "--format",
        choices=["mermaid", "png", "ascii", "html", "all"],
        default="html",
        help="可视化格式 (默认: html)"
    )
    parser.add_argument(
        "--browser",
        action="store_true",
        help="在浏览器中打开HTML可视化"
    )

    args = parser.parse_args()

    print("\n" + "="*70)
    print("[VISUALIZATION] Truss Agent Workflow Visualization Tool")
    print("="*70)

    if args.format == "mermaid" or args.format == "all":
        visualize_mermaid()

    if args.format == "png" or args.format == "all":
        visualize_mermaid_with_pygraphviz()

    if args.format == "ascii" or args.format == "all":
        visualize_ascii()

    if args.format == "html" or args.format == "all" or args.browser:
        html_file = create_html_visualization()

        if args.browser and html_file:
            open_in_browser(html_file)

    print("\n" + "="*70)
    print("[OK] 可视化完成")
    print("="*70)


if __name__ == "__main__":
    main()
