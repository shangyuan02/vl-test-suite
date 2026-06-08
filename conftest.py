"""
conftest.py
pytest 全局 fixture
职责：为所有测试文件提供统一的"测试准备物资"
"""

import os
import json
from pathlib import Path
from datetime import datetime
from dataclasses import asdict

import pytest

# 加载 .env（必须在导入自定义模块前执行）
try:
    from dotenv import load_dotenv
    project_root = Path(__file__).resolve().parent
    env_path = project_root / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=True)
except ImportError:
    pass

# 导入项目模块
from config.loader import load_models
from utils.api_caller import UnifiedAPICaller
from utils.image_gen import ImageGenerator
from utils.encoder import ImageEncoder


# ============================================
# Fixture：模型配置
# ============================================

@pytest.fixture(scope="session")
def models_config():
    """
    加载所有模型配置
    scope="session" 表示整个测试会话只加载一次，所有测试函数共享
    """
    models = load_models()  # loader.py 内部已处理 UTF-8 编码
    
    # 支持环境变量过滤：VL_EVAL_MODELS_FILTER=qwen3.6-plus-公有云
    filter_str = os.getenv("VL_EVAL_MODELS_FILTER")
    if filter_str:
        allowed = [name.strip() for name in filter_str.split(",")]
        models = [m for m in models if m.name in allowed]
        print(f"\n[conftest] 已过滤模型，只测试: {allowed}")
    
    print(f"\n[conftest] 成功加载 {len(models)} 个模型")
    return models

@pytest.fixture(scope="session")
def image_urls():
    """
    加载图床URL配置
    用于URL方式的图像边界测试
    """
    import yaml
    url_path = Path(__file__).resolve().parent / "config" / "image_urls.yaml"
    if not url_path.exists():
        raise FileNotFoundError(
            f"\n{'='*50}\n"
            f"找不到图床URL配置：{url_path}\n"
            f"{'='*50}\n"
            f"请创建 config/image_urls.yaml 并填入图床URL\n"
            f"{'='*50}"
        )
    with open(url_path, encoding="utf-8") as f:
        return yaml.safe_load(f)

# ============================================
# Fixture：工具实例
# ============================================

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


# ============================================
# Fixture：结果记录器
# ============================================

@pytest.fixture(scope="session")
def result_recorder():
    """
    结果记录器
    每个测试通过此fixture记录结果，session结束时写入JSONL
    """
    recorder = ResultRecorder(output_path="results/results.jsonl")
    yield recorder
    recorder.flush()


class ResultRecorder:
    """结果记录器：内存缓冲 + 结束时刷盘"""
    
    def __init__(self, output_path: str):
        self.output_path = Path(output_path)
        self.buffer = []
    
    def record(self, data: dict):
        """记录一条结果"""
        self.buffer.append(data)
        
        # 控制台打印单行摘要
        status = data.get("status", "unknown")
        model = data.get("model", "unknown")
        case = data.get("test_case", "unknown")
        latency = data.get("latency_ms", 0)
        
        icon = {"pass": "✅", "fail": "❌", "skip": "⏭️"}.get(status, "?")
        print(f"  {icon} [{model}] {case}: {status} ({latency:.0f}ms)")
    
    def flush(self):
        """session结束时写入文件"""
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.output_path, "a", encoding="utf-8") as f:
            for item in self.buffer:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        print(f"\n[conftest] 结果已记录: {self.output_path} (共 {len(self.buffer)} 条)")