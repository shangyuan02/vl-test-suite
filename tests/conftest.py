"""
pytest全局配置：模型客户端初始化、命令行参数、结果记录
"""

import pytest
import yaml
import os
from openai import OpenAI
from utils.api_caller import ModelCaller


def load_model_config(model_id: str) -> dict:
    """加载并解析模型配置（含环境变量替换）"""
    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "models.yaml")
    
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    
    cfg = config["models"][model_id].copy()
    
    # 环境变量替换：${VAR_NAME} -> os.getenv("VAR_NAME")
    def replace_env_vars(obj):
        if isinstance(obj, str) and obj.startswith("${") and obj.endswith("}"):
            env_key = obj[2:-1]
            value = os.getenv(env_key)
            if value is None:
                raise ValueError(f"环境变量 {env_key} 未设置（模型: {model_id}）")
            return value
        elif isinstance(obj, dict):
            return {k: replace_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [replace_env_vars(item) for item in obj]
        return obj
    
    return replace_env_vars(cfg)


# ===== pytest命令行参数 =====
def pytest_addoption(parser):
    parser.addoption(
        "--model-id",
        action="store",
        default="qwen3-6-plus",
        help="要测试的模型ID（对应models.yaml中的key）"
    )
    parser.addoption(
        "--output-dir",
        action="store",
        default="data/outputs",
        help="测试结果输出目录"
    )


# ===== pytest fixture =====
@pytest.fixture(scope="session")
def model_id(request) -> str:
    """当前测试的模型ID"""
    return request.config.getoption("--model-id")


@pytest.fixture(scope="session")
def model_config(model_id: str) -> dict:
    """当前模型的完整配置"""
    return load_model_config(model_id)


@pytest.fixture(scope="session")
def openai_client(model_config: dict) -> OpenAI:
    """OpenAI SDK客户端"""
    return OpenAI(
        api_key=model_config["api_key"],
        base_url=model_config["base_url"]
    )


@pytest.fixture(scope="session")
def model_caller(openai_client: OpenAI, model_config: dict) -> ModelCaller:
    """封装的模型调用器"""
    return ModelCaller(
        client=openai_client,
        model_id=model_config["model_id"],
        timeout=model_config.get("timeout", 120)
    )


@pytest.fixture(scope="session")
def documented_limits(model_config: dict) -> dict:
    """文档声明的限制（用于对比实测结果）"""
    return model_config.get("documented_limits", {})


@pytest.fixture(scope="session")
def output_dir(request) -> str:
    """结果输出目录"""
    path = request.config.getoption("--output-dir")
    os.makedirs(path, exist_ok=True)
    return path


@pytest.fixture(scope="function", autouse=True)
def record_result(request, output_dir: str, model_id: str):
    """
    自动记录每个测试的结果到JSONL。
    测试函数通过 request.node.user_properties 写入结果。
    """
    yield
    
    # 测试结束后，如果有结果记录，写入文件
    result = {}
    for prop in request.node.user_properties:
        if prop[0] == "test_result":
            result = prop[1]
            break
    
    if result:
        import json
        result["model_id"] = model_id
        result["test_name"] = request.node.name
        result["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
        
        output_file = os.path.join(output_dir, "results.jsonl")
        with open(output_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(result, ensure_ascii=False) + "\n")


import time  # 用于record_result中的时间戳