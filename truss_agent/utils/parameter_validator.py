"""
参数验证和默认值填充工具
"""
import json
from typing import Dict, Any, List, Tuple
from pathlib import Path
import sys

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from workflows.schema import (
    TrussParametersSchema,
    ParsedUserInput,
    get_application_defaults
)


class ParameterValidator:
    """参数验证器"""

    def __init__(self):
        self.validation_rules = {
            'span': (1000, 50000, "跨度应在1-50米之间"),
            'height': (500, 15000, "高度应在0.5-15米之间"),
            'segments': (2, 40, "节间数应在2-40之间"),
            'vertical_load': (1000, 10000000, "荷载应在1kN-10000kN之间"),
            # 3D桁架参数 (Phase 5)
            'span_x': (1000, 50000, "X方向跨度应在1-50米之间"),
            'span_y': (1000, 50000, "Y方向跨度应在1-50米之间"),
            'segments_x': (2, 40, "X方向节间数应在2-40之间"),
            'segments_y': (2, 40, "Y方向节间数应在2-40之间"),
        }

    def validate_parameters(self, params: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证参数的合理性（支持2D和3D桁架）

        Args:
            params: 参数字典

        Returns:
            (是否有效, 错误信息列表)
        """
        errors = []

        # 判断是否为3D桁架
        is_3d = (
            'span_x' in params and params.get('span_x') is not None or
            'span_y' in params and params.get('span_y') is not None or
            params.get('truss_type') in ['grid', 'space', 'tower']
        )

        # 检查必需参数
        if is_3d:
            # 3D桁架：需要 span_x, span_y (height可选，会自动计算)
            if 'span_x' not in params or params['span_x'] is None:
                errors.append(f"3D桁架缺少必需参数: span_x")
            if 'span_y' not in params or params['span_y'] is None:
                errors.append(f"3D桁架缺少必需参数: span_y")
        else:
            # 2D桁架：需要 span, height, segments
            required_fields = ['span', 'height', 'segments']
            for field in required_fields:
                if field not in params or params[field] is None:
                    errors.append(f"缺少必需参数: {field}")

        # 检查参数范围
        for field, (min_val, max_val, error_msg) in self.validation_rules.items():
            if field in params and params[field] is not None:
                value = params[field]
                if not (min_val <= value <= max_val):
                    errors.append(f"{error_msg}，当前值: {value}")

        # 检查高跨比
        if is_3d:
            # 3D桁架：使用max(span_x, span_y)
            if 'span_x' in params and 'span_y' in params and 'height' in params:
                span_x = params.get('span_x', 0)
                span_y = params.get('span_y', 0)
                height = params.get('height', 0)
                if span_x and span_y and height:
                    max_span = max(span_x, span_y)
                    ratio = height / max_span
                    # 3D桁架推荐高跨比: 0.05-0.10 (1/20 - 1/10)
                    if not (0.04 <= ratio <= 0.15):
                        errors.append(
                            f"3D桁架高跨比不合理: {ratio:.3f}，建议在0.05-0.10之间（推荐1/15）"
                        )
        else:
            # 2D桁架：使用span
            if 'span' in params and 'height' in params:
                if params['span'] and params['height']:
                    ratio = params['height'] / params['span']
                    # 2D桁架推荐高跨比: 0.1-0.2 (1/10 - 1/5)
                    if not (0.08 <= ratio <= 0.25):
                        errors.append(
                            f"2D桁架高跨比不合理: {ratio:.3f}，建议在0.1-0.2之间"
                        )

        # 检查3D桁架的长宽比
        if is_3d and 'span_x' in params and 'span_y' in params:
            span_x = params.get('span_x', 0)
            span_y = params.get('span_y', 0)
            if span_x and span_y:
                aspect_ratio = max(span_x, span_y) / min(span_x, span_y)
                if aspect_ratio > 3.0:
                    errors.append(
                        f"3D桁架长宽比过大: {aspect_ratio:.2f}，建议不超过3.0"
                    )

        # 检查荷载合理性（防止单位换算错误）
        vertical_load = params.get('vertical_load', 0)
        if vertical_load and vertical_load > 0:
            # 计算面荷载（用于合理性检查）
            if is_3d:
                span_x = params.get('span_x', 0)
                span_y = params.get('span_y', 0)
                if span_x and span_y:
                    area_m2 = (span_x / 1000) * (span_y / 1000)
                    surface_load_kn_m2 = (vertical_load / 1000) / area_m2
                    # 一般建筑面荷载范围: 1-10 kN/m²
                    if surface_load_kn_m2 > 20:
                        errors.append(
                            f"3D桁架面荷载过大: {surface_load_kn_m2:.1f} kN/m²（总荷载{vertical_load}N），"
                            f"建议检查单位是否正确（应为N而非kN）"
                        )
                    elif surface_load_kn_m2 < 0.5:
                        errors.append(
                            f"3D桁架面荷载过小: {surface_load_kn_m2:.1f} kN/m²，"
                            f"建议检查单位是否正确"
                        )
            else:
                # 2D桁架：假设宽度6m
                span = params.get('span', 0)
                if span:
                    assumed_width = 6  # 米
                    area_m2 = (span / 1000) * assumed_width
                    surface_load_kn_m2 = (vertical_load / 1000) / area_m2
                    if surface_load_kn_m2 > 20:
                        errors.append(
                            f"2D桁架面荷载过大: {surface_load_kn_m2:.1f} kN/m²（总荷载{vertical_load}N），"
                            f"建议检查单位是否正确（应为N而非kN）"
                        )
                    elif surface_load_kn_m2 < 0.5:
                        errors.append(
                            f"2D桁架面荷载过小: {surface_load_kn_m2:.1f} kN/m²，"
                            f"建议检查单位是否正确"
                        )

        return len(errors) == 0, errors

    def fill_defaults(
        self,
        params: Dict[str, Any],
        application: str = None
    ) -> Dict[str, Any]:
        """
        填充默认值

        Args:
            params: 原始参数字典
            application: 应用场景

        Returns:
            填充后的参数字典
        """
        # 复制参数
        filled_params = params.copy()

        # 如果有应用场景，先应用场景默认值
        if application:
            app_defaults = get_application_defaults(application)
            for key, value in app_defaults.items():
                if key not in filled_params or filled_params[key] is None:
                    filled_params[key] = value

        # 使用Pydantic模型的默认值
        try:
            schema = TrussParametersSchema(**filled_params)
            filled_params = schema.dict()
        except Exception as e:
            print(f"[WARNING] 参数验证失败: {e}")
            # 继续使用原参数

        return filled_params


class LLMOutputParser:
    """LLM输出解析器"""

    def __init__(self):
        self.validator = ParameterValidator()

    def parse_json_output(self, llm_output: str) -> ParsedUserInput:
        """
        解析LLM的JSON输出

        Args:
            llm_output: LLM的原始输出

        Returns:
            ParsedUserInput对象

        Raises:
            ValueError: 如果JSON解析失败
        """
        # 清理输出（去除markdown代码块标记）
        cleaned_output = self._clean_llm_output(llm_output)

        try:
            # 解析JSON
            data = json.loads(cleaned_output)

            # 创建ParsedUserInput对象
            parsed = ParsedUserInput(**data)

            return parsed

        except json.JSONDecodeError as e:
            # 处理可能包含特殊字符的输出
            safe_output = llm_output.replace('²', '^2').replace('³', '^3')
            raise ValueError(f"JSON解析失败: {e}\n原始输出:\n{safe_output}")
        except Exception as e:
            # Pydantic 验证失败，尝试填充默认值
            print(f"[WARN] Pydantic 验证失败，尝试填充默认值...")
            print(f"[DEBUG] 验证错误: {e}")

            try:
                # 填充 parameters 中的 None 值为默认值
                if 'parameters' in data:
                    params = data['parameters']

                    # 定义默认值
                    default_values = {
                        'span': 6000,           # 默认6米
                        'height': None,         # 将由validator自动计算
                        'segments': 4,          # 默认4段
                        'vertical_load': 5000,  # 默认5kN
                        'section_area': 2000,   # 默认截面积
                    }

                    # 填充 None 值
                    filled_count = 0
                    for key, default_val in default_values.items():
                        if params.get(key) is None:
                            params[key] = default_val
                            filled_count += 1
                            print(f"[INFO] 填充默认值: {key} = {default_val}")

                    print(f"[INFO] 已填充 {filled_count} 个默认值")

                    # 重新验证
                    parsed = ParsedUserInput(**data)
                    print("[OK] 使用默认值填充后验证成功")
                    return parsed

            except Exception as e2:
                print(f"[ERROR] 填充默认值后仍然失败: {e2}")
                raise ValueError(f"参数验证失败: {e}\n原始数据:\n{data}")

    def _clean_llm_output(self, output: str) -> str:
        """
        清理LLM输出（去除markdown代码块等）

        Args:
            output: 原始输出

        Returns:
            清理后的JSON字符串
        """
        # 去除前后空白
        output = output.strip()

        # 如果包含markdown代码块标记，提取其中的JSON
        if output.startswith('```'):
            lines = output.split('\n')
            # 去除第一行（```json 或 ```）
            lines = lines[1:]
            # 找到结束标记的位置
            end_marker_index = -1
            for i, line in enumerate(lines):
                if line.strip() == '```':
                    end_marker_index = i
                    break

            # 如果找到了结束标记，只保留之前的内容
            if end_marker_index >= 0:
                lines = lines[:end_marker_index]

            output = '\n'.join(lines)

        return output.strip()

    def validate_and_fill(
        self,
        parsed: ParsedUserInput
    ) -> Tuple[Dict[str, Any], List[str]]:
        """
        验证参数并填充默认值

        Args:
            parsed: 解析后的用户输入

        Returns:
            (填充后的参数字典, 警告信息列表)
        """
        warnings = []

        # 获取参数字典
        params = parsed.parameters.dict()

        # 填充默认值
        application = params.get('application')
        filled_params = self.validator.fill_defaults(params, application)

        # 验证参数
        is_valid, errors = self.validator.validate_parameters(filled_params)

        if not is_valid:
            warnings.extend(errors)

        # 检查置信度
        if parsed.confidence < 0.7:
            warnings.append(
                f"解析置信度较低({parsed.confidence:.2f})，建议人工确认参数"
            )

        # 检查缺失信息
        if parsed.missing_info:
            warnings.append(
                f"缺失以下信息，已使用默认值: {', '.join(parsed.missing_info)}"
            )

        # 重要: 将参数转换为工具期望的格式
        # 使用TrussParametersSchema的to_truss_params方法
        try:
            schema = TrussParametersSchema(**filled_params)
            filled_params = schema.to_truss_params()
        except Exception as e:
            warnings.append(f"参数格式转换警告: {e}")
            # 即使转换失败也继续，使用原参数

        return filled_params, warnings


def test_parameter_validation():
    """测试参数验证功能"""
    print("="*70)
    print("[TEST] 参数验证测试")
    print("="*70)

    validator = ParameterValidator()

    # 测试用例1: 正常参数
    print("\n测试1: 正常参数")
    params1 = {
        'span': 24000,
        'height': 6000,
        'segments': 8,
        'vertical_load': 50000
    }
    is_valid, errors = validator.validate_parameters(params1)
    print(f"参数: {params1}")
    print(f"验证结果: {'通过' if is_valid else '失败'}")
    if errors:
        print(f"错误: {errors}")

    # 测试用例2: 跨度超范围
    print("\n测试2: 跨度超范围")
    params2 = {
        'span': 60000,  # 超过50m
        'height': 6000,
        'segments': 8,
        'vertical_load': 50000
    }
    is_valid, errors = validator.validate_parameters(params2)
    print(f"参数: {params2}")
    print(f"验证结果: {'通过' if is_valid else '失败'}")
    if errors:
        print(f"错误: {errors}")

    # 测试用例3: 高跨比不合理
    print("\n测试3: 高跨比不合理")
    params3 = {
        'span': 24000,
        'height': 24000,  # 高度等于跨度
        'segments': 8,
        'vertical_load': 50000
    }
    is_valid, errors = validator.validate_parameters(params3)
    print(f"参数: {params3}")
    print(f"验证结果: {'通过' if is_valid else '失败'}")
    if errors:
        print(f"错误: {errors}")

    # 测试用例4: 默认值填充
    print("\n测试4: 默认值填充")
    params4 = {
        'span': 20000,
        'truss_type': 'simple'
    }
    filled = validator.fill_defaults(params4, application='warehouse')
    print(f"原始参数: {params4}")
    print(f"填充后参数: {filled}")

    print("\n" + "="*70)


def test_llm_output_parsing():
    """测试LLM输出解析"""
    print("="*70)
    print("[TEST] LLM输出解析测试")
    print("="*70)

    parser = LLMOutputParser()

    # 测试JSON输出（带markdown代码块）
    print("\n测试1: 标准JSON输出（带markdown）")
    llm_output1 = """```json
{
  "parameters": {
    "truss_type": "simple",
    "span": 24000,
    "height": 6000,
    "segments": 8,
    "vertical_load": 50000,
    "material": "steel"
  },
  "confidence": 0.9,
  "missing_info": ["section_area"],
  "user_intent": "design"
}
```"""

    try:
        parsed = parser.parse_json_output(llm_output1)
        print(f"解析成功!")
        print(f"桁架类型: {parsed.parameters.truss_type}")
        print(f"跨度: {parsed.parameters.span}mm")
        print(f"置信度: {parsed.confidence}")
        print(f"缺失信息: {parsed.missing_info}")

        # 验证和填充
        filled_params, warnings = parser.validate_and_fill(parsed)
        print(f"\n填充后参数: {filled_params}")
        if warnings:
            print(f"警告: {warnings}")

    except ValueError as e:
        print(f"解析失败: {e}")

    # 测试纯JSON输出（无markdown）
    print("\n测试2: 纯JSON输出")
    llm_output2 = """{
  "parameters": {
    "truss_type": "bridge",
    "span": 30000,
    "vertical_load": 100000,
    "material": "steel"
  },
  "confidence": 0.8,
  "missing_info": [],
  "user_intent": "design"
}"""

    try:
        parsed = parser.parse_json_output(llm_output2)
        print(f"解析成功!")
        print(f"桁架类型: {parsed.parameters.truss_type}")
        print(f"跨度: {parsed.parameters.span}mm")

        filled_params, warnings = parser.validate_and_fill(parsed)
        print(f"\n填充后参数 (部分): span={filled_params['span']}, height={filled_params['height']}")
        if warnings:
            print(f"警告: {warnings}")

    except ValueError as e:
        print(f"解析失败: {e}")

    print("\n" + "="*70)


if __name__ == "__main__":
    # 运行测试
    test_parameter_validation()
    print("\n")
    test_llm_output_parsing()
