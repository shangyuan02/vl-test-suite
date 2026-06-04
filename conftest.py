"""
conftest.py - 全局fixture
原则：只提供基础设施，不写测试逻辑
"""

import os
import json
import pytest
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Optional

from utils.api_caller import UnifiedAPICaller
from utils.image_gen import ImageGenerator
from utils.encoder import ImageEncoder

# ========== 数据类定义 ==========

@dataclass
class ModelConfig:
    """模型配置数据类"""
    name: str
    provider: str
    base_url: str
    api_key: str  # 从环境变量读取
    supported_methods: list[str]  # ["base64", "url", "file"]
    size_limit_mb: dict  # {"base64": 10, "url": 20}
    context_window: int
    notes: str

@dataclass
class TestResult:
    """单个测试结果记录"""
    timestamp: str
    model: str
    test_case: str
    method: str
    status: str  # "pass", "fail", "skip", "timeout"
    latency_ms: float
    error_type: Optional[str]  # "timeout", "size_limit", "auth", "unknown"
    error_msg: Optional[str]
    details: dict  # 扩展字段

# ========== Fixture ==========

@pytest.fixture(scope="session")
def models_config() -> list[ModelConfig]:
    """
    加载所有模型配置
    支持通过环境变量过滤：VL_EVAL_MODELS_FILTER=qwen3.6-plus,kimi-k2.5
    """
    import yaml
    
    with open("config/models.yaml") as f:
        raw = yaml.safe_load(f)
    
    models = []
    for item in raw["models"]:
        model = ModelConfig(
            name=item["name"],
            provider=item["provider"],
            base_url=item["base_url"],
            api_key=os.getenv(item["api_key_env"], "dummy-key"),
            supported_methods=item["supported_methods"],
            size_limit_mb=item["size_limit_mb"],
            context_window=item["context_window"],
            notes=item.get("notes", "")
        )
        models.append(model)
    
    # 过滤
    filter_str = os.getenv("VL_EVAL_MODELS_FILTER")
    if filter_str:
        allowed = filter_str.split(",")
        models = [m for m in models if m.name in allowed]
    
    return models

@pytest.fixture(scope="session")
def api_caller():
    """统一API调用器"""
    return UnifiedAPICaller(timeout=30)

@pytest.fixture(scope="session")
def image_generator():
    """图像生成器"""
    return ImageGenerator(output_dir="data/generated")

@pytest.fixture(scope="session")
def encoder():
    """编码器"""
    return ImageEncoder()

@pytest.fixture(scope="session")
def result_recorder():
    """
    结果记录器
    每个测试函数通过此fixture记录结果，session结束时写入JSONL
    """
    recorder = ResultRecorder(output_path="results/results.jsonl")
    yield recorder
    recorder.flush()

class ResultRecorder:
    """结果记录器：内存缓冲 + 结束时刷盘"""
    
    def __init__(self, output_path: str):
        self.output_path = Path(output_path)
        self.buffer = []
    
    def record(self, result: TestResult):
        self.buffer.append(asdict(result))
        # 同时打印到控制台
        status_icon = {"pass": "✅", "fail": "❌", "skip": "⏭️", "timeout": "⏱️"}
        print(f"  {status_icon.get(result.status, '?')} [{result.model}] {result.test_case}: {result.status} ({result.latency_ms:.1f}ms)")
    
    def flush(self):
        """session结束时写入文件"""
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.output_path, "a", encoding="utf-8") as f:
            for item in self.buffer:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        print(f"\n结果已记录: {self.output_path}")