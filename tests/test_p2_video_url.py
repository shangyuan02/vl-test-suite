"""
tests/test_p2_video_url.py
P2-URL: 视频大小边界测试 — URL 方式

与 Base64 版互补：
- Base64 版：验证内嵌编码能力（受网关 20MB 限制）
- URL 版：验证外部链接能力（可能突破网关限制）
"""

import os
import pytest
from datetime import datetime
from pathlib import Path
import yaml



def test_p2_video_size_boundary_url(models_config, api_caller, result_recorder):
    """
    P2-URL: 视频大小边界测试
    使用图床 URL，测试模型下载外部视频的能力
    """
    print(f"\n{'='*70}")
    print("【P2-URL】视频大小边界测试 — URL方式")
    print(f"{'='*70}")
    
    # 加载视频 URL 配置
    import yaml
    url_path = Path("config/video_urls.yaml")
    if not url_path.exists():
        pytest.skip("缺少 config/video_urls.yaml，请先上传视频到图床并配置URL")
        return
    
    with open(url_path, encoding="utf-8") as f:
        video_urls = yaml.safe_load(f)
    
    size_urls = video_urls.get("size_boundary", {})
    
    # 测试点位
    size_points = [
        (1, "1MB"),
        (5, "5MB"),
        (10, "10MB"),
        # (12, "12MB"),
        # (15, "15MB"),
        # (20, "20MB"),  # 可选
        # (36, "36MB"),  # 可选
    ]
    
    # 过滤支持 URL 的模型
    for model in models_config:
        if "url" not in model.supported_methods:
            print(f"\n⏭️ 跳过 {model.name}（不支持url）")
            continue
        
        print(f"\n【模型】{model.name}")
        print(f"   文档视频限制: {model.size_limit_mb.get('url', 'N/A')}MB (URL)")
        
        consecutive_failures = 0
        max_consecutive = 2
        
        for target_mb, key in size_points:
            if consecutive_failures >= max_consecutive:
                print(f"   ⏹️ 连续失败{max_consecutive}次，停止该模型")
                break
            
            url = size_urls.get(key)
            if not url:
                print(f"   ⚠️ 跳过 {target_mb}MB：config/video_urls.yaml 中未配置 {key}")
                continue
            
            print(f"   🔄 测试 {target_mb}MB [{url}]...", end=" ")
            
            # 使用 120 秒超时（视频下载+处理慢）
            result = api_caller.call(
                model=model,
                method="url",
                image_data=url,
                prompt="请描述这个视频的内容"
            )
            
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
            
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": f"P2-URL-视频大小边界-{target_mb}MB",
                "method": "url",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "target_size_mb": target_mb,
                    "video_url": url,
                    "consecutive_failures": consecutive_failures
                }
            })

def test_p2_video_count_boundary_url(models_config, api_caller, result_recorder):
    """
    P2-Video-URL: 视频数量边界测试
    """
    print(f"\n{'='*70}")
    print("【P2-Video-URL】视频数量边界测试 — URL方式")
    print(f"{'='*70}")
    
    # 加载视频URL配置
    url_path = Path("config/video_urls.yaml")
    if not url_path.exists():
        pytest.skip("缺少 config/video_urls.yaml")
        return
    
    with open(url_path, encoding="utf-8") as f:
        video_urls = yaml.safe_load(f)
    
    base_url = video_urls.get("count_boundary", {}).get("base_url")
    if not base_url:
        pytest.skip("config/video_urls.yaml 中未配置 count_boundary.base_url")
        return
    
    print(f"📹 基础视频URL: {base_url}")
    print(f"   单视频大小: ~1MB")
    
    # 测试点位
    count_points = [1, 2, 3, 5, 10, 15, 20]
    
    # 过滤支持URL的模型
    url_models = [m for m in models_config if "url" in m.supported_methods]
    
    if not url_models:
        print("⏭️ 没有支持URL的模型")
        pytest.skip("无支持URL的模型")
        return
    
    print(f"📹 测试模型: {', '.join([m.name for m in url_models])}")
    
    for model in url_models:
        print(f"\n【模型】{model.name} (上下文窗口: {model.context_window} tokens)")
        
        for count in count_points:
            # 复制同一个URL N次
            urls = [base_url] * count
            
            print(f"   🔄 测试 {count} 个视频(单视频~1MB, 总下载~{count}MB)...", end=" ")
            
            result = api_caller.call(
                model=model,
                method="url",
                image_data=urls,
                prompt=f"这里有{count}个视频，请分别简要描述每个视频的内容"
            )
            
            if result.success:
                status = "pass"
                icon = "✅"
            else:
                status = "fail"
                icon = "❌"
                print(f"\n      错误类型: {result.error_type}")
                print(f"      错误信息: {result.error_msg[:150]}...")
            
            print(f"{icon} {status.upper()}")
            
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": f"P2-Video-URL-数量边界-{count}个",
                "method": "url",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "video_count": count,
                    "single_video_mb": 1.0,
                    "estimated_total_mb": count * 1.0,
                    "video_url": base_url
                }
            })