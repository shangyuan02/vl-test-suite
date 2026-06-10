"""
tests/test_p2_video_basic.py
P2: 视频基础测试 — Base64 方式

测试目标：
1. 验证支持视频的模型能否接收视频输入
2. 探测"厂商文档写 10MB 限制"是否真实
3. 确认集团网关 20MB 请求体限制对视频同样生效

测试点位：1MB / 5MB / 10MB / 12MB / 15MB
超时：120 秒（视频解析比图片慢得多）
"""

import os
import pytest
from datetime import datetime
from pathlib import Path
from utils.api_caller import UnifiedAPICaller


def test_p2_video_size_boundary(models_config, encoder, result_recorder):
    """
    P2: 视频大小边界测试（Base64 方式）
    """
    print(f"\n{'='*70}")
    print("【P2】视频大小边界测试 — Base64方式")
    print(f"{'='*70}")
    
    # 视频专用 caller：120 秒超时
    video_caller = UnifiedAPICaller(timeout=120)
    print("⏱️ 视频测试使用 120 秒超时")
    
    # 视频文件配置
    video_files = {
        1: "data/generated/video_1mb.mp4",
        5: "data/generated/video_5mb.mp4",
        10: "data/generated/video_10mb.mp4",
        12: "data/generated/video_12mb.mp4",
        15: "data/generated/video_15mb.mp4",
    }
    
    # 检查文件是否存在
    for target_mb, path in video_files.items():
        if not Path(path).exists():
            print(f"⚠️ 找不到视频文件: {path}")
            pytest.skip(f"缺少视频文件: {path}")
            return
    
    # 从 .env 读取视频测试模型列表
    video_filter = os.getenv("VL_VIDEO_MODELS")
    if video_filter:
        video_filter = video_filter.strip().strip('"').strip("'").strip()
        allowed = [name.strip().strip('"').strip("'").strip() for name in video_filter.split(",")]
        video_models = [m for m in models_config if m.name in allowed]
        print(f"\n📹 从 .env 读取视频测试模型: {allowed}")
    else:
        # 回退：自动检测
        video_models = [m for m in models_config if "vl" in m.model_id.lower() or "video" in (m.notes or "").lower()]
        print(f"\n📹 自动检测视频模型: {', '.join([m.name for m in video_models])}")
    
    if not video_models:
        print("⚠️ 未找到支持视频的模型")
        pytest.skip("无支持视频的模型")
        return
    
    print(f"   实际测试: {', '.join([m.name for m in video_models])}")
    
    for model in video_models:
        print(f"\n【模型】{model.name}")
        print(f"   文档视频限制: {model.size_limit_mb.get('url', 'N/A')}MB (URL)")
        
        consecutive_failures = 0
        max_consecutive = 2
        
        for target_mb, path in video_files.items():
            if consecutive_failures >= max_consecutive:
                print(f"   ⏹️ 连续失败{max_consecutive}次，停止该模型")
                break
            
            actual_size_mb = Path(path).stat().st_size / (1024 * 1024)
            transfer_size_mb = encoder.calculate_transfer_size(actual_size_mb)
            
            print(f"\n   🔄 测试 {target_mb}MB目标(实际{actual_size_mb:.1f}MB, 传输{transfer_size_mb:.1f}MB)...", end=" ")
            
            # Base64 编码
            try:
                data_uri = encoder.encode_file(path)
            except Exception as e:
                print(f"❌ 编码失败: {e}")
                continue
            
            # 调用API（使用视频专用caller）
            result = video_caller.call(
                model=model,
                method="base64",
                image_data=data_uri,
                prompt="请描述这个视频的内容"
            )
            
            # 判断结果
            if result.success:
                status = "pass"
                consecutive_failures = 0
                icon = "✅"
            else:
                status = "fail"
                consecutive_failures += 1
                icon = "❌"
                print(f"\n      错误类型: {result.error_type}")
                print(f"      错误信息: {result.error_msg[:150]}...")
            
            print(f"{icon} {status.upper()}")
            
            # 记录
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": f"P2-视频大小边界-{target_mb}MB",
                "method": "base64",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "target_size_mb": target_mb,
                    "actual_size_mb": actual_size_mb,
                    "transfer_size_mb": transfer_size_mb,
                    "video_path": path,
                    "consecutive_failures": consecutive_failures
                }
            })


def test_p2_video_format_placeholder():
    """视频格式测试占位（MP4/MOV/AVI）"""
    pytest.skip("P2-格式：本期仅测试MP4，其他格式待补充")