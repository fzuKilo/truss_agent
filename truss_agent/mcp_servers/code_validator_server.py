"""
Code Validator MCP Server
Provides design code validation service for structural design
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
app = Server("code-validator")


# Design code standards and limits
# Based on GB 50017-2017
DESIGN_CODES = {
    "GB50017-2017": {
        "name": "GB 50017-2017",
        "description": "Code for design of steel structures",
        "country": "China",
        "year": 2017,

        # Strength design values (MPa) - Table 4.2.1
        "strength": {
            "Q235": {"fy": 215, "fv": 125},  # fy: design strength, fv: design shear strength
            "Q345": {"fy": 310, "fv": 180},
            "Q390": {"fy": 350, "fv": 205},
            "Q420": {"fy": 380, "fv": 220},
            "Q460": {"fy": 410, "fv": 240},
        },

        # Deflection limits - Appendix A
        "deflection": {
            "roof_truss": {"limit": "L/250", "description": "Roof truss deflection limit"},
            "floor_beam": {"limit": "L/250", "description": "Floor beam deflection limit"},
            "crane_beam": {"limit": "L/500", "description": "Crane beam deflection limit"},
            "cantilever": {"limit": "L/125", "description": "Cantilever deflection limit"},
        },

        # Slenderness ratio limits - Article 5.3.8
        "slenderness": {
            "compression_truss": {"limit": 150, "description": "Compression members in trusses"},
            "tension_truss": {"limit": 350, "description": "Tension members in trusses"},
            "compression_column": {"limit": 200, "description": "Compression columns"},
        },
    }
}


def get_design_strength(material_grade: str, stress_type: str = "axial") -> dict:
    """
    Get design strength value for a material grade

    Args:
        material_grade: Material grade (Q235, Q345, etc.)
        stress_type: Type of stress (axial, shear)

    Returns:
        Dictionary with design strength information
    """
    code = DESIGN_CODES["GB50017-2017"]

    if material_grade not in code["strength"]:
        return {
            "error": f"Material grade {material_grade} not found in code",
            "available_grades": list(code["strength"].keys())
        }

    strength_data = code["strength"][material_grade]

    if stress_type == "axial":
        design_strength = strength_data["fy"]
        strength_type = "Design axial strength (fy)"
    elif stress_type == "shear":
        design_strength = strength_data["fv"]
        strength_type = "Design shear strength (fv)"
    else:
        design_strength = strength_data["fy"]
        strength_type = "Design axial strength (fy)"

    return {
        "material_grade": material_grade,
        "design_strength": design_strength,
        "strength_type": strength_type,
        "unit": "MPa",
        "code": "GB 50017-2017",
        "reference": "Table 4.2.1"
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
            name="validate_stress",
            description="Validate stress against design code (GB 50017-2017)",
            inputSchema={
                "type": "object",
                "properties": {
                    "actual_stress": {
                        "type": "number",
                        "description": "Actual stress in MPa"
                    },
                    "material_grade": {
                        "type": "string",
                        "description": "Material grade (Q235, Q345, Q390, Q420, Q460)",
                        "enum": ["Q235", "Q345", "Q390", "Q420", "Q460"]
                    },
                    "stress_type": {
                        "type": "string",
                        "description": "Type of stress (axial or shear)",
                        "enum": ["axial", "shear"],
                        "default": "axial"
                    }
                },
                "required": ["actual_stress", "material_grade"]
            }
        ),
        Tool(
            name="validate_deflection",
            description="Validate deflection against design code (GB 50017-2017 Appendix A)",
            inputSchema={
                "type": "object",
                "properties": {
                    "actual_deflection": {
                        "type": "number",
                        "description": "Actual deflection in mm"
                    },
                    "span": {
                        "type": "number",
                        "description": "Span length in mm"
                    },
                    "structure_type": {
                        "type": "string",
                        "description": "Type of structure",
                        "enum": ["roof_truss", "floor_beam", "crane_beam", "cantilever"],
                        "default": "roof_truss"
                    }
                },
                "required": ["actual_deflection", "span"]
            }
        ),
        Tool(
            name="validate_slenderness",
            description="Validate slenderness ratio against design code (GB 50017-2017 Article 5.3.8)",
            inputSchema={
                "type": "object",
                "properties": {
                    "actual_slenderness": {
                        "type": "number",
                        "description": "Actual slenderness ratio (lambda)"
                    },
                    "member_type": {
                        "type": "string",
                        "description": "Type of member",
                        "enum": ["compression_truss", "tension_truss", "compression_column"],
                        "default": "compression_truss"
                    }
                },
                "required": ["actual_slenderness", "member_type"]
            }
        ),
        Tool(
            name="validate_height_span_ratio",
            description="Validate height-to-span ratio for truss structures (GB 50017-2017 constructional requirements)",
            inputSchema={
                "type": "object",
                "properties": {
                    "height": {
                        "type": "number",
                        "description": "Truss height in mm"
                    },
                    "span": {
                        "type": "number",
                        "description": "Truss span in mm"
                    },
                    "truss_type": {
                        "type": "string",
                        "description": "Type of truss structure",
                        "default": "plane"
                    }
                },
                "required": ["height", "span"]
            }
        ),
        Tool(
            name="get_code_info",
            description="Get information about design code standards",
            inputSchema={
                "type": "object",
                "properties": {
                    "code_name": {
                        "type": "string",
                        "description": "Name of the code",
                        "default": "GB50017-2017"
                    }
                }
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
    if name == "validate_stress":
        actual_stress = arguments.get("actual_stress", 0)
        material_grade = arguments.get("material_grade", "Q235")
        stress_type = arguments.get("stress_type", "axial")

        # Get design strength
        strength_info = get_design_strength(material_grade, stress_type)

        if "error" in strength_info:
            return [
                TextContent(
                    type="text",
                    text=f"[ERROR] {strength_info['error']}\nAvailable: {strength_info['available_grades']}"
                )
            ]

        design_strength = strength_info["design_strength"]

        # Validation
        is_valid = actual_stress <= design_strength
        stress_ratio = actual_stress / design_strength if design_strength > 0 else 0
        margin = design_strength - actual_stress

        # Determine status
        if stress_ratio <= 0.8:
            status = "OK - Safe with margin"
        elif stress_ratio <= 1.0:
            status = "OK - Within limit"
        else:
            status = "FAIL - Exceeds limit"

        # Format response
        response = f"""Stress Validation Result (GB 50017-2017)

[Input]
  Actual Stress: {actual_stress:.2f} MPa
  Material Grade: {material_grade}
  Stress Type: {stress_type}

[Design Code]
  Code: GB 50017-2017
  Reference: Table 4.2.1
  {strength_info['strength_type']}: {design_strength} MPa

[Validation Result]
  Status: {status}
  Is Valid: {'Yes' if is_valid else 'No'}
  Stress Ratio: {stress_ratio:.2%} (Actual/Allowable)
  Safety Margin: {margin:.2f} MPa

[Assessment]
  {'[PASS] Stress within allowable limit' if is_valid else '[FAIL] Stress exceeds allowable limit'}
  Utilization: {stress_ratio:.1%}
"""

        return [
            TextContent(
                type="text",
                text=response
            )
        ]

    elif name == "validate_deflection":
        actual_deflection = arguments.get("actual_deflection", 0)
        span = arguments.get("span", 1000)
        structure_type = arguments.get("structure_type", "roof_truss")

        # Get deflection limit
        code = DESIGN_CODES["GB50017-2017"]

        if structure_type not in code["deflection"]:
            return [
                TextContent(
                    type="text",
                    text=f"[ERROR] Structure type '{structure_type}' not found\nAvailable: {list(code['deflection'].keys())}"
                )
            ]

        deflection_data = code["deflection"][structure_type]
        limit_formula = deflection_data["limit"]

        # Calculate allowable deflection (L/250, L/500, etc.)
        if limit_formula == "L/250":
            allowable_deflection = span / 250
        elif limit_formula == "L/500":
            allowable_deflection = span / 500
        elif limit_formula == "L/125":
            allowable_deflection = span / 125
        else:
            allowable_deflection = span / 250  # Default

        # Validation
        is_valid = actual_deflection <= allowable_deflection
        deflection_ratio = actual_deflection / allowable_deflection if allowable_deflection > 0 else 0
        margin = allowable_deflection - actual_deflection

        # Determine status
        if deflection_ratio <= 0.8:
            status = "OK - Good stiffness"
        elif deflection_ratio <= 1.0:
            status = "OK - Within limit"
        else:
            status = "FAIL - Excessive deflection"

        # Format response
        response = f"""Deflection Validation Result (GB 50017-2017)

[Input]
  Actual Deflection: {actual_deflection:.2f} mm
  Span Length: {span:.2f} mm
  Structure Type: {structure_type}

[Design Code]
  Code: GB 50017-2017
  Reference: Appendix A
  Limit Formula: {limit_formula}
  Allowable Deflection: {allowable_deflection:.2f} mm

[Validation Result]
  Status: {status}
  Is Valid: {'Yes' if is_valid else 'No'}
  Deflection Ratio: {deflection_ratio:.2%} (Actual/Allowable)
  Stiffness Margin: {margin:.2f} mm

[Assessment]
  {'[PASS] Deflection within allowable limit' if is_valid else '[FAIL] Deflection exceeds allowable limit'}
  Utilization: {deflection_ratio:.1%}
"""

        return [
            TextContent(
                type="text",
                text=response
            )
        ]

    elif name == "validate_slenderness":
        actual_slenderness = arguments.get("actual_slenderness", 0)
        member_type = arguments.get("member_type", "compression_truss")

        # Get slenderness limit
        code = DESIGN_CODES["GB50017-2017"]

        if member_type not in code["slenderness"]:
            return [
                TextContent(
                    type="text",
                    text=f"[ERROR] Member type '{member_type}' not found\nAvailable: {list(code['slenderness'].keys())}"
                )
            ]

        slenderness_data = code["slenderness"][member_type]
        limit = slenderness_data["limit"]
        description = slenderness_data["description"]

        # Validation
        is_valid = actual_slenderness <= limit
        slenderness_ratio = actual_slenderness / limit if limit > 0 else 0
        margin = limit - actual_slenderness

        # Determine status
        if slenderness_ratio <= 0.8:
            status = "OK - Good stability"
        elif slenderness_ratio <= 1.0:
            status = "OK - Within limit"
        else:
            status = "FAIL - Too slender"

        # Format response
        response = f"""Slenderness Validation Result (GB 50017-2017)

[Input]
  Actual Slenderness: {actual_slenderness:.1f}
  Member Type: {member_type}
  Description: {description}

[Design Code]
  Code: GB 50017-2017
  Reference: Article 5.3.8
  Slenderness Limit: {limit}

[Validation Result]
  Status: {status}
  Is Valid: {'Yes' if is_valid else 'No'}
  Slenderness Ratio: {slenderness_ratio:.2%} (Actual/Limit)
  Stability Margin: {margin:.1f}

[Assessment]
  {'[PASS] Slenderness within allowable limit' if is_valid else '[FAIL] Slenderness exceeds allowable limit'}
  Utilization: {slenderness_ratio:.1%}
"""

        return [
            TextContent(
                type="text",
                text=response
            )
        ]

    elif name == "validate_height_span_ratio":
        height = arguments.get("height", 0)
        span = arguments.get("span", 1)
        truss_type = arguments.get("truss_type", "plane")

        # Calculate height-to-span ratio
        height_span_ratio = height / span if span > 0 else 0

        # GB 50017-2017 constructional requirements
        # Recommended range: 0.1 - 0.2 for typical truss structures
        recommended_min = 0.1
        recommended_max = 0.2

        # Determine validation status
        if height_span_ratio < recommended_min:
            status = "WARNING - Too shallow"
            is_valid = False
            deviation = ((recommended_min - height_span_ratio) / recommended_min) * 100
            suggestion = f"Consider increasing height to at least {span * recommended_min:.0f} mm for better structural performance"
        elif height_span_ratio > recommended_max:
            status = "WARNING - Too deep"
            is_valid = False
            deviation = ((height_span_ratio - recommended_max) / recommended_max) * 100
            suggestion = f"Consider reducing height to around {span * recommended_max:.0f} mm for economy and practicality"
        else:
            status = "OK - Within recommended range"
            is_valid = True
            deviation = 0
            suggestion = "Height-to-span ratio is appropriate"

        # Additional assessment
        if height_span_ratio < 0.08:
            assessment = "[CRITICAL] Insufficient structural depth - may cause excessive deflection"
        elif height_span_ratio < recommended_min:
            assessment = "[WARNING] Below recommended minimum - consider increasing height"
        elif height_span_ratio > 0.25:
            assessment = "[WARNING] Excessive depth - uneconomical and may cause transportation/installation issues"
        elif height_span_ratio > recommended_max:
            assessment = "[CAUTION] Above recommended maximum - acceptable but less economical"
        else:
            assessment = "[PASS] Height-to-span ratio within optimal range"

        # Format response
        response = f"""Height-to-Span Ratio Validation (GB 50017-2017)

[Input]
  Truss Height: {height:.0f} mm
  Truss Span: {span:.0f} mm
  Truss Type: {truss_type}

[Calculated Ratio]
  Height/Span Ratio: {height_span_ratio:.3f} ({height_span_ratio*100:.1f}%)

[Design Code]
  Code: GB 50017-2017
  Reference: Chapter 7 - Constructional Requirements
  Recommended Range: {recommended_min:.2f} - {recommended_max:.2f} (10% - 20%)

[Validation Result]
  Status: {status}
  Is Valid: {'Yes' if is_valid else 'No'}
  {'Deviation: ' + f'{deviation:.1f}%' if not is_valid else 'Within Range'}

[Assessment]
  {assessment}

[Suggestion]
  {suggestion}
"""

        return [
            TextContent(
                type="text",
                text=response
            )
        ]

    elif name == "get_code_info":
        code_name = arguments.get("code_name", "GB50017-2017")

        if code_name not in DESIGN_CODES:
            return [
                TextContent(
                    type="text",
                    text=f"[ERROR] Code '{code_name}' not found\nAvailable: {list(DESIGN_CODES.keys())}"
                )
            ]

        code = DESIGN_CODES[code_name]

        # Format response
        response = f"""Design Code Information

[Basic Information]
  Name: {code['name']}
  Description: {code['description']}
  Country: {code['country']}
  Year: {code['year']}

[Strength Requirements]
  Available Material Grades: {', '.join(code['strength'].keys())}

[Deflection Limits]
  Roof Truss: {code['deflection']['roof_truss']['limit']}
  Floor Beam: {code['deflection']['floor_beam']['limit']}
  Crane Beam: {code['deflection']['crane_beam']['limit']}
  Cantilever: {code['deflection']['cantilever']['limit']}

[Slenderness Limits]
  Compression Truss Members: {code['slenderness']['compression_truss']['limit']}
  Tension Truss Members: {code['slenderness']['tension_truss']['limit']}
  Compression Columns: {code['slenderness']['compression_column']['limit']}
"""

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
