"""
tests/test_p0_video_url_connectivity.py
P0-Video-URL: 视频URL连通性验证
目的：确认支持URL的模型能否通过外部链接接收视频输入
"""

import os
import pytest
from datetime import datetime
from pathlib import Path
import yaml


def test_p0_video_url_connectivity(models_config, api_caller, result_recorder):
    """
    P0-Video-URL: 视频URL连通性测试
    只测1MB视频，快速筛选支持URL视频输入的模型
    """
    print(f"\n{'='*70}")
    print("【P0-Video-URL】视频URL连通性验证 — 1MB视频")
    print(f"{'='*70}")
    
    # 加载视频URL配置
    url_path = Path("config/video_urls.yaml")
    if not url_path.exists():
        pytest.skip("缺少 config/video_urls.yaml，请先上传视频到图床并配置URL")
        return
    
    with open(url_path, encoding="utf-8") as f:
        video_urls = yaml.safe_load(f)
    
    video_url = video_urls.get("connectivity", {}).get("1MB")
    if not video_url:
        pytest.skip("config/video_urls.yaml 中未配置 connectivity.1MB")
        return
    
    print(f"📹 测试视频URL: {video_url}")
    
    # 过滤支持URL的模型
    url_models = [m for m in models_config if "url" in m.supported_methods]
    
    if not url_models:
        print("⏭️ 没有支持URL的模型")
        pytest.skip("无支持URL的模型")
        return
    
    print(f"📹 测试模型: {', '.join([m.name for m in url_models])}")
    
    supported = []
    unsupported = []
    
    for model in url_models:
        print(f"\n【模型】{model.name}", end=" ")
        
        # 使用120秒超时（视频下载+处理慢）
        result = api_caller.call(
            model=model,
            method="url",
            image_data=video_url,
            prompt="请描述这个视频的内容"
        )
        
        if result.success:
            supported.append(model.name)
            print(f"✅ 支持URL视频 ({result.latency_ms:.0f}ms)")
            status = "pass"
        else:
            unsupported.append((model.name, result.error_type))
            print(f"❌ 不支持URL视频 ({result.error_type})")
            print(f"      错误: {result.error_msg[:100]}...")
            status = "fail"
        
        result_recorder.record({
            "timestamp": datetime.now().isoformat(),
            "model": model.name,
            "test_case": "P0-Video-URL-连通性-1MB",
            "method": "url",
            "status": status,
            "latency_ms": result.latency_ms,
            "error_type": result.error_type,
            "error_msg": result.error_msg,
            "details": {"video_url": video_url}
        })
    
    # 汇总
    print(f"\n{'='*70}")
    print("【P0-Video-URL 汇总】")
    print(f"✅ 支持 ({len(supported)}个): {', '.join(supported) or '无'}")
    print(f"❌ 不支持 ({len(unsupported)}个):")
    for name, err in unsupported:
        print(f"   - {name}: {err}")
    print(f"{'='*70}")
    
    assert len(supported) > 0, "没有模型支持URL视频输入"