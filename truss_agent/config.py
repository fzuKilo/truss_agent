"""
Configuration file for Truss Agent
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project paths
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
MAX_ITERATIONS = int(os.getenv("MAX_ITERATIONS", "12"))  # 修复: 限制最多12轮迭代，防止无限循环
EARLY_STOP_CONSECUTIVE = int(os.getenv("EARLY_STOP_CONSECUTIVE", "2"))  # Phase 5优化: 连续满足要求2次即停止
TIMEOUT = int(os.getenv("TIMEOUT", "600"))

# 优化收敛配置（防止过度优化）
DQS_DECLINE_THRESHOLD = 3  # DQS评分连续下降3次则停止
DQS_SHARP_DECLINE_THRESHOLD = 15  # DQS单轮下降超过15分则立即停止
UTILIZATION_OVER_OPTIMIZE_THRESHOLD = 0.05  # 利用率低于5%视为严重过度优化

# Default truss parameters
DEFAULT_TRUSS_PARAMS = {
    "truss_type": "simple",
    "span": 6000,  # mm (for 2D truss, or span_x for 3D truss)
    "height": 1500,  # mm
    "segments": 4,  # number of segments (for 2D truss, or segments_x for 3D truss)
    "width": 1000,  # mm

    # ========== 3D Truss Parameters (Phase 5) ==========
    "span_x": None,  # mm, x-direction span (for 3D truss, None means use 'span')
    "span_y": None,  # mm, y-direction span (for 3D truss, None means 2D truss)
    "segments_x": None,  # number of segments in x-direction (None means use 'segments')
    "segments_y": None,  # number of segments in y-direction (None means 2D truss)
    "grid_pattern": "orthogonal",  # 3D grid pattern: "orthogonal", "diagonal", "two-way"
    "support_type": "four_corner",  # support configuration: "four_corner", "perimeter", "column"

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
