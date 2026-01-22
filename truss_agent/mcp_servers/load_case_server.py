"""
Load Case Management MCP Server
工况管理MCP服务器

提供荷载查询和工况组合功能
基于《建筑结构荷载规范》GB 50009-2012

功能:
1. 恒载（永久荷载）查询
2. 活载（楼面和屋面活荷载）查询
3. 风荷载查询
4. 雪荷载查询
5. 荷载组合（基本组合、标准组合）
6. 批量工况生成

Author: Claude & Lin
Date: 2025-11-08
"""

import asyncio
import json
from typing import Dict, List, Any, Optional
from mcp.server import Server
from mcp.types import Tool, TextContent


# ========== 荷载数据库 ==========
# 基于 GB 50009-2012

# 1. 恒载（永久荷载）- 常用材料自重
DEAD_LOADS = {
    # 结构自重 (kN/m^3)
    "concrete": {
        "name": "混凝土",
        "density": 25.0,
        "description": "钢筋混凝土",
        "code_reference": "GB 50009-2012 附录A.1"
    },
    "steel": {
        "name": "钢材",
        "density": 78.5,
        "description": "钢结构",
        "code_reference": "GB 50009-2012 附录A.1"
    },

    # 屋面构造层 (kN/m^2)
    "roof_waterproof": {
        "name": "屋面防水层",
        "load": 0.4,
        "description": "SBS改性沥青防水卷材",
        "code_reference": "GB 50009-2012 附录A.2"
    },
    "roof_insulation": {
        "name": "屋面保温层",
        "load": 0.5,
        "description": "保温材料",
        "code_reference": "GB 50009-2012 附录A.2"
    },
    "roof_protective": {
        "name": "屋面保护层",
        "load": 0.8,
        "description": "细石混凝土保护层",
        "code_reference": "GB 50009-2012 附录A.2"
    },

    # 楼面构造层 (kN/m^2)
    "floor_finish": {
        "name": "楼面面层",
        "load": 1.0,
        "description": "水泥砂浆面层",
        "code_reference": "GB 50009-2012 附录A.2"
    },
    "floor_tile": {
        "name": "楼面地砖",
        "load": 0.6,
        "description": "瓷砖面层",
        "code_reference": "GB 50009-2012 附录A.2"
    }
}


# 2. 活载（楼面和屋面活荷载）- GB 50009-2012 表5.1.1
LIVE_LOADS = {
    # 民用建筑楼面活荷载标准值 (kN/m^2)
    "residence": {
        "name": "住宅、宿舍",
        "load": 2.0,
        "description": "住宅、宿舍、旅馆、办公楼、医院病房、托儿所、幼儿园",
        "code_reference": "GB 50009-2012 表5.1.1 项次1"
    },
    "office": {
        "name": "办公楼",
        "load": 2.0,
        "description": "办公室、会议室",
        "code_reference": "GB 50009-2012 表5.1.1 项次2"
    },
    "classroom": {
        "name": "教学楼",
        "load": 2.0,
        "description": "教室、实验室、阅览室",
        "code_reference": "GB 50009-2012 表5.1.1 项次3"
    },
    "assembly": {
        "name": "礼堂、剧场",
        "load": 3.0,
        "description": "有固定座位的礼堂、剧场、电影院、体育馆",
        "code_reference": "GB 50009-2012 表5.1.1 项次4"
    },
    "assembly_without_seats": {
        "name": "无固定座位的礼堂",
        "load": 3.5,
        "description": "无固定座位的礼堂、剧场、电影院、体育馆",
        "code_reference": "GB 50009-2012 表5.1.1 项次4"
    },
    "commercial": {
        "name": "商店、展览厅",
        "load": 3.5,
        "description": "商店、展览厅、车站、港口、机场大厅及楼梯",
        "code_reference": "GB 50009-2012 表5.1.1 项次5"
    },
    "warehouse_light": {
        "name": "轻型仓库",
        "load": 5.0,
        "description": "书库、档案库、储藏室",
        "code_reference": "GB 50009-2012 表5.1.1 项次6"
    },
    "warehouse_medium": {
        "name": "中型仓库",
        "load": 8.0,
        "description": "一般库房",
        "code_reference": "GB 50009-2012 表5.1.1 项次6"
    },
    "warehouse_heavy": {
        "name": "重型仓库",
        "load": 12.0,
        "description": "密集书库、档案库、贮藏室",
        "code_reference": "GB 50009-2012 表5.1.1 项次6"
    },

    # 工业建筑楼面活荷载标准值 (kN/m^2)
    "factory_light": {
        "name": "轻型工业厂房",
        "load": 3.0,
        "description": "轻型车间、装配车间",
        "code_reference": "GB 50009-2012 表5.1.1 项次7"
    },
    "factory_medium": {
        "name": "中型工业厂房",
        "load": 5.0,
        "description": "一般生产车间",
        "code_reference": "GB 50009-2012 表5.1.1 项次7"
    },
    "factory_heavy": {
        "name": "重型工业厂房",
        "load": 8.0,
        "description": "重型车间、铸造车间",
        "code_reference": "GB 50009-2012 表5.1.1 项次7"
    },

    # 屋面活荷载标准值 (kN/m^2) - GB 50009-2012 表5.3.1
    "roof_accessible": {
        "name": "上人屋面",
        "load": 2.0,
        "description": "可上人的屋面",
        "code_reference": "GB 50009-2012 表5.3.1"
    },
    "roof_inaccessible": {
        "name": "不上人屋面",
        "load": 0.5,
        "description": "不上人的屋面",
        "code_reference": "GB 50009-2012 表5.3.1"
    }
}


# 3. 基本风压 (kN/m^2) - GB 50009-2012 附录E
# 50年重现期的基本风压
WIND_PRESSURE_BY_REGION = {
    # 华北地区
    "beijing": {"name": "北京", "w0": 0.45, "region": "华北"},
    "tianjin": {"name": "天津", "w0": 0.45, "region": "华北"},
    "shijiazhuang": {"name": "石家庄", "w0": 0.40, "region": "华北"},
    "taiyuan": {"name": "太原", "w0": 0.40, "region": "华北"},

    # 东北地区
    "shenyang": {"name": "沈阳", "w0": 0.55, "region": "东北"},
    "dalian": {"name": "大连", "w0": 0.65, "region": "东北"},
    "changchun": {"name": "长春", "w0": 0.50, "region": "东北"},
    "harbin": {"name": "哈尔滨", "w0": 0.50, "region": "东北"},

    # 华东地区
    "shanghai": {"name": "上海", "w0": 0.55, "region": "华东"},
    "nanjing": {"name": "南京", "w0": 0.45, "region": "华东"},
    "hangzhou": {"name": "杭州", "w0": 0.45, "region": "华东"},
    "jinan": {"name": "济南", "w0": 0.45, "region": "华东"},
    "qingdao": {"name": "青岛", "w0": 0.60, "region": "华东"},

    # 华中地区
    "wuhan": {"name": "武汉", "w0": 0.35, "region": "华中"},
    "changsha": {"name": "长沙", "w0": 0.35, "region": "华中"},
    "nanchang": {"name": "南昌", "w0": 0.35, "region": "华中"},

    # 华南地区
    "guangzhou": {"name": "广州", "w0": 0.50, "region": "华南"},
    "shenzhen": {"name": "深圳", "w0": 0.70, "region": "华南"},
    "haikou": {"name": "海口", "w0": 0.75, "region": "华南"},

    # 西南地区
    "chengdu": {"name": "成都", "w0": 0.30, "region": "西南"},
    "chongqing": {"name": "重庆", "w0": 0.30, "region": "西南"},
    "kunming": {"name": "昆明", "w0": 0.30, "region": "西南"},

    # 西北地区
    "xian": {"name": "西安", "w0": 0.35, "region": "西北"},
    "lanzhou": {"name": "兰州", "w0": 0.40, "region": "西北"},
    "urumqi": {"name": "乌鲁木齐", "w0": 0.55, "region": "西北"}
}


# 4. 基本雪压 (kN/m^2) - GB 50009-2012 附录E
# 50年重现期的基本雪压
SNOW_PRESSURE_BY_REGION = {
    # 华北地区
    "beijing": {"name": "北京", "s0": 0.40, "region": "华北"},
    "tianjin": {"name": "天津", "s0": 0.35, "region": "华北"},
    "shijiazhuang": {"name": "石家庄", "s0": 0.30, "region": "华北"},
    "taiyuan": {"name": "太原", "s0": 0.35, "region": "华北"},

    # 东北地区
    "shenyang": {"name": "沈阳", "s0": 0.45, "region": "东北"},
    "dalian": {"name": "大连", "s0": 0.40, "region": "东北"},
    "changchun": {"name": "长春", "s0": 0.55, "region": "东北"},
    "harbin": {"name": "哈尔滨", "s0": 0.50, "region": "东北"},

    # 华东地区
    "shanghai": {"name": "上海", "s0": 0.20, "region": "华东"},
    "nanjing": {"name": "南京", "s0": 0.35, "region": "华东"},
    "hangzhou": {"name": "杭州", "s0": 0.25, "region": "华东"},
    "jinan": {"name": "济南", "s0": 0.30, "region": "华东"},
    "qingdao": {"name": "青岛", "s0": 0.35, "region": "华东"},

    # 华中地区
    "wuhan": {"name": "武汉", "s0": 0.20, "region": "华中"},
    "changsha": {"name": "长沙", "s0": 0.25, "region": "华中"},
    "nanchang": {"name": "南昌", "s0": 0.20, "region": "华中"},

    # 华南地区（基本不考虑雪荷载）
    "guangzhou": {"name": "广州", "s0": 0.0, "region": "华南"},
    "shenzhen": {"name": "深圳", "s0": 0.0, "region": "华南"},
    "haikou": {"name": "海口", "s0": 0.0, "region": "华南"},

    # 西南地区
    "chengdu": {"name": "成都", "s0": 0.10, "region": "西南"},
    "chongqing": {"name": "重庆", "s0": 0.10, "region": "西南"},
    "kunming": {"name": "昆明", "s0": 0.15, "region": "西南"},

    # 西北地区
    "xian": {"name": "西安", "s0": 0.25, "region": "西北"},
    "lanzhou": {"name": "兰州", "s0": 0.40, "region": "西北"},
    "urumqi": {"name": "乌鲁木齐", "s0": 0.50, "region": "西北"}
}


# 5. 荷载分项系数 - GB 50009-2012 表3.2.2
LOAD_FACTORS = {
    "dead_load_permanent": 1.2,      # 永久荷载（可变荷载效应控制）
    "dead_load_variable": 1.35,      # 永久荷载（永久荷载效应控制）
    "live_load": 1.4,                # 可变荷载
    "wind_load": 1.4,                # 风荷载
    "snow_load": 1.4,                # 雪荷载
    "combination_factor_wind": 0.6,  # 风荷载组合值系数
    "combination_factor_snow": 0.7   # 雪荷载组合值系数
}


# ========== MCP服务器实现 ==========

server = Server("load-case-management")


@server.list_tools()
async def list_tools() -> list[Tool]:
    """列出所有可用工具"""
    return [
        Tool(
            name="get_dead_load",
            description="获取恒载（永久荷载）信息",
            inputSchema={
                "type": "object",
                "properties": {
                    "load_type": {
                        "type": "string",
                        "description": "恒载类型：concrete/steel/roof_waterproof等"
                    }
                },
                "required": ["load_type"]
            }
        ),
        Tool(
            name="get_live_load",
            description="获取活载（楼面或屋面活荷载）信息",
            inputSchema={
                "type": "object",
                "properties": {
                    "usage": {
                        "type": "string",
                        "description": "使用类型：residence/office/warehouse/factory等"
                    }
                },
                "required": ["usage"]
            }
        ),
        Tool(
            name="get_wind_load",
            description="获取风荷载信息（基于地区）",
            inputSchema={
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "城市名称（拼音）：beijing/shanghai/guangzhou等"
                    },
                    "height": {
                        "type": "number",
                        "description": "结构高度（m），用于计算风压高度变化系数"
                    },
                    "terrain": {
                        "type": "string",
                        "description": "地面粗糙度类别：A(海面)/B(田野)/C(城郊)/D(城市)",
                        "default": "B"
                    }
                },
                "required": ["location"]
            }
        ),
        Tool(
            name="get_snow_load",
            description="获取雪荷载信息（基于地区）",
            inputSchema={
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "城市名称（拼音）：beijing/shanghai/guangzhou等"
                    },
                    "roof_type": {
                        "type": "string",
                        "description": "屋面类型：flat(平屋面)/pitched(坡屋面)",
                        "default": "flat"
                    }
                },
                "required": ["location"]
            }
        ),
        Tool(
            name="list_dead_loads",
            description="列出所有可用的恒载类型",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="list_live_loads",
            description="列出所有可用的活载类型",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="list_locations",
            description="列出所有支持的城市及其风压、雪压数据",
            inputSchema={
                "type": "object",
                "properties": {
                    "region": {
                        "type": "string",
                        "description": "地区筛选（可选）：华北/东北/华东/华中/华南/西南/西北"
                    }
                }
            }
        ),
        Tool(
            name="combine_load_cases",
            description="根据GB 50009-2012生成荷载组合",
            inputSchema={
                "type": "object",
                "properties": {
                    "dead_load": {
                        "type": "number",
                        "description": "恒载标准值 (kN/m^2)"
                    },
                    "live_load": {
                        "type": "number",
                        "description": "活载标准值 (kN/m^2)"
                    },
                    "wind_load": {
                        "type": "number",
                        "description": "风荷载标准值 (kN/m^2)，可选"
                    },
                    "snow_load": {
                        "type": "number",
                        "description": "雪荷载标准值 (kN/m^2)，可选"
                    }
                },
                "required": ["dead_load", "live_load"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """处理工具调用"""

    try:
        if name == "get_dead_load":
            return await get_dead_load(arguments)
        elif name == "get_live_load":
            return await get_live_load(arguments)
        elif name == "get_wind_load":
            return await get_wind_load(arguments)
        elif name == "get_snow_load":
            return await get_snow_load(arguments)
        elif name == "list_dead_loads":
            return await list_dead_loads(arguments)
        elif name == "list_live_loads":
            return await list_live_loads(arguments)
        elif name == "list_locations":
            return await list_locations(arguments)
        elif name == "combine_load_cases":
            return await combine_load_cases(arguments)
        else:
            return [TextContent(
                type="text",
                text=f"[ERROR] Unknown tool: {name}"
            )]

    except Exception as e:
        import traceback
        error_msg = f"[ERROR] Tool execution failed: {str(e)}\n{traceback.format_exc()}"
        return [TextContent(type="text", text=error_msg)]


# ========== 工具实现 ==========

async def get_dead_load(arguments: dict) -> list[TextContent]:
    """获取恒载信息"""
    load_type = arguments.get("load_type", "").lower()

    if not load_type:
        return [TextContent(
            type="text",
            text="[ERROR] Missing required parameter: load_type"
        )]

    if load_type not in DEAD_LOADS:
        available = ", ".join(DEAD_LOADS.keys())
        return [TextContent(
            type="text",
            text=f"[ERROR] Unknown dead load type: {load_type}\nAvailable types: {available}"
        )]

    load_info = DEAD_LOADS[load_type]

    # 格式化输出
    result = f"""
[SUCCESS] Dead Load Information

Load Type: {load_type}
Name: {load_info['name']}
Description: {load_info['description']}
"""

    if 'density' in load_info:
        result += f"Density: {load_info['density']} kN/m^3\n"
    elif 'load' in load_info:
        result += f"Load: {load_info['load']} kN/m^2\n"

    result += f"Code Reference: {load_info['code_reference']}\n"

    return [TextContent(type="text", text=result.strip())]


async def get_live_load(arguments: dict) -> list[TextContent]:
    """获取活载信息"""
    usage = arguments.get("usage", "").lower()

    if not usage:
        return [TextContent(
            type="text",
            text="[ERROR] Missing required parameter: usage"
        )]

    if usage not in LIVE_LOADS:
        available = ", ".join(LIVE_LOADS.keys())
        return [TextContent(
            type="text",
            text=f"[ERROR] Unknown live load usage: {usage}\nAvailable types: {available}"
        )]

    load_info = LIVE_LOADS[usage]

    result = f"""
[SUCCESS] Live Load Information

Usage Type: {usage}
Name: {load_info['name']}
Load: {load_info['load']} kN/m^2
Description: {load_info['description']}
Code Reference: {load_info['code_reference']}
"""

    return [TextContent(type="text", text=result.strip())]


async def get_wind_load(arguments: dict) -> list[TextContent]:
    """获取风荷载信息"""
    location = arguments.get("location", "").lower()
    height = arguments.get("height", 10.0)  # 默认10m
    terrain = arguments.get("terrain", "B").upper()

    if not location:
        return [TextContent(
            type="text",
            text="[ERROR] Missing required parameter: location"
        )]

    if location not in WIND_PRESSURE_BY_REGION:
        available = ", ".join(WIND_PRESSURE_BY_REGION.keys())
        return [TextContent(
            type="text",
            text=f"[ERROR] Unknown location: {location}\nAvailable locations: {available}"
        )]

    wind_info = WIND_PRESSURE_BY_REGION[location]
    w0 = wind_info["w0"]

    # 计算风压高度变化系数 (简化，实际应根据GB 50009-2012 表8.2.1)
    # 这里使用简化公式
    if terrain == "A":  # 海面、湖面
        uz = 1.0 if height <= 10 else 1.0 + 0.08 * ((height / 10) ** 0.12 - 1)
    elif terrain == "B":  # 田野、乡村
        uz = 1.0 if height <= 10 else 1.0 + 0.15 * ((height / 10) ** 0.16 - 1)
    elif terrain == "C":  # 城市郊区
        uz = 1.0 if height <= 15 else 0.65 + 0.35 * (height / 15) ** 0.22
    elif terrain == "D":  # 城市市区
        uz = 1.0 if height <= 30 else 0.50 + 0.50 * (height / 30) ** 0.30
    else:
        uz = 1.0

    # 风荷载标准值 wk = beta_z * mu_s * mu_z * w0
    # 简化：beta_z(风振系数)=1.0, mu_s(风荷载体型系数)=1.3(假设)
    wk = uz * 1.3 * w0

    result = f"""
[SUCCESS] Wind Load Information

Location: {wind_info['name']} ({location})
Region: {wind_info['region']}
Basic Wind Pressure (w0): {w0} kN/m^2 (50-year return period)

Calculation Parameters:
- Height: {height} m
- Terrain Category: {terrain}
- Height Variation Factor (uz): {uz:.3f}
- Shape Factor (mu_s): 1.3 (assumed)
- Wind Vibration Factor (beta_z): 1.0 (assumed)

Wind Load Standard Value (wk): {wk:.3f} kN/m^2

Code Reference: GB 50009-2012 Chapter 8
Note: This is a simplified calculation. Detailed design should follow GB 50009-2012.
"""

    return [TextContent(type="text", text=result.strip())]


async def get_snow_load(arguments: dict) -> list[TextContent]:
    """获取雪荷载信息"""
    location = arguments.get("location", "").lower()
    roof_type = arguments.get("roof_type", "flat").lower()

    if not location:
        return [TextContent(
            type="text",
            text="[ERROR] Missing required parameter: location"
        )]

    if location not in SNOW_PRESSURE_BY_REGION:
        available = ", ".join(SNOW_PRESSURE_BY_REGION.keys())
        return [TextContent(
            type="text",
            text=f"[ERROR] Unknown location: {location}\nAvailable locations: {available}"
        )]

    snow_info = SNOW_PRESSURE_BY_REGION[location]
    s0 = snow_info["s0"]

    # 屋面积雪分布系数 (GB 50009-2012 表7.2.1)
    if roof_type == "flat":  # 平屋面
        mu_r = 1.0
    elif roof_type == "pitched":  # 坡屋面（假设坡度<25度）
        mu_r = 1.0
    else:
        mu_r = 1.0

    # 雪荷载标准值 sk = mu_r * s0
    sk = mu_r * s0

    result = f"""
[SUCCESS] Snow Load Information

Location: {snow_info['name']} ({location})
Region: {snow_info['region']}
Basic Snow Pressure (s0): {s0} kN/m^2 (50-year return period)

Calculation Parameters:
- Roof Type: {roof_type}
- Roof Snow Distribution Factor (mu_r): {mu_r}

Snow Load Standard Value (sk): {sk:.3f} kN/m^2

Code Reference: GB 50009-2012 Chapter 7
"""

    if s0 == 0.0:
        result += "\n[INFO] This region typically does not experience snow loads."

    return [TextContent(type="text", text=result.strip())]


async def list_dead_loads(arguments: dict) -> list[TextContent]:
    """列出所有恒载类型"""
    result = "[SUCCESS] Available Dead Load Types\n\n"

    # 分类显示
    result += "Structural Materials:\n"
    for key in ["concrete", "steel"]:
        if key in DEAD_LOADS:
            info = DEAD_LOADS[key]
            result += f"  - {key}: {info['name']} ({info.get('density', 'N/A')} kN/m^3)\n"

    result += "\nRoof Layers:\n"
    for key in ["roof_waterproof", "roof_insulation", "roof_protective"]:
        if key in DEAD_LOADS:
            info = DEAD_LOADS[key]
            result += f"  - {key}: {info['name']} ({info.get('load', 'N/A')} kN/m^2)\n"

    result += "\nFloor Layers:\n"
    for key in ["floor_finish", "floor_tile"]:
        if key in DEAD_LOADS:
            info = DEAD_LOADS[key]
            result += f"  - {key}: {info['name']} ({info.get('load', 'N/A')} kN/m^2)\n"

    result += f"\nTotal: {len(DEAD_LOADS)} types available"

    return [TextContent(type="text", text=result)]


async def list_live_loads(arguments: dict) -> list[TextContent]:
    """列出所有活载类型"""
    result = "[SUCCESS] Available Live Load Types (GB 50009-2012)\n\n"

    # 分类显示
    result += "Civil Buildings:\n"
    civil_keys = ["residence", "office", "classroom", "assembly", "assembly_without_seats", "commercial"]
    for key in civil_keys:
        if key in LIVE_LOADS:
            info = LIVE_LOADS[key]
            result += f"  - {key}: {info['name']} ({info['load']} kN/m^2)\n"

    result += "\nWarehouse:\n"
    warehouse_keys = ["warehouse_light", "warehouse_medium", "warehouse_heavy"]
    for key in warehouse_keys:
        if key in LIVE_LOADS:
            info = LIVE_LOADS[key]
            result += f"  - {key}: {info['name']} ({info['load']} kN/m^2)\n"

    result += "\nFactory:\n"
    factory_keys = ["factory_light", "factory_medium", "factory_heavy"]
    for key in factory_keys:
        if key in LIVE_LOADS:
            info = LIVE_LOADS[key]
            result += f"  - {key}: {info['name']} ({info['load']} kN/m^2)\n"

    result += "\nRoof:\n"
    roof_keys = ["roof_accessible", "roof_inaccessible"]
    for key in roof_keys:
        if key in LIVE_LOADS:
            info = LIVE_LOADS[key]
            result += f"  - {key}: {info['name']} ({info['load']} kN/m^2)\n"

    result += f"\nTotal: {len(LIVE_LOADS)} types available"

    return [TextContent(type="text", text=result)]


async def list_locations(arguments: dict) -> list[TextContent]:
    """列出所有支持的城市"""
    region_filter = arguments.get("region", "").strip()

    result = "[SUCCESS] Available Locations (Wind and Snow Pressure Data)\n\n"

    # 按地区分组
    regions = {}
    for city_key, wind_data in WIND_PRESSURE_BY_REGION.items():
        region = wind_data["region"]
        if region_filter and region != region_filter:
            continue

        if region not in regions:
            regions[region] = []

        snow_data = SNOW_PRESSURE_BY_REGION.get(city_key, {})
        regions[region].append({
            "key": city_key,
            "name": wind_data["name"],
            "w0": wind_data["w0"],
            "s0": snow_data.get("s0", 0.0)
        })

    # 输出
    for region, cities in sorted(regions.items()):
        result += f"{region}:\n"
        for city in cities:
            result += f"  - {city['key']}: {city['name']} (w0={city['w0']} kN/m^2, s0={city['s0']} kN/m^2)\n"
        result += "\n"

    total_cities = sum(len(cities) for cities in regions.values())
    result += f"Total: {total_cities} cities available"

    return [TextContent(type="text", text=result)]


async def combine_load_cases(arguments: dict) -> list[TextContent]:
    """生成荷载组合（基于GB 50009-2012）"""
    D = arguments.get("dead_load")  # 恒载标准值
    L = arguments.get("live_load")  # 活载标准值
    W = arguments.get("wind_load", 0.0)  # 风荷载标准值
    S = arguments.get("snow_load", 0.0)  # 雪荷载标准值

    if D is None or L is None:
        return [TextContent(
            type="text",
            text="[ERROR] Missing required parameters: dead_load and live_load"
        )]

    result = f"""
[SUCCESS] Load Combination (GB 50009-2012)

Input Loads (Standard Values):
- Dead Load (D): {D} kN/m^2
- Live Load (L): {L} kN/m^2
- Wind Load (W): {W} kN/m^2
- Snow Load (S): {S} kN/m^2

Load Factors (GB 50009-2012 Table 3.2.2):
- gamma_D: 1.2 (dead load, variable load controls)
- gamma_D: 1.35 (dead load, permanent load controls)
- gamma_L: 1.4 (live load)
- gamma_W: 1.4 (wind load)
- gamma_S: 1.4 (snow load)
- psi_W: 0.6 (wind load combination factor)
- psi_S: 0.7 (snow load combination factor)

========================================
Basic Load Combinations:
========================================
"""

    combinations = []

    # 1. 恒载 + 活载
    combo1 = 1.2 * D + 1.4 * L
    combinations.append(("Combo 1", "1.2D + 1.4L", combo1, "Dead + Live"))
    result += f"\nCombo 1: 1.2D + 1.4L\n"
    result += f"  = 1.2 x {D} + 1.4 x {L}\n"
    result += f"  = {combo1:.3f} kN/m^2\n"
    result += f"  [Live load controls]\n"

    # 2. 恒载控制
    combo2 = 1.35 * D + 1.4 * 0.7 * L
    combinations.append(("Combo 2", "1.35D + 1.4×0.7L", combo2, "Dead load controls"))
    result += f"\nCombo 2: 1.35D + 1.4 x 0.7L\n"
    result += f"  = 1.35 x {D} + 0.98 x {L}\n"
    result += f"  = {combo2:.3f} kN/m^2\n"
    result += f"  [Dead load controls]\n"

    # 3. 恒载 + 活载 + 风载（如果有风载）
    if W > 0:
        combo3 = 1.2 * D + 1.4 * L + 1.4 * 0.6 * W
        combinations.append(("Combo 3", "1.2D + 1.4L + 1.4×0.6W", combo3, "Dead + Live + Wind"))
        result += f"\nCombo 3: 1.2D + 1.4L + 1.4 x 0.6W\n"
        result += f"  = 1.2 x {D} + 1.4 x {L} + 0.84 x {W}\n"
        result += f"  = {combo3:.3f} kN/m^2\n"
        result += f"  [Dead + Live + Wind]\n"

        # 恒载 + 风载 + 活载组合
        combo4 = 1.2 * D + 1.4 * W + 1.4 * 0.7 * L
        combinations.append(("Combo 4", "1.2D + 1.4W + 1.4×0.7L", combo4, "Dead + Wind + Live"))
        result += f"\nCombo 4: 1.2D + 1.4W + 1.4 x 0.7L\n"
        result += f"  = 1.2 x {D} + 1.4 x {W} + 0.98 x {L}\n"
        result += f"  = {combo4:.3f} kN/m^2\n"
        result += f"  [Dead + Wind + Live]\n"

    # 4. 恒载 + 活载 + 雪载（如果有雪载）
    if S > 0:
        combo5 = 1.2 * D + 1.4 * L + 1.4 * 0.7 * S
        combinations.append(("Combo 5", "1.2D + 1.4L + 1.4×0.7S", combo5, "Dead + Live + Snow"))
        result += f"\nCombo 5: 1.2D + 1.4L + 1.4 x 0.7S\n"
        result += f"  = 1.2 x {D} + 1.4 x {L} + 0.98 x {S}\n"
        result += f"  = {combo5:.3f} kN/m^2\n"
        result += f"  [Dead + Live + Snow]\n"

        # 恒载 + 雪载 + 活载组合
        combo6 = 1.2 * D + 1.4 * S + 1.4 * 0.7 * L
        combinations.append(("Combo 6", "1.2D + 1.4S + 1.4×0.7L", combo6, "Dead + Snow + Live"))
        result += f"\nCombo 6: 1.2D + 1.4S + 1.4 x 0.7L\n"
        result += f"  = 1.2 x {D} + 1.4 x {S} + 0.98 x {L}\n"
        result += f"  = {combo6:.3f} kN/m^2\n"
        result += f"  [Dead + Snow + Live]\n"

    # 找出控制工况
    max_combo = max(combinations, key=lambda x: x[2])

    result += f"""
========================================
Governing Load Combination:
========================================
{max_combo[0]}: {max_combo[1]}
Design Load: {max_combo[2]:.3f} kN/m^2
Description: {max_combo[3]}

[INFO] Use this governing load combination for structural design.

Code Reference: GB 50009-2012 Section 3.2
"""

    return [TextContent(type="text", text=result.strip())]


# ========== 主程序 ==========

async def main():
    """运行MCP服务器"""
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
