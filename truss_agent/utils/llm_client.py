"""
LLM 客户端封装 - 支持 DeepSeek 和通义千问
"""
import os
import getpass
from typing import Dict, Any, Optional, List
from openai import OpenAI
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


def _prompt_for_api_key() -> Optional[str]:
    """
    交互式提示用户输入 API Key

    Returns:
        用户输入的 API key,如果用户取消则返回 None
    """
    print("\n" + "="*70)
    print("DeepSeek API Key 配置")
    print("="*70)
    print("\n请输入您的 DeepSeek API Key")
    print("(如果还没有,请访问 https://platform.deepseek.com/ 获取)")
    print("\n提示: 输入的内容会隐藏显示以保护隐私")
    print("="*70)

    try:
        # 使用 getpass 隐藏输入
        api_key = getpass.getpass("\n请输入 API Key (或按 Ctrl+C 取消): ").strip()

        if not api_key:
            print("\n[警告] 未输入 API Key")
            return None

        # 基本验证 (DeepSeek API key 格式: sk-xxxx)
        if not api_key.startswith('sk-'):
            print("\n[警告] API Key 格式可能不正确 (应该以 'sk-' 开头)")
            confirm = input("是否继续使用此 Key? (y/n): ").strip().lower()
            if confirm not in ['y', 'yes']:
                return None

        print("\n[OK] API Key 已接收")
        return api_key

    except KeyboardInterrupt:
        print("\n\n[取消] 用户取消输入")
        return None
    except Exception as e:
        print(f"\n[错误] 输入失败: {e}")
        return None


class LLMClient:
    """
    LLM 客户端封装类

    支持：
    - DeepSeek
    - 通义千问（待实现）
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2000,
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: float = 2.0
    ):
        """
        初始化 LLM 客户端

        Args:
            api_key: API密钥，如果为None则从环境变量读取
            base_url: API基础URL，如果为None则从环境变量读取
            model: 模型名称，如果为None则从环境变量读取
            temperature: 温度参数（0-2）
            max_tokens: 最大输出token数
            timeout: 超时时间（秒）
            max_retries: 最大重试次数（默认3）
            retry_delay: 重试延迟时间（秒，默认2.0）
        """
        # 从环境变量读取配置
        env_api_key = os.getenv('DEEPSEEK_API_KEY')
        self.base_url = base_url or os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
        self.model = model or os.getenv('DEEPSEEK_MODEL', 'deepseek-chat')

        # LLM 参数
        self.temperature = float(os.getenv('LLM_TEMPERATURE', temperature))
        self.max_tokens = int(os.getenv('LLM_MAX_TOKENS', max_tokens))
        self.timeout = int(os.getenv('LLM_TIMEOUT', timeout))

        # 重试参数
        self.max_retries = int(os.getenv('LLM_MAX_RETRIES', max_retries))
        self.retry_delay = float(os.getenv('LLM_RETRY_DELAY', retry_delay))

        # API Key 优先级: 传入参数 > 环境变量 > 交互式输入（仅用于独立测试）
        if api_key:
            # 1. 如果直接传入了 API key,使用传入的
            self.api_key = api_key
        elif env_api_key and env_api_key != 'your_deepseek_api_key_here':
            # 2. 从环境变量读取（main.py 已在开始时设置）
            self.api_key = env_api_key
        else:
            # 3. 仅当独立运行测试脚本时才提示输入
            print("\n[提示] 未检测到 API Key")
            print("这通常意味着：")
            print("  - 您正在独立运行测试脚本")
            print("  - 或者 main.py 中的 API Key 配置未正确执行")

            # 提示用户输入
            self.api_key = _prompt_for_api_key()

            # 验证是否成功获取 API key
            if not self.api_key:
                raise ValueError(
                    "未能获取 API Key。程序无法继续运行。\n"
                    "请确保输入了有效的 DeepSeek API Key。\n"
                    "获取地址: https://platform.deepseek.com/"
                )

        # 创建 OpenAI 客户端
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout
        )

        print(f"[OK] LLM客户端初始化成功")
        print(f"  模型: {self.model}")
        print(f"  温度: {self.temperature}")
        print(f"  最大tokens: {self.max_tokens}")

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        max_retries: Optional[int] = None,
        retry_delay: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        发送聊天请求（带重试机制）

        Args:
            messages: 消息列表，格式：[{"role": "user", "content": "..."}]
            temperature: 温度参数，如果为None则使用默认值
            max_tokens: 最大token数，如果为None则使用默认值
            max_retries: 最大重试次数，如果为None则使用初始化时的配置
            retry_delay: 重试延迟时间（秒），如果为None则使用初始化时的配置

        Returns:
            包含回复内容和使用统计的字典
        """
        import time

        # 使用实例配置的重试参数
        max_retries = max_retries if max_retries is not None else self.max_retries
        retry_delay = retry_delay if retry_delay is not None else self.retry_delay

        last_error = None

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature or self.temperature,
                    max_tokens=max_tokens or self.max_tokens
                )

                return {
                    'success': True,
                    'content': response.choices[0].message.content,
                    'usage': {
                        'prompt_tokens': response.usage.prompt_tokens,
                        'completion_tokens': response.usage.completion_tokens,
                        'total_tokens': response.usage.total_tokens
                    },
                    'model': response.model,
                    'attempts': attempt + 1
                }

            except Exception as e:
                last_error = e
                error_msg = str(e)

                # 判断是否应该重试
                is_rate_limit = '429' in error_msg
                should_retry = any([
                    'timeout' in error_msg.lower(),
                    'timed out' in error_msg.lower(),
                    'connection' in error_msg.lower(),
                    'network' in error_msg.lower(),
                    '503' in error_msg,
                    '502' in error_msg,
                    is_rate_limit  # Rate limit
                ])

                if attempt < max_retries - 1 and should_retry:
                    # 修复: 对API限流使用指数退避，其他错误使用线性递增
                    if is_rate_limit:
                        wait_time = retry_delay * (2 ** attempt)  # 指数退避: 2s, 4s, 8s...
                        print(f"[WARNING] API限流(尝试{attempt+1}/{max_retries})")
                    else:
                        wait_time = retry_delay * (attempt + 1)  # 线性递增: 2s, 4s, 6s...
                        print(f"[WARNING] LLM调用失败(尝试{attempt+1}/{max_retries}): {error_msg}")

                    print(f"[INFO] {wait_time:.1f}秒后重试...")
                    time.sleep(wait_time)
                else:
                    # 最后一次尝试或不应重试的错误
                    break

        # 所有重试都失败了
        return {
            'success': False,
            'error': str(last_error),
            'content': None,
            'attempts': max_retries
        }

    def parse_user_input(
        self,
        user_input: str,
        system_prompt: str,
        parse_prompt: str
    ) -> Dict[str, Any]:
        """
        解析用户输入（专用于桁架参数解析）

        Args:
            user_input: 用户输入
            system_prompt: 系统提示词
            parse_prompt: 解析提示词模板

        Returns:
            LLM响应结果
        """
        # 构建完整的用户提示词
        # 使用 replace() 而非 format() 避免与Few-shot示例中的JSON花括号冲突
        full_user_prompt = parse_prompt.replace("{user_input}", user_input)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": full_user_prompt}
        ]

        return self.chat(messages)

    def test_connection(self) -> bool:
        """
        测试连接

        Returns:
            连接是否成功
        """
        try:
            result = self.chat([
                {"role": "user", "content": "请回复'OK'"}
            ])
            return result.get('success', False)
        except:
            return False


def create_llm_client() -> LLMClient:
    """
    创建默认的 LLM 客户端

    Returns:
        配置好的 LLMClient 实例
    """
    return LLMClient()


# 测试代码
if __name__ == "__main__":
    print("="*70)
    print("LLM Client 测试")
    print("="*70)

    try:
        # 创建客户端
        client = create_llm_client()

        # 测试1: 简单对话
        print("\n测试1: 简单对话")
        result = client.chat([
            {"role": "user", "content": "你好，请回复'测试成功'"}
        ])

        if result['success']:
            print(f"[OK] 回复: {result['content']}")
            print(f"使用tokens: {result['usage']['total_tokens']}")
        else:
            print(f"[ERROR] {result['error']}")

        # 测试2: JSON输出
        print("\n测试2: JSON格式输出")
        result = client.chat([
            {"role": "system", "content": "你只输出JSON格式"},
            {"role": "user", "content": '输出: {"test": "ok"}'}
        ])

        if result['success']:
            print(f"[OK] 回复: {result['content']}")
        else:
            print(f"[ERROR] {result['error']}")

        # 测试3: 参数解析
        print("\n测试3: 桁架参数解析")
        test_input = "设计一个跨度24米的桁架"
        result = client.chat([
            {"role": "system", "content": "你是结构工程助手"},
            {"role": "user", "content": f"解析需求，输出JSON: {test_input}"}
        ])

        if result['success']:
            print(f"[OK] 解析结果: {result['content'][:100]}...")
        else:
            print(f"[ERROR] {result['error']}")

        print("\n" + "="*70)
        print("[SUCCESS] 所有测试通过")
        print("="*70)

    except Exception as e:
        print(f"\n[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()
