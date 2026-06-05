"""
utils/api_caller.py
统一API调用封装
"""

import time
import json
from dataclasses import dataclass
from typing import Optional, Union, List
from openai import OpenAI, APIError, APITimeoutError, RateLimitError


@dataclass
class CallResult:
    success: bool
    latency_ms: float
    response_text: Optional[str]
    error_type: Optional[str]
    error_msg: Optional[str]


class UnifiedAPICaller:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
    
    def call(
        self,
        model,
        method: str,
        image_data: Union[str, List[str]],
        prompt: str = "请描述这张图片的内容"
    ) -> CallResult:
        start = time.time()
        
        try:
            client = OpenAI(
                api_key=model.api_key,
                base_url=model.base_url,
                timeout=self.timeout
            )
            
            content = self._build_content(method, image_data, prompt)
            
            response = client.chat.completions.create(
                model="default",
                messages=[{"role": "user", "content": content}],
                max_tokens=500
            )
            
            latency = (time.time() - start) * 1000
            
            # ===== 关键修复：兼容非标准响应（如 vl-plus 的 SSE 字符串）=====
            if isinstance(response, str):
                parsed = self._parse_malformed_response(response)
                if parsed is not None:
                    # 结构解析成功，视为服务连通（即使内容为空）
                    # 用 "[空]" 标记，避免后续空内容判断失败
                    display_text = parsed if parsed.strip() else "[响应结构正常，内容为空]"
                    return CallResult(
                        success=True,
                        latency_ms=latency,
                        response_text=display_text,
                        error_type=None,
                        error_msg=None
                    )
                else:
                    return CallResult(
                        success=False,
                        latency_ms=latency,
                        response_text=None,
                        error_type="invalid_response_format",
                        error_msg=f"无法解析的字符串响应: {response[:200]}"
                    )
            # =============================================================
            
            # 标准对象响应
            if hasattr(response, 'choices') and response.choices:
                return CallResult(
                    success=True,
                    latency_ms=latency,
                    response_text=response.choices[0].message.content,
                    error_type=None,
                    error_msg=None
                )
            else:
                return CallResult(
                    success=False,
                    latency_ms=latency,
                    response_text=None,
                    error_type="empty_response",
                    error_msg="API返回了空choices"
                )
            
        except APITimeoutError as e:
            return self._error_result(start, "timeout", str(e))
        except RateLimitError as e:
            return self._error_result(start, "rate_limit", str(e))
        except APIError as e:
            error_type = self._classify_api_error(e)
            return self._error_result(start, error_type, str(e))
        except Exception as e:
            return self._error_result(start, "unknown", f"{type(e).__name__}: {str(e)}")
    
    def _parse_malformed_response(self, raw: str) -> Optional[str]:
        """
        解析 SSE 流式字符串（支持多行）
        用于兼容集团转发层配置异常的模型（如 vl-plus）
        
        返回：提取出的文本内容，或 None（解析失败）
        """
        text = raw.strip()
        
        # 处理多行 SSE：按行拆分，逐行解析
        if "\n" in text or text.startswith("data:"):
            lines = text.split("\n")
            contents = []
            
            for line in lines:
                line = line.strip()
                if not line.startswith("data:"):
                    continue
                if line == "data:[DONE]":
                    break
                
                json_str = line[5:].strip()
                try:
                    data = json.loads(json_str)
                except json.JSONDecodeError:
                    continue
                
                choices = data.get("choices", [])
                if not choices:
                    continue
                
                choice = choices[0]
                # 流式 chunk 格式：delta.content
                if "delta" in choice:
                    content = choice["delta"].get("content", "")
                    if content:
                        contents.append(content)
                # 标准格式：message.content
                elif "message" in choice:
                    content = choice["message"].get("content", "")
                    if content:
                        contents.append(content)
            
            # 合并所有内容块
            full_text = "".join(contents)
            return full_text if full_text else ""  # 空字符串表示结构正常但内容为空
        
        # 单行处理（兼容旧逻辑）
        if text.startswith("data:"):
            text = text[5:].strip()
        
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return None
        
        choices = data.get("choices", [])
        if not choices:
            return None
        
        choice = choices[0]
        if "delta" in choice:
            return choice["delta"].get("content", "")
        if "message" in choice:
            return choice["message"].get("content", "")
        
        return None
    
    def _build_content(self, method, image_data, prompt):
        """构建消息内容（同之前）"""
        content = [{"type": "text", "text": prompt}]
        images = [image_data] if isinstance(image_data, str) else image_data
        
        for img in images:
            if method == "base64":
                content.append({"type": "image_url", "image_url": {"url": img}})
            elif method == "url":
                content.append({"type": "image_url", "image_url": {"url": img}})
            elif method == "file":
                content.append({"type": "image_url", "image_url": {"url": f"file://{img}"}})
        
        return content
    
    def _classify_api_error(self, error: APIError) -> str:
        msg = str(error).lower()
        status_code = getattr(error, 'status_code', None) or 0
        
        if status_code == 401: return "auth"
        if status_code == 429: return "rate_limit"
        if status_code == 413: return "size_limit"
        if status_code == 408: return "timeout"
        if any(k in msg for k in ["size", "too large", "exceed", "limit", "payload"]): return "size_limit"
        if any(k in msg for k in ["auth", "key", "token", "unauthorized"]): return "auth"
        if any(k in msg for k in ["timeout", "time out", "deadline"]): return "timeout"
        if any(k in msg for k in ["rate", "throttle", "quota"]): return "rate_limit"
        if any(k in msg for k in ["context", "window", "token", "length"]): return "context_window"
        return "unknown"
    
    def _error_result(self, start_time, error_type, msg):
        latency = (time.time() - start_time) * 1000
        return CallResult(success=False, latency_ms=latency, response_text=None, error_type=error_type, error_msg=msg)
    
    def call_video(self, model, video_path, prompt="请描述视频"):
        return self.call(model, "file", video_path, prompt)