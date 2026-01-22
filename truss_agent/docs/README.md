# Truss Agent - 桁架结构智能设计Agent

基于LangGraph的ReAct架构，实现桁架结构的智能设计和优化。

## 功能特性

- 🤖 **AI对话理解** - 自然语言交互，理解设计需求
- 🏗️ **智能建模** - 自动生成参数化桁架模型
- 📊 **结构分析** - 集成Ansys进行有限元分析
- 🔄 **优化循环** - 自动诊断问题并调整设计参数
- 📐 **工程出图** - 自动生成符合国标的CAD图纸

## 项目结构

```
truss_agent/
├── agents/              # Agent节点实现
├── tools/               # 工具封装（Ansys、CAD）
│   ├── ansys_tool.py   # Ansys分析工具
│   └── cad_tool.py     # CAD出图工具
├── workflows/           # LangGraph工作流定义
├── utils/               # 工具函数
├── config.py            # 配置文件
├── main.py              # 主入口
└── requirements.txt     # 依赖列表
```

## 安装步骤

### 1. 安装依赖

```bash
cd C:\Users\Lin\Desktop\test\truss_agent
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填入你的API密钥：

```bash
copy .env.example .env
```

编辑 `.env` 文件：

**选项1: 使用DeepSeek**
```
DEEPSEEK_API_KEY=your_api_key_here
MODEL_NAME=deepseek-chat
```

**选项2: 使用通义千问**
```
DASHSCOPE_API_KEY=your_api_key_here
MODEL_NAME=qwen-turbo
```

### 3. 验证Ansys和AutoCAD环境

确保本地已安装：
- Ansys 19.2+ (需要许可证)
- AutoCAD (支持COM自动化)

## 使用方法

### 快速开始（Phase 1 - 基础流程）

```python
# 运行主程序
python main.py
```

输入结构化参数，系统将自动完成：
1. Ansys结构分析
2. 结果验证
3. CAD图纸生成

### Phase 2: AI自然语言交互（开发中）

```python
# 未来支持自然语言输入
"设计一个跨度24米的厂房桁架，承受屋面荷载3kN/m²"
```

## 开发计划

- [x] Phase 1.1: 环境准备与依赖安装
- [ ] Phase 1.2: 封装现有工具为LangChain Tools
- [ ] Phase 1.3: 创建基础LangGraph流程
- [ ] Phase 2: AI理解与参数解析
- [ ] Phase 3: 优化循环
- [ ] Phase 4: 完整集成与优化

## 技术栈

- **LangGraph** - 工作流编排
- **LangChain** - LLM集成
- **DeepSeek/通义千问** - 大语言模型
- **Ansys** - 有限元分析
- **AutoCAD** - 工程图纸生成
- **Python 3.7+**

## 依赖工具

本项目依赖以下现有工具：

- **AnsysTool** - 位于 `../AnsysTool`
  - 功能：APDL脚本生成、Ansys自动分析、结果输出

- **CADTool** - 位于 `../CADTool`
  - 功能：自动生成符合国标的CAD图纸

## License

仅供学习和研究使用

## 联系方式

如有问题，请提交Issue
