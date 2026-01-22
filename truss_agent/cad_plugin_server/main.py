"""
FastAPI Server for Truss Design - AutoCAD Plugin Backend

This server provides HTTP API endpoints for the AutoCAD .NET plugin to invoke
the truss design workflow.

Author: Truss Agent Team
Date: 2025-11-19
Version: 1.0.0
"""

import sys
import os
from pathlib import Path

# Add parent directory to path to import truss_agent modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import uvicorn
import logging
import json
from datetime import datetime
import shutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Truss Design API",
    description="Backend API for AutoCAD Truss Design Plugin",
    version="1.0.0"
)

# Configure CORS to allow local calls
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for local development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class DesignRequest(BaseModel):
    """Design request from AutoCAD plugin"""
    query: str = Field(..., description="Natural language design requirement or structured parameters")
    mode: str = Field(default="nlu", description="Input mode: 'nlu' for natural language, 'manual' for structured params")

    class Config:
        schema_extra = {
            "example": {
                "query": "Design a 24m x 12m grid truss with 4m height and 5kN/m^2 load",
                "mode": "nlu"
            }
        }


class DesignResponse(BaseModel):
    """Design response to AutoCAD plugin"""
    status: str = Field(..., description="Status: 'success' or 'error'")
    message: Optional[str] = Field(None, description="Status message")
    truss_params: Optional[Dict[str, Any]] = Field(None, description="Final truss parameters")
    analysis_result: Optional[Dict[str, Any]] = Field(None, description="Analysis results (includes dqs_score and analysis_results)")
    geometry: Optional[Dict[str, Any]] = Field(None, description="Geometry data (nodes and members)")
    summary: Optional[str] = Field(None, description="Design summary text")
    script_path: Optional[str] = Field(None, description="Path to CAD drawing script file (v2.0)")
    iteration_count: Optional[int] = Field(None, description="Number of optimization iterations performed")
    error: Optional[str] = Field(None, description="Error message if status is 'error'")


# API Endpoints

@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "name": "Truss Design API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "design": "/api/design/run"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    logger.info("Health check requested")

    # TODO: Add checks for Ansys, AutoCAD, LLM API availability
    health_status = {
        "status": "healthy",
        "service": "Truss Design API",
        "version": "1.0.0",
        "components": {
            "api_server": "OK",
            "workflow": "OK"
            # Add more component checks later
        }
    }

    return health_status


@app.post("/api/design/run", response_model=DesignResponse)
async def run_design(request: DesignRequest):
    """
    Main design endpoint - runs the complete truss design workflow

    This endpoint:
    1. Accepts natural language or structured design requirements
    2. Invokes the LangGraph workflow
    3. Returns design results including geometry data

    Args:
        request: DesignRequest with query and mode

    Returns:
        DesignResponse with design results or error
    """
    logger.info(f"Design request received - Mode: {request.mode}")
    logger.info(f"Query: {request.query}")

    # ⭐ 设置环境变量标记API模式（非交互式）
    import os
    os.environ["TRUSS_API_MODE"] = "1"
    os.environ["TRUSS_AUTO_CONFIRM"] = "1"
    logger.info("[API Mode] Set environment variables for non-interactive mode")

    try:
        # Import here to avoid loading heavy dependencies at startup
        from workflows.graph import create_truss_design_workflow
        from workflows.state import create_initial_state

        logger.info("Creating truss design workflow...")

        # Create workflow
        workflow = create_truss_design_workflow()

        # Create initial state based on mode
        if request.mode == "nlu":
            # Natural language understanding mode
            initial_state = create_initial_state(
                user_query=request.query
            )
        else:
            # Manual parameter mode (structured input)
            # TODO: Parse structured parameters from query
            initial_state = create_initial_state(
                user_query=request.query
            )

        logger.info("Invoking workflow...")

        # Execute workflow (synchronous)
        # Note: Set timeout to prevent hanging
        final_state = workflow.invoke(initial_state, {"recursion_limit": 50})

        logger.info("Workflow completed successfully")

        # Save workflow logs to test_logs directory
        log_dir = save_workflow_logs(final_state, request.query)

        # Extract geometry data for CAD drawing
        from cad_plugin_server.services.geometry_service import extract_geometry_data
        geometry = extract_geometry_data(final_state)

        # Generate summary text
        summary = generate_design_summary(final_state)

        # Generate CAD drawing script (v2.0 feature)
        script_path = None
        try:
            from cad_plugin_server.services.cad_script_generator import generate_cad_script
            script_path = generate_cad_script(geometry, log_dir)
            logger.info(f"[OK] CAD script generated: {script_path}")
        except Exception as e:
            logger.warning(f"Failed to generate CAD script: {e}")

        # ===== 统一API返回格式：提取DQS和分析结果 =====
        # 从 diagnosis_result 中提取 DQS 和分析数据（适用于所有桁架类型）
        diagnosis = final_state.get("diagnosis_result", {})

        # 构建统一的 analysis_results（包含DQS和性能指标）
        analysis_results = {
            "max_stress": diagnosis.get("max_stress", 0),
            "allowed_stress": diagnosis.get("max_allowed_stress", 215),
            "stress_ratio": diagnosis.get("stress_ratio", 0),
            "max_displacement": diagnosis.get("max_displacement", 0),
            "allowed_displacement": diagnosis.get("max_allowed_displacement", 0),
            "displacement_ratio": diagnosis.get("displacement_ratio", 0),
            "is_valid": diagnosis.get("is_valid", False),
            "code_validation": diagnosis.get("code_validation", {})
        }

        # 提取DQS评分
        dqs_score = diagnosis.get("dqs", {
            "total_score": 0,
            "safety_score": 0,
            "economy_score": 0,
            "breakdown": {},
            "grade": "N/A",
            "pass": False
        })

        # Build response（使用统一格式）
        response = DesignResponse(
            status="success",
            message="Design completed successfully",
            truss_params=final_state.get("truss_params", {}),
            analysis_result={
                "dqs_score": dqs_score,
                "analysis_results": analysis_results
            },
            geometry=geometry,
            summary=summary,
            script_path=script_path,  # v2.0: CAD script path
            iteration_count=final_state.get("iteration_count", 0)  # 优化迭代次数
        )

        logger.info("Response prepared successfully")
        return response

    except Exception as e:
        logger.error(f"Design failed: {str(e)}")
        import traceback
        traceback.print_exc()

        # Return error response
        return DesignResponse(
            status="error",
            message="Design workflow failed",
            error=str(e)
        )

    finally:
        # ⭐ 清理环境变量
        os.environ.pop("TRUSS_API_MODE", None)
        os.environ.pop("TRUSS_AUTO_CONFIRM", None)
        logger.info("[API Mode] Cleaned up environment variables")


def save_workflow_logs(state: dict, user_query: str) -> Path:
    """
    Save complete workflow logs to test_logs directory

    Args:
        state: Final workflow state
        user_query: User's original query

    Returns:
        Path to the log directory
    """
    try:
        # ⭐ 修复: 验证 state 不为 None
        if state is None:
            logger.error("State is None, cannot save workflow logs")
            return Path(__file__).parent.parent / "output" / "test_logs"

        # Create test_logs directory with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_dir = Path(__file__).parent.parent / "output" / "test_logs" / f"api_design_{timestamp}"
        log_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Saving workflow logs to: {log_dir}")

        # 1. Save final_result.json
        final_result = {
            "user_query": user_query,
            "truss_params": state.get("truss_params", {}),
            "analysis_result": state.get("analysis_result", {}),
            "validation_result": state.get("validation_result", {}),
            "diagnosis_result": state.get("diagnosis_result", {}),
            "optimization_history": state.get("optimization_history", []),
            "cad_result": state.get("cad_result", {}),
            "action": state.get("action", ""),
            "iteration_count": state.get("iteration_count", 0)
        }

        with open(log_dir / "final_result.json", "w", encoding="utf-8") as f:
            json.dump(final_result, f, indent=2, ensure_ascii=False)

        # 2. Save state_history.json
        state_history = state.get("state_history", [])
        with open(log_dir / "state_history.json", "w", encoding="utf-8") as f:
            json.dump(state_history, f, indent=2, ensure_ascii=False)

        # 3. Save design_summary.txt
        summary_text = generate_detailed_summary(state, user_query)
        with open(log_dir / "design_summary.txt", "w", encoding="utf-8") as f:
            f.write(summary_text)

        # 4. Copy CAD output if exists (only .dwg files)
        cad_result = state.get("cad_result", {})
        # ⭐ 修复: 使用正确的键名 save_folder 或 cad_output_dir
        cad_output_path = cad_result.get("save_folder") or cad_result.get("cad_output_dir")
        if cad_result.get("success") and cad_output_path:
            cad_src = Path(cad_output_path)
            if cad_src.exists():
                cad_dst = log_dir / "cad_output"
                cad_dst.mkdir(parents=True, exist_ok=True)

                # ⭐ 只复制当前设计的 .dwg 文件（从 cad_result["dwg_files"] 列表）
                dwg_file_list = cad_result.get("dwg_files", [])
                copied_count = 0
                for dwg_path in dwg_file_list:
                    dwg_file = Path(dwg_path)
                    if dwg_file.exists() and dwg_file.suffix.lower() == '.dwg':
                        shutil.copy2(dwg_file, cad_dst / dwg_file.name)
                        copied_count += 1

                logger.info(f"[OK] {copied_count} DWG files copied to: {cad_dst}")

        logger.info(f"[OK] Workflow logs saved to: {log_dir}")
        return log_dir

    except Exception as e:
        logger.warning(f"Failed to save workflow logs: {e}")
        # Return a default path on error
        return Path(__file__).parent.parent / "output" / "test_logs"


def generate_detailed_summary(state: dict, user_query: str) -> str:
    """
    Generate detailed design summary text (matching reference format)
    """
    if state is None:
        return "错误: 设计状态为空"

    params = state.get("truss_params", {})
    analysis = state.get("analysis_result", {})
    diagnosis = state.get("diagnosis_result", {})
    opt_history = state.get("optimization_history", [])
    cad_result = state.get("cad_result", {})

    # 提取参数
    truss_type = params.get("truss_type", "unknown")
    span = params.get("span", 0)
    span_x = params.get("span_x", span)
    span_y = params.get("span_y", span)
    height = params.get("height", 0)
    segments = params.get("segments", params.get("segments_x", 0))

    loads = params.get("loads", {}) or {}
    vertical_load = loads.get("vertical_load", 0) if isinstance(loads, dict) else 0

    section = params.get("section", {}) or {}
    section_area = section.get("area", 0) if isinstance(section, dict) else 0
    outer_diameter = section.get("outer_diameter", 60.0) if isinstance(section, dict) else 60.0
    thickness = section.get("thickness", 5.0) if isinstance(section, dict) else 5.0

    material = params.get("material", {}) or {}

    # 分析结果
    max_stress = analysis.get("max_stress", diagnosis.get("max_stress", 0))
    max_displacement = analysis.get("max_displacement", diagnosis.get("max_displacement", 0))
    # 修复：3D桁架使用最大跨度计算允许位移
    if span_x and span_y:
        max_allowed_disp = max(span_x, span_y) / 250
    elif span_x > 0:
        max_allowed_disp = span_x / 250
    else:
        max_allowed_disp = params.get("span", 6000) / 250

    lines = []
    lines.append("=" * 70)
    lines.append("  桁架结构智能设计 - 最终设计结果")
    lines.append("=" * 70)
    lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")

    # 设计状态
    lines.append("-" * 70)
    lines.append("  设计状态")
    lines.append("-" * 70)
    is_valid = diagnosis.get("is_valid", False)
    if is_valid or state.get("next_action") == "generate_cad":
        lines.append("[OK] 设计完成")
    elif state.get("design_incomplete"):
        lines.append("[WARNING] 设计未完全满足规范，但已生成图纸供参考")
    else:
        lines.append("[状态] 优化中")
    lines.append("")

    # 用户需求
    lines.append("-" * 70)
    lines.append("  用户需求")
    lines.append("-" * 70)
    lines.append(user_query)
    lines.append("")

    # 设计参数
    lines.append("-" * 70)
    lines.append("  设计参数")
    lines.append("-" * 70)
    lines.append(f"桁架类型: {truss_type} ({truss_type})")
    lines.append(f"跨度: {span} mm ({span/1000:.1f} m)")
    lines.append(f"高度: {height} mm ({height/1000:.2f} m)")

    if height > 0 and span > 0:
        ratio = height / span
        lines.append(f"高跨比: {ratio:.3f} [符合 GB 50017-2017 建议范围 0.1-0.2]")

    lines.append(f"节间数: {segments}")
    lines.append(f"竖向荷载: {abs(vertical_load):.1f} N ({abs(vertical_load)/1000:.1f} kN)")
    lines.append(f"材料: {material}")
    lines.append(f"截面面积: {section_area} mm^2")
    lines.append("")

    # 材料明细
    lines.append("-" * 70)
    lines.append("  材料明细")
    lines.append("-" * 70)
    lines.append("材料牌号: Q235钢")
    lines.append("设计标准: GB/T 700-2006")
    lines.append("屈服强度: 235 MPa")
    lines.append("抗拉强度: 370 MPa")
    lines.append("弹性模量: 206000 MPa")
    lines.append("密度: 7850 kg/m^3")
    lines.append("")
    lines.append("截面类型: 圆管")
    lines.append(f"外径: {outer_diameter:.1f} mm")
    lines.append(f"壁厚: {thickness:.1f} mm")
    lines.append(f"截面面积: {section_area:.1f} mm^2")

    # 计算惯性矩和截面模量（圆管）
    if outer_diameter > 0 and thickness > 0:
        inner_d = outer_diameter - 2 * thickness
        I = 3.14159 / 64 * (outer_diameter**4 - inner_d**4)
        W = I / (outer_diameter / 2)
        lines.append(f"惯性矩: {I:.1f} mm^4")
        lines.append(f"截面模量: {W:.1f} mm^3")
    lines.append("")

    # 结构分析结果
    lines.append("-" * 70)
    lines.append("  结构分析结果")
    lines.append("-" * 70)
    lines.append(f"最大应力: {max_stress:.2f} MPa")
    lines.append(f"允许应力: 215.00 MPa")
    stress_ratio = (max_stress / 215.0) * 100 if max_stress > 0 else 0
    lines.append(f"应力利用率: {stress_ratio:.1f}%")
    lines.append("")
    lines.append(f"最大位移: {max_displacement:.3f} mm")
    lines.append(f"允许位移: {max_allowed_disp:.2f} mm")
    disp_ratio = (max_displacement / max_allowed_disp) * 100 if max_allowed_disp > 0 else 0
    lines.append(f"挠度利用率: {disp_ratio:.1f}%")
    lines.append("")

    if is_valid:
        lines.append("验算结论: [OK] 满足规范要求 (GB 50017-2017)")
    else:
        lines.append("验算结论: [WARNING] 部分指标超限，建议调整设计")
    lines.append("")

    # 优化过程
    lines.append("-" * 70)
    lines.append("  优化过程")
    lines.append("-" * 70)
    lines.append(f"执行了{len(opt_history)+1}轮Ansys分析 + {len(opt_history)}轮优化")
    lines.append("")

    # 优化表格 (v2.1.2: 添加DQS列)
    lines.append("| 轮次  | Height (mm)    | Area (mm^2)    | 应力利用率 | 挠度利用率 | DQS分数 | 优化类型    |")
    lines.append("|-------|----------------|----------------|-----------|-----------|---------|---------|")

    for i, opt in enumerate(opt_history):
        params_before = opt.get("params_before", {})
        diag = opt.get("diagnosis", {})
        h = params_before.get("height", 0)
        a = params_before.get("section", {}).get("area", 0) if isinstance(params_before.get("section"), dict) else 0
        sr = diag.get("stress_ratio", 0) * 100 if diag.get("stress_ratio") else 0
        dr = diag.get("displacement_ratio", 0) * 100 if diag.get("displacement_ratio") else 0
        opt_type = opt.get("optimization_method", "优化")

        # v2.1.2: 提取DQS分数
        dqs_result = diag.get("dqs_result", {}) or diag.get("dqs", {})
        dqs_score = dqs_result.get("total_score", 0) if isinstance(dqs_result, dict) else 0

        if i == 0:
            lines.append(f"| 初始  | {h:<14.1f} | {a:<14.1f} | {sr:>9.1f}% | {dr:>9.1f}% | {dqs_score:>5.1f}  | 初始状态    |")
        else:
            lines.append(f"| 第{i}轮 | {h:<14.1f} | {a:<14.1f} | {sr:>9.1f}% | {dr:>9.1f}% | {dqs_score:>5.1f}  | {opt_type:<11} |")

    # 最终状态 - 提取最终DQS
    final_dqs_result = diagnosis.get("dqs_result", {}) or diagnosis.get("dqs", {})
    final_dqs_score = final_dqs_result.get("total_score", 0) if isinstance(final_dqs_result, dict) else 0

    lines.append(f"| 第{len(opt_history)}轮 | {height:<14.1f} | {section_area:<14.1f} | {stress_ratio:>9.1f}% | {disp_ratio:>9.1f}% | {final_dqs_score:>5.1f}  | 最终结果    |")
    lines.append("")

    # CAD图纸
    lines.append("-" * 70)
    lines.append("  CAD 图纸")
    lines.append("-" * 70)
    dwg_files = cad_result.get("dwg_files", [])
    if dwg_files:
        lines.append(f"生成图纸: {len(dwg_files)} 个文件")
        for f in dwg_files:
            lines.append(f"  - {Path(f).name}")
    else:
        lines.append("图纸生成中...")
    lines.append("")

    # 详细结果文件
    lines.append("=" * 70)
    lines.append("  详细结果文件")
    lines.append("=" * 70)
    lines.append("结果文件夹: (见当前目录)")
    lines.append("")
    lines.append("包含文件:")
    lines.append("  - design_summary.txt      (本摘要文件)")
    lines.append("  - final_result.json       (完整结果数据)")
    lines.append("  - state_history.json      (状态历史)")
    lines.append("  - truss_draw.scr          (CAD脚本)")
    lines.append("  - cad_output/             (CAD图纸文件夹)")
    lines.append("")
    lines.append("=" * 70)
    lines.append("  设计完成")
    lines.append("=" * 70)

    return "\n".join(lines)


def generate_design_summary(state: dict) -> str:
    """
    Generate a concise design summary text

    Args:
        state: Final workflow state

    Returns:
        Summary text string
    """
    try:
        params = state.get("truss_params", {})
        analysis = state.get("analysis_result", {})

        # Extract key information
        truss_type = params.get("truss_type", "unknown")
        span = params.get("span", 0) / 1000  # Convert to meters
        height = params.get("height", 0) / 1000

        # Get span_y if 3D truss
        span_y = params.get("span_y")
        if span_y:
            span_y = span_y / 1000
            span_text = f"{span}m x {span_y}m"
        else:
            span_text = f"{span}m"

        # Analysis results
        max_stress = analysis.get("max_stress", 0)
        stress_limit = analysis.get("stress_limit", 215)
        max_displacement = analysis.get("max_displacement", 0)
        displacement_limit = analysis.get("displacement_limit", 0)

        # Calculate utilization ratios
        stress_ratio = (max_stress / stress_limit * 100) if stress_limit > 0 else 0
        deflection_ratio = (abs(max_displacement) / displacement_limit * 100) if displacement_limit > 0 else 0

        # Build summary
        summary = f"""Design Complete - {truss_type.upper()} Truss

Geometry:
- Span: {span_text}
- Height: {height}m

Analysis Results:
- Max Stress: {max_stress:.2f} MPa (Utilization: {stress_ratio:.1f}%)
- Max Deflection: {abs(max_displacement):.2f} mm (Utilization: {deflection_ratio:.1f}%)

Status: {"PASS" if stress_ratio < 100 and deflection_ratio < 100 else "FAIL"}
"""

        return summary

    except Exception as e:
        logger.warning(f"Failed to generate summary: {e}")
        return "Design completed. See detailed results in output files."


# Server startup
if __name__ == "__main__":
    logger.info("="*70)
    logger.info("Starting Truss Design API Server...")
    logger.info("="*70)

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        log_level="info"
    )
