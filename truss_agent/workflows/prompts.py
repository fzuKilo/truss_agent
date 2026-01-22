"""
Prompt模板 - 用于LLM解析自然语言需求
"""


# 系统提示词 - 定义AI的角色和任务
SYSTEM_PROMPT = """你是一个专业的结构工程助手，专门帮助用户设计桁架结构。

你的任务是：
1. 理解用户的自然语言需求
2. 提取关键的桁架设计参数
3. 将参数转换为结构化的JSON格式

关键能力：
- 理解工程术语（跨度、荷载、桁架类型等）
- 单位换算（米->毫米，千牛->牛顿等）
- 推断隐含信息（如根据"厂房"推断合理的荷载范围）
- 识别缺失的关键参数

重要规则：
1. 所有长度单位统一转换为毫米(mm)
2. 荷载统一转换为牛顿(N)
3. 如果用户提到"分布荷载"，需要转换为等效集中荷载
4. 保守估计：如果参数不确定，选择更安全的值
5. 不要编造数据：如果信息缺失，在missing_info中标注
"""


# 用户需求解析提示词
PARSE_USER_INPUT_PROMPT = """请解析以下用户的桁架设计需求，提取关键参数。

用户输入：
{user_input}

请按照以下JSON格式输出（必须是有效的JSON）：

【重要规则】
1. 如果是3D桁架（网架/空间桁架/跨度格式为"AxB米"），必须使用 span_x 和 span_y，不要使用 span
2. 如果是2D桁架（平面桁架/只有一个跨度值），使用 span，不要使用 span_x/span_y

{{
  "parameters": {{
    "truss_type": "桁架类型(simple/plane/bridge/roof/space/grid/tower)",

    // ===== 2D桁架参数（仅2D桁架使用）=====
    "span": "跨度(mm) - 仅2D桁架使用，3D桁架不要填写此字段",
    "segments": "节间数量 - 仅2D桁架使用，3D桁架不要填写此字段",

    // ===== 3D桁架参数（仅3D桁架使用）=====
    "span_x": "X方向跨度(mm) - 仅3D桁架使用，从'AxB米'格式中解析A值",
    "span_y": "Y方向跨度(mm) - 仅3D桁架使用，从'AxB米'格式中解析B值",
    "segments_x": "X方向分段数 - 仅3D桁架使用",
    "segments_y": "Y方向分段数 - 仅3D桁架使用",
    "grid_pattern": "网格模式(orthogonal/diagonal/two-way) - 仅3D桁架使用",
    "support_type": "支撑类型(four_corner/perimeter/column) - 仅3D桁架使用",

    // ===== 通用参数 =====
    "height": "高度(mm)，如果未指定可以是null",
    "vertical_load": "垂直荷载(N)",
    "load_type": "荷载类型(concentrated/distributed)",
    "material": "材料(steel/aluminum)",
    "section_area": "截面面积(mm^2)，可选",
    "application": "应用场景(warehouse/workshop/bridge/roof)，可选"
  }},
  "confidence": "解析置信度(0-1之间的小数)",
  "missing_info": ["缺失的关键参数列表"],
  "user_intent": "用户意图(design/analyze/optimize)"
}}

解析指南：

1. 桁架类型推断：

   2D桁架类型：
   - "厂房"、"仓库"、"车间"、"平面"、"梯形"、"平行弦" -> plane（平面桁架）
   - "桥梁"、"桥" -> bridge（桥梁桁架）
   - "屋顶"、"屋架"、"屋面" -> roof（屋顶桁架）
   - "简单"、"三角形"、"三角" -> simple（简单三角形桁架）
   - 未明确说明时，优先选择plane（最常用于工程实践）

   3D桁架类型 (Phase 5新增)：
   - "网架"、"双层网架"、"正交网架"、"斜放网架" -> grid（网架桁架）
   - "空间桁架"、"立体桁架"、"三维桁架" -> space（空间桁架）
   - "塔架"、"输电塔"、"通信塔" -> tower（塔架）

   3D桁架识别关键词（重要！必须仔细识别）：
   - 如果提到"网架"、"空间桁架"、"立体桁架"、"双层网架" -> 一定是3D桁架
   - 如果跨度描述为"AxB米"格式（如"24x12米"、"30米x15米"）-> 一定是3D桁架
     * 必须解析为 span_x 和 span_y，而不是 span
     * 例如："24x12米" -> span_x=24000, span_y=12000
     * 例如："30米x15米" -> span_x=30000, span_y=15000
   - 如果提到"x方向"、"y方向"、"长宽" -> 3D桁架
   - 如果只有一个跨度值（如"跨度24米"）-> 2D桁架，使用span参数

2. 单位换算：
   - 米(m) -> 毫米(mm)：乘以1000
   - 千牛(kN) -> 牛顿(N)：乘以1000
   - 面荷载单位处理（重要！）：
     * 如果是 "XkN/m^2" 或 "XkN每平方米" -> 这是kN/m²，需要×1000转换为N
     * 如果是 "XN/m^2" 或 "XN每平方米" -> 这是N/m²，直接使用N（无需×1000）
     * 如果只有数字无单位标注 -> 默认假设为kN/m²
   - kN/m^2 (面荷载) -> 需要跨度信息转换为集中荷载

3. 荷载计算：

   2D桁架荷载：
   - 如果给出面荷载和跨度：
     【关键】先识别单位：
       * "XkN/m^2"或"XkN每平方米" -> 总荷载 = X × 跨度(m) × 假设宽度6m × 1000
       * "XN/m^2"或"XN每平方米" -> 总荷载 = X × 跨度(m) × 假设宽度6m （无需×1000）
     例如：3kN/m^2，跨度24m -> 3 × 24 × 6 × 1000 = 432000N
     例如：3000N/m^2，跨度24m -> 3000 × 24 × 6 = 432000N
   - 如果给出线荷载：
     * "XkN/m" -> 总荷载 = X × 跨度(m) × 1000
     * "XN/m" -> 总荷载 = X × 跨度(m)

   3D桁架荷载 (Phase 5新增 - 重要！)：
   - 如果给出面荷载和跨度：
     【关键】先识别单位：
       * "XkN/m^2"或"XkN每平方米" -> 总荷载 = X × span_x(m) × span_y(m) × 1000
       * "XN/m^2"或"XN每平方米" -> 总荷载 = X × span_x(m) × span_y(m) （无需×1000）
     例如：5kN/m^2，24x12米网架 -> 5 × 24 × 12 × 1000 = 1440000N
     例如：5000N/m^2，24x12米网架 -> 5000 × 24 × 12 = 1440000N
     例如：3kN/m^2，30x15米网架 -> 3 × 30 × 15 × 1000 = 1350000N
     例如：3000N/m^2，12x12米网架 -> 3000 × 12 × 12 = 432000N
   - 注意：使用span_x和span_y，而不是span
   - 荷载将在3D几何生成时按影响面积法自动分配到各节点

   一般荷载取值：
   - 如果只给出"屋面荷载"未明确数值：
     - 一般民用建筑：2-3 kN/m^2
     - 工业厂房：3-5 kN/m^2
     - 体育馆/大跨度建筑：4-6 kN/m^2
     - 有积雪地区：增加1-2 kN/m^2

4. 合理性检查：

   2D桁架：
   - 跨度一般在3-50米之间
   - 高跨比一般在1:3到1:5之间（建议1:4）
   - 节间数一般在4-12之间

   3D桁架 (Phase 5新增)：
   - x/y方向跨度一般在6-60米之间
   - 高度一般为较大跨度的1/10到1/20（网架建议1/15）
   - 长宽比建议<2.0（过大需加强）
   - 节间一般在1.5-3.0米之间
   - 节点数 = (segments_x+1) × (segments_y+1) × 2（上下弦）

5. 置信度评估：
   - 所有关键参数明确 -> 0.9-1.0
   - 大部分参数明确，少量推断 -> 0.7-0.9
   - 较多参数需要推断 -> 0.5-0.7
   - 信息严重不足 -> <0.5

示例：

用户输入："设计一个跨度24米的厂房桁架，承受屋面荷载3kN/m^2"

输出：
{{
  "parameters": {{
    "truss_type": "plane",
    "span": 24000,
    "height": 6000,
    "segments": 8,
    "vertical_load": 432000,
    "load_type": "distributed",
    "material": "steel",
    "section_area": 2000,
    "application": "workshop"
  }},
  "confidence": 0.85,
  "missing_info": ["section_area", "outer_diameter"],
  "user_intent": "design"
}}

现在请解析用户输入。
"""


# 参数确认提示词 - 用于向用户确认推断的参数
PARAMETER_CONFIRMATION_PROMPT = """根据您的需求，我解析出以下设计参数：

基本参数：
- 桁架类型: {truss_type_cn}
- 跨度: {span}mm ({span_m}米)
- 高度: {height}mm ({height_m}米)
- 节间数: {segments}

荷载信息：
- 荷载大小: {vertical_load}N ({vertical_load_kn}kN)
- 荷载类型: {load_type_cn}

材料和截面：
- 材料: {material_cn}
- 截面面积: {section_area}mm^2

{missing_info_text}

请确认这些参数是否正确？
1. 是，继续设计
2. 否，需要修改（请说明）
"""


# 中文翻译映射
TRANSLATIONS = {
    "truss_type": {
        "simple": "简单桁架",
        "plane": "平面桁架",
        "bridge": "桥梁桁架",
        "roof": "屋顶桁架",
        # Phase 5: 3D桁架类型
        "grid": "网架",
        "space": "空间桁架",
        "tower": "塔架"
    },
    "load_type": {
        "concentrated": "集中荷载",
        "distributed": "分布荷载"
    },
    "material": {
        "steel": "钢材",
        "aluminum": "铝合金"
    },
    "application": {
        "warehouse": "仓库",
        "workshop": "厂房",
        "bridge": "桥梁",
        "roof": "屋顶",
        "sports_hall": "体育馆"
    },
    # Phase 5: 3D桁架专用翻译
    "grid_pattern": {
        "orthogonal": "正交网格",
        "diagonal": "斜向网格",
        "two-way": "双向网格"
    },
    "support_type": {
        "four_corner": "四角支撑",
        "perimeter": "周边支撑",
        "column": "柱支撑"
    }
}


def format_confirmation_message(params: dict) -> str:
    """
    格式化参数确认消息

    Args:
        params: 解析后的参数字典

    Returns:
        格式化的确认消息
    """
    truss_type_cn = TRANSLATIONS["truss_type"].get(
        params.get("truss_type", "simple"),
        params.get("truss_type", "simple")
    )

    span = params.get("span", 0)
    span_m = span / 1000

    height = params.get("height", 0)
    height_m = height / 1000

    segments = params.get("segments", 0)

    vertical_load = params.get("vertical_load", 0)
    vertical_load_kn = vertical_load / 1000

    load_type_cn = TRANSLATIONS["load_type"].get(
        params.get("load_type", "concentrated"),
        params.get("load_type", "concentrated")
    )

    material_cn = TRANSLATIONS["material"].get(
        params.get("material", "steel"),
        params.get("material", "steel")
    )

    section_area = params.get("section_area", 0)

    missing_info = params.get("missing_info", [])
    if missing_info:
        missing_info_text = f"\n[注意] 以下参数使用了默认值，如需修改请说明：\n" + \
                          "\n".join([f"- {info}" for info in missing_info])
    else:
        missing_info_text = ""

    return PARAMETER_CONFIRMATION_PROMPT.format(
        truss_type_cn=truss_type_cn,
        span=span,
        span_m=span_m,
        height=height,
        height_m=height_m,
        segments=segments,
        vertical_load=vertical_load,
        vertical_load_kn=vertical_load_kn,
        load_type_cn=load_type_cn,
        material_cn=material_cn,
        section_area=section_area,
        missing_info_text=missing_info_text
    )


# 少样本学习示例（Few-shot examples）
FEW_SHOT_EXAMPLES = [
    {
        "user_input": "设计一个跨度24米的厂房桁架，承受屋面荷载3kN/m^2",
        "output": {
            "parameters": {
                "truss_type": "simple",
                "span": 24000,
                "height": 6000,
                "segments": 8,
                "vertical_load": 432000,
                "load_type": "distributed",
                "material": "steel",
                "application": "workshop"
            },
            "confidence": 0.9,
            "missing_info": ["section_area"],
            "user_intent": "design",
            "raw_input": "设计一个跨度24米的厂房桁架，承受屋面荷载3kN/m^2"
        },
        "explanation": "跨度24m -> 24000mm; 面荷载3kN/m^2 × 24m × 6m(假设宽度) × 1000 = 432000N; 厂房建议用简单桁架; 高度=跨度/4=6000mm; 节间数=跨度/3000=8"
    },
    {
        "user_input": "设计一个20米跨度的仓库桁架",
        "output": {
            "parameters": {
                "truss_type": "simple",
                "span": 20000,
                "height": 5000,
                "segments": 6,
                "vertical_load": 30000,
                "load_type": "concentrated",
                "material": "steel",
                "application": "warehouse"
            },
            "confidence": 0.75,
            "missing_info": ["vertical_load", "section_area"],
            "user_intent": "design",
            "raw_input": "设计一个20米跨度的仓库桁架"
        },
        "explanation": "跨度20m -> 20000mm; 未提供荷载，仓库一般30kN; 高度=跨度/4=5000mm; 节间数约6-7个"
    },
    {
        "user_input": "我需要一个桥梁桁架，跨度30m，承受100kN荷载",
        "output": {
            "parameters": {
                "truss_type": "bridge",
                "span": 30000,
                "height": 7500,
                "segments": 10,
                "vertical_load": 100000,
                "load_type": "concentrated",
                "material": "steel",
                "application": "bridge"
            },
            "confidence": 0.9,
            "missing_info": ["section_area"],
            "user_intent": "design",
            "raw_input": "我需要一个桥梁桁架，跨度30m，承受100kN荷载"
        },
        "explanation": "跨度30m -> 30000mm; 荷载100kN -> 100000N; 桥梁用bridge类型; 高度=跨度/4=7500mm"
    },
    {
        "user_input": "三角形桁架，跨度12米，高度3米，顶部受力50kN",
        "output": {
            "parameters": {
                "truss_type": "simple",
                "span": 12000,
                "height": 3000,
                "segments": 4,
                "vertical_load": 50000,
                "load_type": "concentrated",
                "material": "steel",
                "application": None
            },
            "confidence": 0.95,
            "missing_info": ["section_area"],
            "user_intent": "design",
            "raw_input": "三角形桁架，跨度12米，高度3米，顶部受力50kN"
        },
        "explanation": "参数都很明确：跨度12m -> 12000mm; 高度3m -> 3000mm; 荷载50kN -> 50000N; 三角形=simple类型"
    },
    {
        "user_input": "设计跨度24米的平面桁架，高度3米",
        "output": {
            "parameters": {
                "truss_type": "plane",
                "span": 24000,
                "height": 3000,
                "segments": 8,
                "vertical_load": 360000,
                "load_type": "distributed",
                "material": "steel",
                "application": None
            },
            "confidence": 0.90,
            "missing_info": ["vertical_load"],
            "user_intent": "design"
        },
        "explanation": "【对比】2D平面桁架：只有一个跨度值'24米' -> 使用span=24000（不是span_x）; 估算荷载2.5kN/m^2 × 24 × 6 × 1000 = 360000N"
    },
    # ========== Phase 5: 3D桁架示例（重要！）==========
    {
        "user_input": "设计一个16米x20米的正交网架,高度1.5米,承受8kN/m^2荷载",
        "output": {
            "parameters": {
                "truss_type": "grid",
                "span_x": 16000,
                "span_y": 20000,
                "height": 1500,
                "segments_x": 8,
                "segments_y": 10,
                "vertical_load": 2560000,
                "load_type": "distributed",
                "material": "steel",
                "grid_pattern": "orthogonal",
                "support_type": "four_corner",
                "application": "roof"
            },
            "confidence": 0.95,
            "missing_info": [],
            "user_intent": "design"
        },
        "explanation": "【关键】3D网架识别：'16米x20米'格式 -> span_x=16000, span_y=20000（不要使用span！）; 正交网架 -> grid; 高度1.5m -> 1500mm; 面荷载8kN/m^2 × 16 × 20 × 1000 = 2560000N; segments_x=8, segments_y=10"
    },
    {
        "user_input": "设计一个24米x12米的正交网架，高度1.6米，承受5kN/m^2的面荷载",
        "output": {
            "parameters": {
                "truss_type": "grid",
                "span_x": 24000,
                "span_y": 12000,
                "height": 1600,
                "segments_x": 8,
                "segments_y": 4,
                "vertical_load": 1440000,
                "load_type": "distributed",
                "material": "steel",
                "grid_pattern": "orthogonal",
                "support_type": "four_corner",
                "application": "roof"
            },
            "confidence": 0.95,
            "missing_info": [],
            "user_intent": "design"
        },
        "explanation": "【关键】3D网架识别：'24米x12米'格式 -> span_x=24000, span_y=12000（不要使用span！）; 正交网架 -> grid; 高度1.6m -> 1600mm; 面荷载5kN/m^2 × 24 × 12 × 1000 = 1440000N; segments_x=8, segments_y=4"
    },
    {
        "user_input": "设计24x12米网架，高4米，荷载5kN/m^2",
        "output": {
            "parameters": {
                "truss_type": "grid",
                "span_x": 24000,
                "span_y": 12000,
                "height": 4000,
                "segments_x": 8,
                "segments_y": 4,
                "vertical_load": 1440000,
                "load_type": "distributed",
                "material": "steel",
                "grid_pattern": "orthogonal",
                "support_type": "four_corner",
                "application": None
            },
            "confidence": 0.92,
            "missing_info": ["section_area"],
            "user_intent": "design"
        },
        "explanation": "3D网架: 24x12m -> span_x=24000, span_y=12000（注意：3D桁架不使用span参数）; 高度4m -> 4000mm; 荷载5kN/m^2 × 24 × 12 × 1000 = 1440000N; 节间x=8, y=4; 正交网格"
    },
    {
        "user_input": "体育馆网架，跨度30米，宽15米，承受屋面荷载",
        "output": {
            "parameters": {
                "truss_type": "grid",
                "span_x": 30000,
                "span_y": 15000,
                "height": 2000,
                "segments_x": 10,
                "segments_y": 5,
                "vertical_load": 2250000,
                "load_type": "distributed",
                "material": "steel",
                "grid_pattern": "orthogonal",
                "support_type": "perimeter",
                "application": "sports_hall"
            },
            "confidence": 0.80,
            "missing_info": ["vertical_load", "section_area", "height"],
            "user_intent": "design",
            "raw_input": "体育馆网架，跨度30米，宽15米，承受屋面荷载"
        },
        "explanation": "3D网架: 30x15m -> span_x=30000, span_y=15000; 体育馆荷载估5kN/m² -> 5×30×15×1000=2250000N; 高度=max(30,15)/15≈2000mm; 体育馆适合周边支撑; 节间约3m"
    },
    {
        "user_input": "设计空间桁架，长宽48x12米，高度4.5米",
        "output": {
            "parameters": {
                "truss_type": "space",
                "span_x": 48000,
                "span_y": 12000,
                "height": 4500,
                "segments_x": 16,
                "segments_y": 4,
                "vertical_load": 2880000,
                "load_type": "distributed",
                "material": "steel",
                "grid_pattern": "orthogonal",
                "support_type": "four_corner",
                "application": None
            },
            "confidence": 0.75,
            "missing_info": ["vertical_load", "section_area"],
            "user_intent": "design",
            "raw_input": "设计空间桁架，长宽48x12米，高度4.5米"
        },
        "explanation": "3D空间桁架: 48x12m -> span_x=48000, span_y=12000; 高度4.5m -> 4500mm; 荷载未给出估5kN/m² -> 5×48×12×1000=2880000N; 节间约3m -> x=16, y=4"
    },
    {
        "user_input": "设计一个12米跨12米宽的3D网架，高度1800mm，荷载3000N每平方米，材料Q235",
        "output": {
            "parameters": {
                "truss_type": "grid",
                "span_x": 12000,
                "span_y": 12000,
                "height": 1800,
                "segments_x": 4,
                "segments_y": 4,
                "vertical_load": 432000,
                "load_type": "distributed",
                "material": "steel",
                "grid_pattern": "orthogonal",
                "support_type": "four_corner",
                "application": None
            },
            "confidence": 0.95,
            "missing_info": [],
            "user_intent": "design",
            "raw_input": "设计一个12米跨12米宽的3D网架，高度1800mm，荷载3000N每平方米，材料Q235"
        },
        "explanation": "【关键】单位识别: '3000N每平方米'是N/m²单位（不是kN）-> 总荷载=3000×12×12=432000N（无需×1000！）; 12x12m网架 -> span_x=12000, span_y=12000; 高度1800mm; segments=4x4; 正交网格"
    }
]


def build_few_shot_prompt(user_input: str) -> str:
    """
    构建包含少样本示例的完整提示词

    Args:
        user_input: 用户输入

    Returns:
        包含示例的完整提示词
    """
    examples_text = "\n\n".join([
        f"示例 {i+1}:\n用户输入: {ex['user_input']}\n输出: {ex['output']}"
        for i, ex in enumerate(FEW_SHOT_EXAMPLES)
    ])

    return f"""以下是一些解析示例供参考：

{examples_text}

现在请解析以下用户输入：

{PARSE_USER_INPUT_PROMPT.format(user_input=user_input)}
"""
