# -*- mode: python ; coding: utf-8 -*-

"""
PyInstaller 打包配置文件 v2.0
- 使用干净的虚拟环境
- 包含所有外部工具（AnsysTool, CADTool）
- 包含 API 配置交互功能
"""

import sys
from pathlib import Path

# 项目根目录
project_root = Path(SPECPATH)
# 外部工具目录
ansys_tool_path = project_root.parent / "AnsysTool"
cad_tool_path = project_root.parent / "CADTool"

# 定义需要打包的数据文件
# 注意：.env 文件不打包，由用户在运行时交互输入 API key
# 注意：config.py 不要放在 datas 中，让它作为 Python 模块被编译
datas = [
    # AnsysTool 所有 .py 文件（明确列出）
    (str(ansys_tool_path / 'ansys_truss_builder.py'), 'AnsysTool'),
    (str(ansys_tool_path / 'apdl_validator.py'), 'AnsysTool'),
    (str(ansys_tool_path / 'ansys_auto_analysis_v192.py'), 'AnsysTool'),
    (str(ansys_tool_path / 'ansys_error_parser.py'), 'AnsysTool'),

    # CADTool 所有 .py 文件（明确列出）
    (str(cad_tool_path / 'autocad_automation.py'), 'CADTool'),
    (str(cad_tool_path / 'truss_generator.py'), 'CADTool'),
    (str(cad_tool_path / 'gb_standard_drawing.py'), 'CADTool'),
    (str(cad_tool_path / 'run_gb_standard_all.py'), 'CADTool'),
]

# 明确排除的文件（不打包进 exe）
excluded_files = [
    '.env',           # API 密钥配置文件
    '.env.example',   # 示例配置文件
    '*.pyc',          # Python 编译文件
    '__pycache__',    # Python 缓存目录
]

# 定义需要包含的隐藏导入
hiddenimports = [
    # LangGraph & LangChain
    'langgraph',
    'langchain',
    'langchain_core',
    'langchain.tools',
    'pydantic',
    'dotenv',

    # Windows COM
    'win32com',
    'win32com.client',
    'pythoncom',
    'pywintypes',

    # 数据处理
    'numpy',
    'pandas',
    'typing_extensions',

    # 项目模块 - agents
    'agents',
    'agents.nlu_node',
    'agents.diagnosis_node',
    'agents.optimization_node',
    'agents.hybrid_optimization_node',
    'agents.nodes',

    # 项目模块 - tools
    'tools',
    'tools.ansys_tool',
    'tools.cad_tool',

    # 项目模块 - workflows
    'workflows',
    'workflows.graph',
    'workflows.state',
    'workflows.schema',
    'workflows.prompts',

    # 项目模块 - utils
    'utils',
    'utils.llm_client',
    'utils.parameter_validator',
    'utils.code_validator',
    'utils.error_handler',
    'utils.api_config_interactive',  # 新增：API 配置交互
]

block_cipher = None

a = Analysis(
    ['run_full_workflow_test.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 图形界面相关（不需要）
        'matplotlib',
        'matplotlib.pyplot',
        'tkinter',
        '_tkinter',
        'PyQt5',
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.QtWidgets',
        'qtpy',

        # 科学计算相关（不需要）
        'scipy',
        'sklearn',
        'skimage',
        'statsmodels',
        'patsy',

        # 深度学习框架（不需要）
        'torch',
        'torchvision',
        'torchaudio',
        'tensorflow',
        'keras',

        # 数据可视化（不需要）
        'plotly',
        'bokeh',
        'altair',
        'holoviews',
        'panel',
        'hvplot',

        # Jupyter/Notebook（不需要）
        'IPython',
        'jupyter',
        'jupyterlab',
        'notebook',
        'nbformat',
        'ipykernel',

        # 文档工具（不需要）
        'sphinx',
        'docutils',
        'jedi',
        'parso',

        # 测试工具（不需要）
        'pytest',
        'unittest',
        'nose',

        # 图像处理（不需要）
        'PIL',
        'cv2',
        'imageio',

        # 其他大型库（不需要）
        'dask',
        'distributed',
        'numba',
        'llvmlite',
        'xarray',
        'h5py',
        'tables',
        'sqlalchemy',
        'vtk',
        'vtkmodules',
        'paramiko',
        'black',
        'yapf',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='TrussAgent_v2',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # 保留控制台窗口（用于交互式输入 API key）
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # 可以后续添加图标文件
)
