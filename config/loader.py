"""
config/loader.py
配置加载器
职责：读取YAML → 解析${}占位符 → 生成Python对象
"""

import os
import re
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Any

import yaml

# ============================================
# 加载 .env 文件
# ============================================
try:
    from dotenv import load_dotenv
    
    project_root = Path(__file__).resolve().parent.parent
    env_path = project_root / ".env"
    
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=True)
    else:
        print(f"[loader] ⚠️ 未找到 .env 文件: {env_path}")
        
except ImportError:
    print("[loader] ⚠️ 未安装 python-dotenv: pip install python-dotenv")
    raise


# ============================================
# 数据类：ModelConfig
# ============================================

@dataclass
class ModelConfig:
    name: str
    model_id: str
    base_url: str
    api_key: str
    provider: str
    supported_methods: list[str]
    size_limit_mb: dict
    context_window: int
    notes: Optional[str] = None


# ============================================
# 核心类：ConfigLoader
# ============================================

class ConfigLoader:
    """
    配置加载器
    核心功能分三步：
    1. 读取 models.yaml 原始文本
    2. 解析YAML为 Python 字典，再转换为 ModelConfig 对象
    3. 用正则表达式找到所有 ${ENV_VAR}，替换为环境变量值
    
    关键改进：先解析YAML（吃掉注释），再替换占位符（只处理配置值）
    """
    
    # 正则表达式：匹配 ${VAR_NAME}
    ENV_PATTERN = re.compile(r'\$\{([^}]+)\}')
    
    def __init__(self, yaml_path: str = None):
        if yaml_path is None:
            self.yaml_path = Path(__file__).resolve().parent / "models.yaml"
        else:
            self.yaml_path = Path(yaml_path)
        
        if not self.yaml_path.exists():
            raise FileNotFoundError(
                f"找不到配置文件：{self.yaml_path}\n"
                f"请确保 config/models.yaml 存在"
            )
    
    def load(self) -> list[ModelConfig]:
        """
        主入口：加载所有模型配置
        改进后的顺序：读取 → 解析YAML → 替换占位符 → 生成对象
        """
        # ---- 第1步：读取原始文本 ----
        raw_content = self.yaml_path.read_text(encoding="utf-8")
        
        # ---- 第2步：先解析YAML为字典（注释在这里被吃掉！）----
        # yaml.safe_load 会自动忽略 # 开头的注释行
        data = yaml.safe_load(raw_content)
        
        # ---- 第3步：递归替换字典中的 ${} 占位符 ----
        # 只处理"配置值"，注释已经被 yaml.safe_load 丢弃了
        resolved_data = self._resolve_dict(data)
        
        # ---- 第4步：转换为 ModelConfig 对象 ----
        models = []
        for item in resolved_data.get("models", []):
            model = ModelConfig(
                name=item["name"],
                model_id=item["model_id"],
                base_url=item["base_url"],
                api_key=item["api_key"],
                provider=item["provider"],
                supported_methods=item["supported_methods"],
                size_limit_mb=item.get("size_limit_mb", {}),
                context_window=item.get("context_window", 0),
                notes=item.get("notes")
            )
            models.append(model)
        
        return models
    
    def _resolve_dict(self, data: Any) -> Any:
        """
        递归解析数据结构中的 ${} 占位符
        支持：dict / list / str，其他类型原样返回
        """
        if isinstance(data, dict):
            # 遍历字典，对每个值递归处理
            return {key: self._resolve_dict(value) for key, value in data.items()}
        
        elif isinstance(data, list):
            # 遍历列表，对每个元素递归处理
            return [self._resolve_dict(item) for item in data]
        
        elif isinstance(data, str):
            # 字符串：检查是否包含 ${...}，有则替换
            return self._resolve_string(data)
        
        else:
            # 数字、布尔值、None 等，原样返回
            return data
    
    def _resolve_string(self, text: str) -> str:
        """
        替换单个字符串中的 ${ENV_VAR} 为环境变量值
        """
        def replacer(match):
            env_var = match.group(1)
            value = os.getenv(env_var)
            
            if value is None:
                raise ValueError(
                    f"\n{'='*50}\n"
                    f"配置错误：环境变量 {env_var} 未设置！\n"
                    f"{'='*50}\n"
                    f"请在 .env 文件中添加：{env_var}=你的值\n"
                    f"当前 .env 路径: {Path(__file__).resolve().parent.parent / '.env'}\n"
                    f"{'='*50}"
                )
            return value
        
        return self.ENV_PATTERN.sub(replacer, text)


# ============================================
# 便捷函数
# ============================================

def load_models() -> list[ModelConfig]:
    """一行命令加载所有模型配置"""
    return ConfigLoader().load()