"""
API调用封装：统一处理超时、重试、错误分类
所有测试文件都通过这个模块调用模型，保证行为一致
"""

import time
import traceback
from dataclasses import dataclass
from typing import Optional, Dict, Any
from openai import OpenAI, APIError, APITimeoutError, APIConnectionError


@dataclass
class CallResult:
    """统一的API调用结果"""
    success: bool
    content: Optional[str]           # 模型返回内容
    error_type: Optional[str]        # 错误分类：timeout / rate_limit / size_limit / auth / unknown
    error_message: Optional[str]     # 原始错误信息
    latency_ms: float                # 耗时
    prompt_tokens: Optional[int]     # 输入token
    completion_tokens: Optional[int] # 输出token
    raw_response: Optional[Any]      # 完整响应对象
    
    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "content": self.content[:200] if self.content else None,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "latency_ms": round(self.latency_ms, 2),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens
        }


class ModelCaller:
    """
    模型调用器：封装OpenAI SDK，统一处理各种异常情况
    """
    
    # 错误关键词映射到分类
    ERROR_PATTERNS = {
        "timeout": "timeout",
        "time out": "timeout",
        "connection": "connection",
        "rate limit": "rate_limit",
        "too many requests": "rate_limit",
        "413": "size_limit",
        "too large": "size_limit",
        "payload too large": "size_limit",
        "content too large": "size_limit",
        "401": "auth",
        "403": "auth",
        "invalid api key": "auth",
        "context length": "context_limit",
        "maximum context": "context_limit",
    }
    
    def __init__(self, client: OpenAI, model_id: str, timeout: int = 120):
        self.client = client
        self.model_id = model_id
        self.timeout = timeout
    
    def _classify_error(self, error_msg: str) -> str:
        """根据错误信息分类错误类型"""
        msg_lower = error_msg.lower()
        for pattern, category in self.ERROR_PATTERNS.items():
            if pattern in msg_lower:
                return category
        return "unknown"
    
    def call_with_url(self, image_url: str, prompt: str = "请描述这张图片的内容") -> CallResult:
        """使用URL方式调用"""
        start = time.time()
        try:
            response = self.client.chat.completions.create(
                model=self.model_id,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}}
                    ]
                }],
                max_tokens=500,
                timeout=self.timeout
            )
            latency = (time.time() - start) * 1000
            
            return CallResult(
                success=True,
                content=response.choices[0].message.content,
                error_type=None,
                error_message=None,
                latency_ms=latency,
                prompt_tokens=response.usage.prompt_tokens if response.usage else None,
                completion_tokens=response.usage.completion_tokens if response.usage else None,
                raw_response=response
            )
            
        except APITimeoutError as e:
            return self._make_error_result(start, e, "timeout")
        except APIConnectionError as e:
            return self._make_error_result(start, e, "connection")
        except APIError as e:
            return self._make_error_result(start, e, self._classify_error(str(e)))
        except Exception as e:
            return self._make_error_result(start, e, self._classify_error(str(e)))
    
    def call_with_base64(self, base64_data_uri: str, prompt: str = "请描述这张图片的内容") -> CallResult:
        """使用Base64方式调用"""
        start = time.time()
        try:
            response = self.client.chat.completions.create(
                model=self.model_id,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": base64_data_uri}}
                    ]
                }],
                max_tokens=500,
                timeout=self.timeout
            )
            latency = (time.time() - start) * 1000
            
            return CallResult(
                success=True,
                content=response.choices[0].message.content,
                error_type=None,
                error_message=None,
                latency_ms=latency,
                prompt_tokens=response.usage.prompt_tokens if response.usage else None,
                completion_tokens=response.usage.completion_tokens if response.usage else None,
                raw_response=response
            )
            
        except APITimeoutError as e:
            return self._make_error_result(start, e, "timeout")
        except APIConnectionError as e:
            return self._make_error_result(start, e, "connection")
        except APIError as e:
            return self._make_error_result(start, e, self._classify_error(str(e)))
        except Exception as e:
            return self._make_error_result(start, e, self._classify_error(str(e)))
    
    def _make_error_result(self, start_time: float, exception: Exception, error_type: str) -> CallResult:
        """构造错误结果"""
        latency = (time.time() - start_time) * 1000
        error_msg = str(exception)
        
        return CallResult(
            success=False,
            content=None,
            error_type=error_type,
            error_message=error_msg,
            latency_ms=latency,
            prompt_tokens=None,
            completion_tokens=None,
            raw_response=None
        )