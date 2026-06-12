"""
tests/test_p1_image_boundary.py
P1: 图像能力边界测试（精细探测版）

修改说明：
- 大小边界：在 10.1MB → 15MB 之间插入 12/13/14MB 精细探测
- 数量边界：在 10张 → 50张 之间插入 20/30/40张 精细探测
- 已移除：格式支持测试（P1-3）、分辨率测试（P1-4）
- 保留：连续失败2次停止策略，避免无效请求
"""

import pytest
from datetime import datetime


def test_p1_image_size_boundary(models_config, api_caller, image_generator, encoder, result_recorder):
    """
    P1-1: 图像大小边界测试（精细探测版）
    
    探测策略：
    - 5/9/10/10.1MB：确认文档限制点附近
    - 12/13/14MB：精细探测（Qwen通用模型实际边界在10.1~15MB之间）
    - 15MB：确认失败点
    """
    pytest.skip("P1-1 大小边界测试：已测试出集团网关转发限制20MB")

    print(f"\n{'='*70}")
    print("【P1-1】图像大小边界测试 — 精细探测")
    print(f"{'='*70}")
    
    # 精细探测点位：在10.1MB和15MB之间插入12/13/14MB
    size_points = [1,5, 9, 10, 10.1, 12, 13, 14, 15]
    
    for model in models_config:
        # 只测支持Base64的模型
        if "base64" not in model.supported_methods:
            print(f"\n⏭️ 跳过 {model.name}（不支持base64）")
            continue
        
        print(f"\n【模型】{model.name}")
        print(f"   文档限制: base64={model.size_limit_mb.get('base64', 'N/A')}MB")
        
        consecutive_failures = 0
        max_consecutive = 2
        
        for target_mb in size_points:
            if consecutive_failures >= max_consecutive:
                print(f"   ⏹️ 连续失败{max_consecutive}次，停止该模型")
                break
            
            # 生成精确大小图像
            try:
                img = image_generator.generate(
                    target_size_mb=target_mb,
                    width=1920,
                    height=1080,
                    format="JPEG",
                    filename=f"p1_size_{model.model_id}_{target_mb}mb.jpg"
                )
            except Exception as e:
                print(f"   ❌ 图像生成失败 ({target_mb}MB): {e}")
                continue
            
            # Base64编码
            b64_data = encoder.encode_file(img["path"])
            transfer_size_mb = encoder.calculate_transfer_size(img["actual_size_mb"])
            
            # 调用API
            print(f"   🔄 测试 {target_mb}MB(传输{transfer_size_mb:.1f}MB)...", end=" ")
            
            result = api_caller.call(
                model=model,
                method="base64",
                image_data=b64_data,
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
            
            print(f"{icon} {status.upper()}")
            
            # 记录
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": f"P1-大小边界-{target_mb}MB",
                "method": "base64",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "target_size_mb": target_mb,
                    "actual_size_mb": img["actual_size_mb"],
                    "transfer_size_mb": transfer_size_mb,
                    "consecutive_failures": consecutive_failures
                }
            })


def test_p1_image_count_boundary(models_config, api_caller, image_generator, encoder, result_recorder):
    """
    P1-2: 图像数量边界测试（精细探测版）
    
    探测策略：
    - 1/10张：确认基础通过
    - 20/30/40张：精细探测（上次测试10通过、50失败，断点在10~50之间）
    - 50张：确认失败点（作为对照）
    """
    print(f"\n{'='*70}")
    print("【P1-2】图像数量边界测试 — 精细探测")
    print(f"{'='*70}")

    pytest.skip("P1-2 数量边界测试：已测试")
    
    # 精细探测点位：在10张和50张之间插入20/30/40张
    count_points = [1,10,14,15,20,]
    
    # 预生成一张标准图（1MB，控制总请求体大小）
    print("\n📦 预生成基础图像（1MB）...")
    base_img = image_generator.generate(
        target_size_mb=1.0,
        width=1920,
        height=1080,
        format="JPEG",
        filename="p1_count_base_1mb.jpg"
    )
    
    for model in models_config:
        if "base64" not in model.supported_methods:
            continue
        
        print(f"\n【模型】{model.name} (上下文窗口: {model.context_window} tokens)")
        
        for count in count_points:
            # 复制N份相同图片（编码N次）
            print(f"   🔄 测试 {count} 张图...", end=" ")
            
            images_b64 = []
            for i in range(count):
                b64 = encoder.encode_file(base_img["path"])
                images_b64.append(b64)
            
            # 多图调用
            result = api_caller.call(
                model=model,
                method="base64",
                image_data=images_b64,
                prompt=f"这里有{count}张图片，请分别简要描述每张图的内容"
            )
            
            if result.success:
                status = "pass"
                icon = "✅"
            else:
                status = "fail"
                icon = "❌"
            
            print(f"{icon} {status.upper()}")
            
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": f"P1-数量边界-{count}张",
                "method": "base64",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "image_count": count,
                    "single_image_mb": base_img["actual_size_mb"],
                    "estimated_total_mb": base_img["actual_size_mb"] * count * 1.33
                }
            })

# ============================================
# 以下测试已跳过（一期不执行）
# ============================================
# P1-3 格式支持：6种标准格式已全部通过，HEIC因生成工具限制未测
# P1-4 分辨率：FHD/4K/8K全部通过，分辨率不构成瓶颈
# ============================================

def test_p1_image_format_support(models_config, api_caller, image_generator, encoder, result_recorder):
    """
    P1-3: 图像格式支持测试（矩阵式）
    
    策略：
    - 7种格式：JPEG/PNG/WEBP/GIF/BMP/TIFF/HEIC
    - 统一用2MB标准尺寸，只换格式
    - 验证模型能否识别不同格式
    """
    """格式支持测试占位"""
    # pytest.skip("P1-3 格式支持：6种标准格式已在首轮验证通过，HEIC需安装pillow-heif后补充")

    print(f"\n{'='*70}")
    print("【P1-3】图像格式支持测试")
    print(f"{'='*70}")
    
    formats = ["JPEG", "PNG", "WEBP", "GIF", "BMP", "TIFF", "HEIC"]
    
    for model in models_config:
        if "base64" not in model.supported_methods:
            continue
        
        print(f"\n【模型】{model.name}")
        
        for fmt in formats:
            # 生成指定格式图像
            try:
                img = image_generator.generate(
                    target_size_mb=2.0,
                    width=1920,
                    height=1080,
                    format=fmt,
                    filename=f"p1_format_{model.model_id}_{fmt.lower()}.{fmt.lower()}"
                )
            except Exception as e:
                print(f"   ⚠️ 生成{fmt}失败: {e}")
                continue
            
            # 编码
            b64_data = encoder.encode_file(img["path"])
            
            print(f"   🔄 测试 {fmt}...", end=" ")
            
            result = api_caller.call(
                model=model,
                method="base64",
                image_data=b64_data,
                prompt=f"这是一张{fmt}格式的图片，请描述内容"
            )
            
            status = "pass" if result.success else "fail"
            icon = "✅" if result.success else "❌"
            print(f"{icon} {status.upper()}")
            
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": f"P1-格式支持-{fmt}",
                "method": "base64",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "format": fmt,
                    "actual_size_mb": img["actual_size_mb"]
                }
            })


def test_p1_image_resolution(models_config, api_caller, image_generator, encoder, result_recorder):
    """
    P1-4: 图像分辨率测试（矩阵式）
    
    策略：
    - 测试点：1920x1080(FHD) / 3840x2160(4K) / 7680x4320(8K)
    - 控制文件大小在2MB以内（低质量），避免传输耗时
    - 验证模型对高分辨率像素的理解能力
    """
    """分辨率测试占位"""
    # pytest.skip("P1-4 分辨率：FHD/4K/8K已在首轮验证全部通过，分辨率不构成瓶颈")

    print(f"\n{'='*70}")
    print("【P1-4】图像分辨率测试")
    print(f"{'='*70}")
    
    resolutions = [
        ("FHD", 1920, 1080),
        ("4K", 3840, 2160),
        ("8K", 7680, 4320),
    ]
    
    for model in models_config:
        if "base64" not in model.supported_methods:
            continue
        
        print(f"\n【模型】{model.name}")
        
        for name, w, h in resolutions:
            # 生成高分辨率但小文件（低质量）
            try:
                img = image_generator.generate(
                    target_size_mb=2.0,  # 硬上限2MB
                    width=w,
                    height=h,
                    format="JPEG",
                    filename=f"p1_resolution_{model.model_id}_{name}.jpg"
                )
            except Exception as e:
                print(f"   ❌ 生成{name}失败: {e}")
                continue
            
            b64_data = encoder.encode_file(img["path"])
            
            print(f"   🔄 测试 {name} ({w}x{h}, {img['actual_size_mb']:.2f}MB)...", end=" ")
            
            result = api_caller.call(
                model=model,
                method="base64",
                image_data=b64_data,
                prompt=f"这是一张{name}分辨率({w}x{h})的图片，请描述内容"
            )
            
            status = "pass" if result.success else "fail"
            icon = "✅" if result.success else "❌"
            print(f"{icon} {status.upper()}")
            
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": f"P1-分辨率-{name}",
                "method": "base64",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "resolution_name": name,
                    "width": w,
                    "height": h,
                    "actual_size_mb": img["actual_size_mb"]
                }
            })