"""
Configuration file for Truss Agent
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project paths
# 检测是否在打包环境中运行
if getattr(sys, 'frozen', False):
    # 运行在打包的 exe 中
    print("[CONFIG.PY] 检测到打包环境")
    print(f"[CONFIG.PY] sys.executable = {sys.executable}")
    print(f"[CONFIG.PY] hasattr(sys, '_MEIPASS') = {hasattr(sys, '_MEIPASS')}")
    if hasattr(sys, '_MEIPASS'):
        print(f"[CONFIG.PY] sys._MEIPASS = {sys._MEIPASS}")

    PROJECT_ROOT = Path(sys.executable).parent
    # 在打包环境中，AnsysTool 和 CADTool 在 exe 内部
    # 使用 getattr 确保安全获取 _MEIPASS
    base_path = Path(getattr(sys, '_MEIPASS', os.path.dirname(sys.executable)))
    print(f"[CONFIG.PY] base_path = {base_path}")

    ANSYS_TOOL_PATH = base_path / "AnsysTool"
    CAD_TOOL_PATH = base_path / "CADTool"
    print(f"[CONFIG.PY] ANSYS_TOOL_PATH = {ANSYS_TOOL_PATH}")
else:
    # 运行在 Python 解释器中
    PROJECT_ROOT = Path(__file__).parent
    TEST_ROOT = PROJECT_ROOT.parent
    ANSYS_TOOL_PATH = TEST_ROOT / "AnsysTool"
    CAD_TOOL_PATH = TEST_ROOT / "CADTool"

OUTPUT_PATH = PROJECT_ROOT / "output"

# Create output directory if not exists
OUTPUT_PATH.mkdir(exist_ok=True)

# LLM Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek")  # "deepseek" or "qianwen"
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "deepseek-chat")

# Agent Configuration
MAX_ITERATIONS = int(os.getenv("MAX_ITERATIONS", "8"))  # 增加到8次，确保设计能够收敛
TIMEOUT = int(os.getenv("TIMEOUT", "600"))

# Default truss parameters
DEFAULT_TRUSS_PARAMS = {
    "truss_type": "simple",
    "span": 6000,  # mm
    "height": 1500,  # mm
    "segments": 4,
    "width": 1000,  # mm
    "material": {
        "elastic_modulus": 206000,  # MPa
        "density": 7.85e-9,  # ton/mm^3
        "poisson_ratio": 0.3,
    },
    "section": {
        "area": 2000,  # mm^2
        "outer_diameter": 60,  # mm
        "thickness": 5,  # mm
    },
    "loads": {
        "vertical_load": -5000,  # N, negative for downward
    },
}

# Validation limits
VALIDATION_LIMITS = {
    "max_stress": 215,  # MPa (Q235 steel yield strength)
    "max_displacement": None,  # Will be calculated as span/250
    "safety_factor": 1.5,
}

# ========== MCP Configuration (Phase 4) ==========
MCP_ENABLED = os.getenv("MCP_ENABLED", "True").lower() == "true"
MCP_FALLBACK_TO_LOCAL = os.getenv("MCP_FALLBACK_TO_LOCAL", "True").lower() == "true"

# MCP Servers configuration
MCP_SERVERS = {
    # Test server (for development and testing)
    "test_server": {
        "enabled": True,  # Enabled for testing
        "type": "stdio",
        "command": "python",
        "args": [str(PROJECT_ROOT / "mcp_servers" / "test_server.py")],
        "description": "Simple test server for MCP infrastructure validation"
    },

    # Material database server
    "material_db": {
        "enabled": True,  # Enabled for testing
        "type": "stdio",
        "command": "python",
        "args": [str(PROJECT_ROOT / "mcp_servers" / "material_db_server.py")],
        "description": "Material properties database service"
    },

    # Code validator server
    "code_validator": {
        "enabled": True,  # Enabled for testing
        "type": "stdio",
        "command": "python",
        "args": [str(PROJECT_ROOT / "mcp_servers" / "code_validator_server.py")],
        "description": "Design code validation service (GB 50017-2017)"
    },

    # Load cases server
    "load_cases": {
        "enabled": True,  # Enabled for testing
        "type": "stdio",
        "command": "python",
        "args": [str(PROJECT_ROOT / "mcp_servers" / "load_case_server.py")],
        "description": "Load cases and combinations management"
    },

    # Ansys analysis server (optional, for remote deployment)
    "ansys": {
        "enabled": False,
        "type": "http",
        "url": os.getenv("ANSYS_MCP_URL", "http://localhost:8080/mcp"),
        "description": "Ansys analysis service (remote deployment)"
    },

    # CAD generation server (optional, for remote deployment)
    "cad": {
        "enabled": False,
        "type": "http",
        "url": os.getenv("CAD_MCP_URL", "http://localhost:8081/mcp"),
        "description": "CAD drawing generation service (remote deployment)"
    }
}
