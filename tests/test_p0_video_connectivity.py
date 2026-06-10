"""
tests/test_p0_video_connectivity.py
P0-Video: 视频连通性验证
目的：快速确认哪些模型支持视频输入（Base64方式）
"""

import os

import pytest
from datetime import datetime
from pathlib import Path
from utils.api_caller import UnifiedAPICaller

def test_p0_video_connectivity(models_config, api_caller, encoder, result_recorder):
    """
    P0-Video: 视频连通性测试
    只测 1MB 视频，快速筛选支持视频的模型
    """
    print(f"\n{'='*70}")
    print("【P0-Video】视频连通性验证 — 1MB视频Base64方式")
    print(f"{'='*70}")

    # 创建视频专用 caller，超时 120 秒
    video_caller = UnifiedAPICaller(timeout=120)
    print("⏱️ 视频测试使用 120 秒超时")

    video_path = "data/generated/video_1mb.mp4"
    
    if not Path(video_path).exists():
        pytest.skip(f"缺少测试视频: {video_path}")
        return
    
    actual_size_mb = Path(video_path).stat().st_size / (1024 * 1024)
    print(f"📹 测试视频: {video_path} ({actual_size_mb:.1f}MB)")
    
    # 从 .env 读取或测试全部模型
    video_filter = os.getenv("VL_VIDEO_MODELS")
    if video_filter:
        allowed = [name.strip().strip('"').strip("'") for name in video_filter.split(",")]
        test_models = [m for m in models_config if m.name in allowed]
    else:
        test_models = models_config
    
    supported_models = []
    unsupported_models = []
    
    for model in test_models:
        print(f"\n【模型】{model.name}", end=" ")
        
        try:
            data_uri = encoder.encode_file(video_path)
        except Exception as e:
            print(f"❌ 编码失败: {e}")
            continue
        
        result = video_caller.call(
            model=model,
            method="base64",
            image_data=data_uri,
            prompt="请描述这个视频的内容"
        )
        
        if result.success:
            supported_models.append(model.name)
            print(f"✅ 支持视频 ({result.latency_ms:.0f}ms)")
            status = "pass"
        else:
            unsupported_models.append((model.name, result.error_type))
            print(f"❌ 不支持视频 ({result.error_type})")
            status = "fail"
        
        result_recorder.record({
            "timestamp": datetime.now().isoformat(),
            "model": model.name,
            "test_case": "P0-Video-连通性-1MB",
            "method": "base64",
            "status": status,
            "latency_ms": result.latency_ms,
            "error_type": result.error_type,
            "error_msg": result.error_msg,
            "details": {"video_size_mb": actual_size_mb}
        })
    
    # 汇总
    print(f"\n{'='*70}")
    print("【P0-Video 汇总】")
    print(f"✅ 支持视频 ({len(supported_models)}个): {', '.join(supported_models) or '无'}")
    print(f"❌ 不支持视频 ({len(unsupported_models)}个):")
    for name, err in unsupported_models:
        print(f"   - {name}: {err}")
    print(f"{'='*70}")
    
    # 断言：至少有一个模型支持视频（否则测试无意义）
    assert len(supported_models) > 0, "没有模型支持视频输入，请检查模型配置或视频格式"