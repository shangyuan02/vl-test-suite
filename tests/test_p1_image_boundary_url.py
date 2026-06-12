"""
tests/test_p1_image_boundary_url.py
P1: 图像能力边界测试 — URL 方式

与 Base64 版（test_p1_image_boundary.py）互补：
- Base64 版：验证模型接收内嵌编码图像的能力
- URL 版：验证模型下载外部图片的能力

运行：
    pytest tests/test_p1_image_boundary_url.py -v -s
"""

import pytest
from datetime import datetime
from utils.api_caller import UnifiedAPICaller  # ← 新增导入

def test_p1_image_size_boundary_url(models_config, api_caller, image_urls, result_recorder):
    """
    P1-1 URL: 图像大小边界测试
    
    使用图床提供的真实 URL，测试模型下载不同大小图片的能力。
    测试点位：1/5/9/10/10.1/14/15/20MB
    """
    print(f"\n{'='*70}")
    print("【P1-1-URL】图像大小边界测试 — URL方式")
    print(f"{'='*70}")
    
    # pytest.skip("P1-1 大小边界测试：已测试到图床限制")

    size_urls = image_urls.get("size_boundary", {})
    
    # 测试点位与配置键映射
    size_points = [
        (1, "1MB"),
        (5, "5MB"),
        (9, "9MB"),
        (10, "10MB"),
        (10.1, "10.1MB"),
        (14, "14MB"),
        (15, "15MB"),
        (20, "20MB"),
    ]
    
    for model in models_config:
        # 只测支持 URL 的模型
        if "url" not in model.supported_methods:
            print(f"\n⏭️ 跳过 {model.name}（不支持url）")
            continue
        
        print(f"\n【模型】{model.name}")
        print(f"   文档限制: url={model.size_limit_mb.get('url', 'N/A')}MB")
        
        consecutive_failures = 0
        max_consecutive = 2
        
        for target_mb, key in size_points:
            if consecutive_failures >= max_consecutive:
                print(f"   ⏹️ 连续失败{max_consecutive}次，停止该模型")
                break
            
            url = size_urls.get(key)
            if not url:
                print(f"   ⚠️ 跳过 {target_mb}MB：config/image_urls.yaml 中未配置 {key}")
                continue
            
            print(f"   🔄 测试 {target_mb}MB [{url}]...", end=" ")
            
            result = api_caller.call(
                model=model,
                method="url",
                image_data=url,
                prompt="描述这张图片"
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
                # 失败时打印详情
                print(f"\n      错误类型: {result.error_type}")
                print(f"      错误信息: {result.error_msg[:150]}...")
            
            print(f"{icon} {status.upper()}")
            
            # 记录
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": f"P1-URL-大小边界-{target_mb}MB",
                "method": "url",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "target_size_mb": target_mb,
                    "image_url": url,
                    "consecutive_failures": consecutive_failures
                }
            })


def test_p1_image_count_boundary_url(models_config, api_caller, image_urls, result_recorder):
    """
    P1-2 URL: 图像数量边界测试
    
    使用同一张1MB图的URL，复制N次，测试模型下载多图的能力。
    测试点位：10/20/40/80张
    """
    print(f"\n{'='*70}")
    print("【P1-2-URL】图像数量边界测试 — URL方式")
    print(f"{'='*70}")
    
    count_points = [1,5,30,55,60,80]
    base_url = image_urls.get("count_boundary", {}).get("base_url")
    
    if not base_url:
        print("⚠️ 未配置 count_boundary.base_url，请在 config/image_urls.yaml 中填入1MB图的URL")
        pytest.skip("缺少数量边界URL配置")
        return
    
    # 关键修改：创建大数量专用 caller，超时 120 秒
    caller_long = UnifiedAPICaller(timeout=120)
    print("⏱️ 大数量测试（≥40张）使用 120 秒超时")
    
    for model in models_config:
        if "url" not in model.supported_methods:
            continue
        
        print(f"\n【模型】{model.name} (上下文窗口: {model.context_window} tokens)")
        
        for count in count_points:
            urls = [base_url] * count
            
            print(f"   🔄 测试 {count} 张图...", end=" ")
            
            # 关键修改：根据数量选择 caller
            caller = caller_long if count >= 40 else api_caller
            
            result = caller.call(
                model=model,
                method="url",
                image_data=urls,
                prompt=f"这里有{count}张图片，请分别简要描述每张图的内容"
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
                "test_case": f"P1-URL-数量边界-{count}张",
                "method": "url",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "image_count": count,
                    "single_image_url": base_url,
                    "estimated_total_mb": count * 1.0  # 假设每张1MB
                }
            })