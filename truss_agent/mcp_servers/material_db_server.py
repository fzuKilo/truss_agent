"""
Material Database MCP Server
Provides material properties database service for structural design
Based on GB 50017-2017 (Chinese Steel Structure Design Standard)
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp.server import Server
from mcp.types import Tool, TextContent


# Create server instance
app = Server("material-database")


# Material database - Chinese steel grades
# Based on GB 50017-2017
MATERIALS_DB = {
    "Q235": {
        "name": "Q235",
        "grade": "Q235",
        "standard": "GB/T 700-2006",
        "description": "Carbon structural steel, most common grade in China",
        "elastic_modulus": 206000,      # MPa (N/mm^2)
        "shear_modulus": 79000,         # MPa
        "yield_strength": 235,          # MPa
        "tensile_strength": 370,        # MPa (min)
        "density": 7850,                # kg/m^3
        "poisson_ratio": 0.3,
        "thermal_expansion": 12e-6,     # 1/°C
        "min_thickness": 0,             # mm (no limit)
        "max_thickness": 100,           # mm (for reference)
        "applications": ["General structures", "Trusses", "Light frames"],
        "weldability": "Excellent"
    },
    "Q345": {
        "name": "Q345",
        "grade": "Q345",
        "standard": "GB/T 1591-2008",
        "description": "Low alloy high strength structural steel",
        "elastic_modulus": 206000,      # MPa
        "shear_modulus": 79000,         # MPa
        "yield_strength": 345,          # MPa
        "tensile_strength": 470,        # MPa (min)
        "density": 7850,                # kg/m^3
        "poisson_ratio": 0.3,
        "thermal_expansion": 12e-6,     # 1/°C
        "min_thickness": 0,             # mm
        "max_thickness": 100,           # mm
        "applications": ["Heavy structures", "Bridges", "High-rise buildings"],
        "weldability": "Good"
    },
    "Q390": {
        "name": "Q390",
        "grade": "Q390",
        "standard": "GB/T 1591-2008",
        "description": "Low alloy high strength structural steel",
        "elastic_modulus": 206000,      # MPa
        "shear_modulus": 79000,         # MPa
        "yield_strength": 390,          # MPa
        "tensile_strength": 490,        # MPa (min)
        "density": 7850,                # kg/m^3
        "poisson_ratio": 0.3,
        "thermal_expansion": 12e-6,     # 1/°C
        "min_thickness": 0,             # mm
        "max_thickness": 100,           # mm
        "applications": ["Large span structures", "Heavy machinery"],
        "weldability": "Good"
    },
    "Q420": {
        "name": "Q420",
        "grade": "Q420",
        "standard": "GB/T 1591-2008",
        "description": "Low alloy high strength structural steel",
        "elastic_modulus": 206000,      # MPa
        "shear_modulus": 79000,         # MPa
        "yield_strength": 420,          # MPa
        "tensile_strength": 520,        # MPa (min)
        "density": 7850,                # kg/m^3
        "poisson_ratio": 0.3,
        "thermal_expansion": 12e-6,     # 1/°C
        "min_thickness": 0,             # mm
        "max_thickness": 100,           # mm
        "applications": ["Large span structures", "Offshore platforms"],
        "weldability": "Fair"
    },
    "Q460": {
        "name": "Q460",
        "grade": "Q460",
        "standard": "GB/T 1591-2008",
        "description": "Low alloy high strength structural steel",
        "elastic_modulus": 206000,      # MPa
        "shear_modulus": 79000,         # MPa
        "yield_strength": 460,          # MPa
        "tensile_strength": 550,        # MPa (min)
        "density": 7850,                # kg/m^3
        "poisson_ratio": 0.3,
        "thermal_expansion": 12e-6,     # 1/°C
        "min_thickness": 0,             # mm
        "max_thickness": 100,           # mm
        "applications": ["Special structures", "High strength requirements"],
        "weldability": "Fair"
    }
}


@app.list_tools()
async def list_tools() -> list[Tool]:
    """
    List available tools in this server

    Returns:
        List of tool definitions
    """
    return [
        Tool(
            name="get_material_properties",
            description="Get detailed properties of a specific steel material grade",
            inputSchema={
                "type": "object",
                "properties": {
                    "material_name": {
                        "type": "string",
                        "description": "Material grade name (e.g., 'Q235', 'Q345', 'Q390', 'Q420', 'Q460')",
                        "enum": ["Q235", "Q345", "Q390", "Q420", "Q460"]
                    }
                },
                "required": ["material_name"]
            }
        ),
        Tool(
            name="list_materials",
            description="List all available material grades with basic information",
            inputSchema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Filter by category (optional)",
                        "enum": ["all", "carbon", "low_alloy"]
                    }
                }
            }
        ),
        Tool(
            name="search_materials",
            description="Search materials by minimum yield strength requirement",
            inputSchema={
                "type": "object",
                "properties": {
                    "min_yield_strength": {
                        "type": "number",
                        "description": "Minimum required yield strength in MPa"
                    }
                },
                "required": ["min_yield_strength"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """
    Handle tool execution requests

    Args:
        name: Tool name
        arguments: Tool arguments

    Returns:
        Tool execution result
    """
    if name == "get_material_properties":
        material_name = arguments.get("material_name", "").upper()

        if material_name not in MATERIALS_DB:
            return [
                TextContent(
                    type="text",
                    text=f"[ERROR] Material '{material_name}' not found in database. Available: {list(MATERIALS_DB.keys())}"
                )
            ]

        material = MATERIALS_DB[material_name]

        # Format response
        response = f"""Material Properties: {material_name}

[Basic Information]
  Grade: {material['grade']}
  Standard: {material['standard']}
  Description: {material['description']}

[Mechanical Properties]
  Elastic Modulus (E): {material['elastic_modulus']} MPa
  Shear Modulus (G): {material['shear_modulus']} MPa
  Yield Strength (fy): {material['yield_strength']} MPa
  Tensile Strength (fu): {material['tensile_strength']} MPa
  Poisson's Ratio (nu): {material['poisson_ratio']}

[Physical Properties]
  Density: {material['density']} kg/m^3
  Thermal Expansion: {material['thermal_expansion']*1e6:.1f} x 10^-6 /°C

[Application Information]
  Thickness Range: {material['min_thickness']}-{material['max_thickness']} mm
  Weldability: {material['weldability']}
  Typical Applications: {', '.join(material['applications'])}
"""

        return [
            TextContent(
                type="text",
                text=response
            )
        ]

    elif name == "list_materials":
        category = arguments.get("category", "all")

        # Filter materials by category
        if category == "carbon":
            materials = {k: v for k, v in MATERIALS_DB.items() if k == "Q235"}
        elif category == "low_alloy":
            materials = {k: v for k, v in MATERIALS_DB.items() if k != "Q235"}
        else:
            materials = MATERIALS_DB

        # Format response
        response = "Available Steel Materials:\n\n"
        for name, props in materials.items():
            response += f"[{name}]\n"
            response += f"  Yield Strength: {props['yield_strength']} MPa\n"
            response += f"  Tensile Strength: {props['tensile_strength']} MPa\n"
            response += f"  Description: {props['description']}\n\n"

        response += f"Total: {len(materials)} material(s)"

        return [
            TextContent(
                type="text",
                text=response
            )
        ]

    elif name == "search_materials":
        min_yield = arguments.get("min_yield_strength", 0)

        # Search materials
        matching_materials = {
            k: v for k, v in MATERIALS_DB.items()
            if v['yield_strength'] >= min_yield
        }

        if not matching_materials:
            return [
                TextContent(
                    type="text",
                    text=f"[INFO] No materials found with yield strength >= {min_yield} MPa"
                )
            ]

        # Format response
        response = f"Materials with yield strength >= {min_yield} MPa:\n\n"
        for name, props in matching_materials.items():
            response += f"[{name}] {props['yield_strength']} MPa - {props['description']}\n"

        response += f"\nFound: {len(matching_materials)} material(s)"

        return [
            TextContent(
                type="text",
                text=response
            )
        ]

    else:
        return [
            TextContent(
                type="text",
                text=f"[ERROR] Unknown tool: {name}"
            )
        ]


async def main():
    """
    Main entry point for the server
    """
    # Import the stdio server runner
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
