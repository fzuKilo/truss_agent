"""
参数Schema定义 - 用于自然语言解析和参数验证
"""
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field, validator


class TrussParametersSchema(BaseModel):
    """
    桁架设计参数Schema

    用于：
    1. LLM解析自然语言输入时的输出格式
    2. 参数验证
    3. 默认值填充
    """

    # 基本几何参数
    truss_type: str = Field(
        default="plane",
        description="桁架类型：plane(平面桁架), simple(简单桁架), bridge(桥梁桁架), roof(屋顶桁架)"
    )

    span: float = Field(
        default=6000,
        description="桁架跨度，单位：mm",
        gt=0
    )

    height: Optional[float] = Field(
        default=None,
        description="桁架高度，单位：mm。如果未指定，将根据跨度自动计算(span/4)"
    )

    segments: int = Field(
        default=4,
        description="节间数量（分段数）",
        ge=2,
        le=20
    )

    # ========== 3D桁架参数 (Phase 5) ==========
    span_x: Optional[float] = Field(
        default=None,
        description="3D桁架X方向跨度，单位：mm。None表示2D桁架"
    )

    span_y: Optional[float] = Field(
        default=None,
        description="3D桁架Y方向跨度，单位：mm。None表示2D桁架"
    )

    segments_x: Optional[int] = Field(
        default=None,
        description="3D桁架X方向分段数。None表示使用segments",
        ge=2,
        le=20
    )

    segments_y: Optional[int] = Field(
        default=None,
        description="3D桁架Y方向分段数。None表示2D桁架",
        ge=2,
        le=20
    )

    grid_pattern: Optional[str] = Field(
        default="orthogonal",
        description="3D网格模式：orthogonal(正交), diagonal(斜向), two-way(双向)"
    )

    support_type: Optional[str] = Field(
        default="four_corner",
        description="3D支撑类型：four_corner(四角), perimeter(周边), column(柱支撑)"
    )

    # 荷载参数
    vertical_load: float = Field(
        default=5000,
        description="垂直荷载大小，单位：N（牛顿）"
    )

    load_type: str = Field(
        default="concentrated",
        description="荷载类型：concentrated(集中荷载), distributed(分布荷载)"
    )

    # 材料参数
    material: str = Field(
        default="steel",
        description="材料类型：steel(钢材), aluminum(铝合金)"
    )

    elastic_modulus: Optional[float] = Field(
        default=None,
        description="弹性模量，单位：MPa。如果未指定，根据材料类型自动填充"
    )

    # 截面参数
    section_area: Optional[float] = Field(
        default=2000,
        description="截面面积，单位：mm²"
    )

    outer_diameter: Optional[float] = Field(
        default=60,
        description="管材外径，单位：mm"
    )

    thickness: Optional[float] = Field(
        default=5,
        description="管材壁厚，单位：mm"
    )

    # 边界条件
    bc_type: str = Field(
        default="both_ends",
        description="边界条件类型：both_ends(两端支撑), cantilever(悬臂)"
    )

    # 用途/场景（用于自动推断其他参数）
    application: Optional[str] = Field(
        default=None,
        description="应用场景：warehouse(仓库), workshop(厂房), bridge(桥梁), roof(屋顶)"
    )

    @validator('height', always=True)
    def set_height(cls, v, values):
        """如果高度未指定，根据跨度自动计算"""
        if v is None and 'span' in values:
            return values['span'] / 4  # 高跨比约1:4
        return v

    @validator('elastic_modulus', always=True)
    def set_elastic_modulus(cls, v, values):
        """根据材料类型自动设置弹性模量"""
        if v is None and 'material' in values:
            material_properties = {
                'steel': 200000,      # 钢材：200 GPa
                'aluminum': 69000,    # 铝合金：69 GPa
            }
            return material_properties.get(values['material'], 200000)
        return v

    def to_truss_params(self) -> Dict[str, Any]:
        """
        转换为truss_agent使用的参数格式

        Returns:
            符合现有工具要求的参数字典
        """
        # 修复：对于3D桁架，span应该是max(span_x, span_y)
        is_3d = (self.span_x is not None and self.span_y is not None)
        if is_3d:
            span_value = max(self.span_x, self.span_y)
        else:
            span_value = self.span

        params = {
            'truss_type': self.truss_type,
            'span': span_value,
            'height': self.height,
            'segments': self.segments,
            'loads': {
                'vertical_load': self.vertical_load,
                'load_type': self.load_type
            },
            'material': {
                'name': self.material,
                'elastic_modulus': self.elastic_modulus,
                'poisson_ratio': 0.3,
                'density': 7850 if self.material == 'steel' else 2700
            },
            'section': {
                'area': self.section_area if self.section_area is not None else 2000,
                'outer_diameter': self.outer_diameter if self.outer_diameter is not None else 60,
                'thickness': self.thickness if self.thickness is not None else 5
            },
            'bc_type': self.bc_type
        }

        # 添加3D桁架参数 (Phase 5)
        if self.span_x is not None:
            params['span_x'] = self.span_x
        if self.span_y is not None:
            params['span_y'] = self.span_y
        if self.segments_x is not None:
            params['segments_x'] = self.segments_x
        if self.segments_y is not None:
            params['segments_y'] = self.segments_y
        if self.grid_pattern is not None:
            params['grid_pattern'] = self.grid_pattern
        if self.support_type is not None:
            params['support_type'] = self.support_type

        return params

    class Config:
        json_schema_extra = {
            "example": {
                "truss_type": "plane",
                "span": 24000,
                "height": 6000,
                "segments": 8,
                "vertical_load": 50000,
                "load_type": "concentrated",
                "material": "steel",
                "application": "workshop"
            }
        }


class ParsedUserInput(BaseModel):
    """
    LLM解析用户输入后的结构化输出
    """

    # 解析得到的参数
    parameters: TrussParametersSchema = Field(
        description="从用户输入中解析出的桁架参数"
    )

    # 置信度和缺失信息
    confidence: float = Field(
        default=1.0,
        description="解析置信度，0-1之间",
        ge=0,
        le=1
    )

    missing_info: List[str] = Field(
        default_factory=list,
        description="缺失的关键信息列表"
    )

    # 用户意图
    user_intent: str = Field(
        default="design",
        description="用户意图：design(设计), analyze(分析), optimize(优化)"
    )

    # 原始输入（用于调试）
    raw_input: Optional[str] = Field(
        default=None,
        description="用户的原始输入"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "parameters": {
                    "truss_type": "plane",
                    "span": 24000,
                    "height": 6000,
                    "segments": 8,
                    "vertical_load": 30000,
                    "material": "steel"
                },
                "confidence": 0.9,
                "missing_info": ["load_type"],
                "user_intent": "design",
                "raw_input": "设计一个跨度24米的厂房桁架，承受屋面荷载3kN/m²"
            }
        }


# 默认参数配置
DEFAULT_PARAMETERS = TrussParametersSchema()

# 应用场景的默认参数映射
APPLICATION_DEFAULTS = {
    "warehouse": {  # 仓库
        "truss_type": "plane",
        "vertical_load": 30000,
        "span": 20000,
        "application": "warehouse"
    },
    "workshop": {  # 厂房
        "truss_type": "plane",
        "vertical_load": 50000,
        "span": 24000,
        "application": "workshop"
    },
    "bridge": {  # 桥梁
        "truss_type": "bridge",
        "vertical_load": 100000,
        "span": 30000,
        "application": "bridge"
    },
    "roof": {  # 屋顶
        "truss_type": "roof",
        "vertical_load": 20000,
        "span": 12000,
        "application": "roof"
    }
}


def get_application_defaults(application: str) -> Dict[str, Any]:
    """
    根据应用场景获取默认参数

    Args:
        application: 应用场景名称

    Returns:
        该场景的默认参数字典
    """
    return APPLICATION_DEFAULTS.get(application, {})
