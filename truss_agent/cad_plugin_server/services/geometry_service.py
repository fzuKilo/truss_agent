"""
Geometry Service - Extract and convert geometry data for CAD plugin

This module extracts node coordinates and member connections from the workflow
state and converts them to a JSON format that can be easily consumed by the
.NET AutoCAD plugin.

Author: Truss Agent Team
Date: 2025-11-19
Version: 1.0.0
"""

import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


def extract_geometry_data(state: dict) -> Dict[str, Any]:
    """
    Extract geometry data (nodes and members) from workflow state

    Args:
        state: Final workflow state containing truss_params and other data

    Returns:
        Dictionary with 'nodes' and 'members' arrays in JSON-friendly format
        {
            "nodes": [
                {"id": 0, "x": 0.0, "y": 0.0, "z": 0.0},
                ...
            ],
            "members": [
                {"id": 0, "start_node": 0, "end_node": 1},
                ...
            ],
            "bounds": {
                "min_x": ..., "max_x": ...,
                "min_y": ..., "max_y": ...,
                "min_z": ..., "max_z": ...
            }
        }
    """
    logger.info("Extracting geometry data from state...")

    try:
        # Get truss parameters
        truss_params = state.get("truss_params", {})
        truss_type = truss_params.get("truss_type", "plane")

        # Check if nodes and members are already in state
        if "nodes" in state and "members" in state:
            nodes = state["nodes"]
            members = state["members"]
        else:
            # Generate geometry from parameters
            nodes, members = generate_geometry_from_params(truss_params)

        # Convert to JSON-friendly format
        nodes_json = convert_nodes_to_json(nodes)
        members_json = convert_members_to_json(members)

        # Calculate bounding box
        bounds = calculate_bounds(nodes_json)

        geometry = {
            "nodes": nodes_json,
            "members": members_json,
            "bounds": bounds,
            "truss_type": truss_type
        }

        logger.info(f"Geometry extracted: {len(nodes_json)} nodes, {len(members_json)} members")
        return geometry

    except Exception as e:
        logger.error(f"Failed to extract geometry: {e}")
        import traceback
        traceback.print_exc()

        # Return empty geometry on error
        return {
            "nodes": [],
            "members": [],
            "bounds": {},
            "error": str(e)
        }


def generate_geometry_from_params(truss_params: dict) -> tuple:
    """
    Generate node coordinates and member connections from truss parameters

    Args:
        truss_params: Dictionary containing truss design parameters

    Returns:
        Tuple of (nodes, members)
        - nodes: List of node coordinates
        - members: List of member connections
    """
    logger.info("Generating geometry from parameters...")

    truss_type = truss_params.get("truss_type", "plane")

    if truss_type in ["grid", "space"]:
        # 3D truss (grid or space truss)
        return generate_3d_truss_geometry(truss_params)
    else:
        # 2D planar truss
        return generate_2d_truss_geometry(truss_params)


def generate_2d_truss_geometry(params: dict) -> tuple:
    """
    Generate 2D planar truss geometry

    Generates a simple Warren truss (triangular pattern) for 2D planar trusses.

    Args:
        params: Truss parameters

    Returns:
        (nodes, members)
    """
    span = params.get("span", 12000)
    height = params.get("height", 2000)
    segments = params.get("segments", 8)

    # Generate nodes for simple Warren truss
    nodes = []
    members = []

    # Ensure even number of segments for Warren truss
    if segments % 2 != 0:
        segments += 1

    segment_length = span / segments

    # Bottom chord nodes (y=0)
    for i in range(segments + 1):
        x = i * segment_length
        nodes.append({"id": i, "x": x, "y": 0, "z": 0})

    # Top chord nodes (y=height)
    for i in range(segments + 1):
        x = i * segment_length
        node_id = segments + 1 + i
        nodes.append({"id": node_id, "x": x, "y": height, "z": 0})

    # Generate members
    member_id = 0

    # Bottom chord members
    for i in range(segments):
        members.append({
            "id": member_id,
            "start_node": i,
            "end_node": i + 1
        })
        member_id += 1

    # Top chord members
    for i in range(segments):
        start = segments + 1 + i
        end = segments + 1 + i + 1
        members.append({
            "id": member_id,
            "start_node": start,
            "end_node": end
        })
        member_id += 1

    # Web members (diagonals and verticals)
    for i in range(segments + 1):
        bottom_node = i
        top_node = segments + 1 + i

        # Vertical or diagonal member
        members.append({
            "id": member_id,
            "start_node": bottom_node,
            "end_node": top_node
        })
        member_id += 1

        # Diagonal members for Warren truss pattern
        if i < segments:
            if i % 2 == 0:
                # Left diagonal
                members.append({
                    "id": member_id,
                    "start_node": bottom_node,
                    "end_node": top_node + 1
                })
            else:
                # Right diagonal
                members.append({
                    "id": member_id,
                    "start_node": bottom_node + 1,
                    "end_node": top_node
                })
            member_id += 1

    return nodes, members


def generate_3d_truss_geometry(params: dict) -> tuple:
    """
    Generate 3D space truss geometry

    Args:
        params: Truss parameters

    Returns:
        (nodes, members)
    """
    from utils.space_truss_generator import SpaceTrussGenerator

    span_x = params.get("span_x", params.get("span", 24000))
    span_y = params.get("span_y", 12000)
    height = params.get("height", 4000)
    segments_x = params.get("segments_x", params.get("segments", 8))
    segments_y = params.get("segments_y", 4)
    grid_pattern = params.get("grid_pattern", "orthogonal")

    # ⭐ 修复: SpaceTrussGenerator使用generate()方法
    generator = SpaceTrussGenerator(params)
    result = generator.generate()

    # ⭐ 使用正确的键名
    nodes = result.get("all_nodes", [])
    members = result.get("members", [])

    return nodes, members


def convert_nodes_to_json(nodes: List) -> List[Dict]:
    """
    Convert nodes to JSON-friendly format

    Args:
        nodes: List of node coordinates (various formats supported)

    Returns:
        List of node dictionaries with id, x, y, z
    """
    nodes_json = []

    for i, node in enumerate(nodes):
        if isinstance(node, dict):
            # Already in dict format
            node_dict = {
                "id": node.get("id", i),
                "x": float(node.get("x", 0)),
                "y": float(node.get("y", 0)),
                "z": float(node.get("z", 0))
            }
        elif isinstance(node, (list, tuple)):
            # Coordinate array [x, y] or [x, y, z]
            node_dict = {
                "id": i,
                "x": float(node[0]) if len(node) > 0 else 0.0,
                "y": float(node[1]) if len(node) > 1 else 0.0,
                "z": float(node[2]) if len(node) > 2 else 0.0
            }
        else:
            # Unknown format, skip
            logger.warning(f"Unknown node format: {node}")
            continue

        nodes_json.append(node_dict)

    return nodes_json


def convert_members_to_json(members: List) -> List[Dict]:
    """
    Convert members to JSON-friendly format

    Args:
        members: List of member connections (various formats supported)

    Returns:
        List of member dictionaries with id, start_node, end_node
    """
    members_json = []

    for i, member in enumerate(members):
        if isinstance(member, dict):
            # Already in dict format
            member_dict = {
                "id": member.get("id", i),
                "start_node": int(member.get("start_node", member.get("start", 0))),
                "end_node": int(member.get("end_node", member.get("end", 0)))
            }
        elif isinstance(member, (list, tuple)) and len(member) >= 2:
            # Connection array [start, end]
            member_dict = {
                "id": i,
                "start_node": int(member[0]),
                "end_node": int(member[1])
            }
        else:
            # Unknown format, skip
            logger.warning(f"Unknown member format: {member}")
            continue

        members_json.append(member_dict)

    return members_json


def calculate_bounds(nodes: List[Dict]) -> Dict[str, float]:
    """
    Calculate bounding box of the geometry

    Args:
        nodes: List of node dictionaries

    Returns:
        Dictionary with min/max for x, y, z
    """
    if not nodes:
        return {}

    x_coords = [n["x"] for n in nodes]
    y_coords = [n["y"] for n in nodes]
    z_coords = [n["z"] for n in nodes]

    bounds = {
        "min_x": min(x_coords),
        "max_x": max(x_coords),
        "min_y": min(y_coords),
        "max_y": max(y_coords),
        "min_z": min(z_coords),
        "max_z": max(z_coords)
    }

    return bounds


def get_geometry_statistics(geometry: Dict) -> Dict[str, Any]:
    """
    Calculate statistics about the geometry

    Args:
        geometry: Geometry dictionary

    Returns:
        Statistics dictionary
    """
    nodes = geometry.get("nodes", [])
    members = geometry.get("members", [])
    bounds = geometry.get("bounds", {})

    stats = {
        "node_count": len(nodes),
        "member_count": len(members),
        "span_x": bounds.get("max_x", 0) - bounds.get("min_x", 0),
        "span_y": bounds.get("max_y", 0) - bounds.get("min_y", 0),
        "height": bounds.get("max_z", 0) - bounds.get("min_z", 0)
    }

    return stats
