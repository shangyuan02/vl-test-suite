"""
tests/test_p2_video_basic.py
P2: 视频基础测试 — Base64 方式

包含：
1. 视频大小边界测试（1/5/10/12/15MB）
2. 视频数量边界测试（0.5MB/个，测试1/2/3/5/10/15/20个）

超时：120 秒（视频解析比图片慢得多）
"""

import os
import pytest
from datetime import datetime
from pathlib import Path
from utils.api_caller import UnifiedAPICaller
import subprocess
import shutil


# ============================================
# P2-1: 视频大小边界测试
# ============================================

def test_p2_video_size_boundary(models_config, encoder, result_recorder):
    """
    P2-1: 视频大小边界测试（Base64 方式）
    """
    print(f"\n{'='*70}")
    print("【P2-1】视频大小边界测试 — Base64方式")
    print(f"{'='*70}")
    
    # pytest.skip("大小边界已通过，跳过")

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
        video_models = [m for m in models_config if "vl" in m.model_id.lower() or "video" in (m.notes or "").lower()]
        print(f"\n📹 自动检测视频模型: {', '.join([m.name for m in video_models])}")
    
    if not video_models:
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
            
            try:
                data_uri = encoder.encode_file(path)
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


# ============================================
# P2-2: 视频数量边界测试
# ============================================

def test_p2_video_count_boundary(models_config, encoder, result_recorder):
    """
    P2-2: 视频数量边界测试（Base64 方式）
    
    使用 0.5MB 标准视频，复制 N 次，测试模型处理多视频的能力。
    
    测试点位：1/2/3/5/10/15/20 个
    预估请求体：20个 × 0.5MB × 1.33 ≈ 13.3MB（在网关 20MB 限制内）
    """
    print(f"\n{'='*70}")
    print("【P2-2】视频数量边界测试 — Base64方式")
    print(f"{'='*70}")
    
    # pytest.skip("太耗时了，先不管")

    # 视频专用 caller
    video_caller = UnifiedAPICaller(timeout=120)
    print("⏱️ 视频测试使用 120 秒超时")
    
    # 0.5MB 标准视频文件
    base_video_path = "data/generated/video_1mb.mp4"
    
    if not Path(base_video_path).exists():
        print(f"⚠️ 找不到 0.5MB 测试视频: {base_video_path}")
        print(f"   请用 ffmpeg 生成：")
        print(f"   ffmpeg -f lavfi -i testsrc=duration=30:size=640x480:rate=30 -pix_fmt yuv420p -b:v 140k -fs 524288 -y {base_video_path}")
        pytest.skip(f"缺少 0.5MB 测试视频")
        return
    
    actual_size_mb = Path(base_video_path).stat().st_size / (1024 * 1024)
    print(f"📹 基础视频: {base_video_path} ({actual_size_mb:.2f}MB)")
    
    # 测试点位
    count_points = [1, 2, 3, 5, 10, 15, 20, 30]
    
    # 从 .env 读取模型
    video_filter = os.getenv("VL_VIDEO_MODELS")
    if video_filter:
        video_filter = video_filter.strip().strip('"').strip("'").strip()
        allowed = [name.strip().strip('"').strip("'").strip() for name in video_filter.split(",")]
        video_models = [m for m in models_config if m.name in allowed]
    else:
        video_models = [m for m in models_config if "vl" in m.model_id.lower() or "video" in (m.notes or "").lower()]
    
    if not video_models:
        pytest.skip("无支持视频的模型")
        return
    
    print(f"📹 测试模型: {', '.join([m.name for m in video_models])}")
    
    for model in video_models:
        print(f"\n【模型】{model.name} (上下文窗口: {model.context_window} tokens)")
        
        for count in count_points:
            # 复制同一个视频 N 次（编码 N 次）
            print(f"   🔄 测试 {count} 个视频(单视频{actual_size_mb:.1f}MB, 总传输{actual_size_mb * count * 1.33:.1f}MB)...", end=" ")
            
            videos_b64 = []
            for i in range(count):
                b64 = encoder.encode_file(base_video_path)
                videos_b64.append(b64)
            
            result = video_caller.call(
                model=model,
                method="base64",
                image_data=videos_b64,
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
                "test_case": f"P2-视频数量边界-{count}个",
                "method": "base64",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "video_count": count,
                    "single_video_mb": actual_size_mb,
                    "estimated_total_mb": actual_size_mb * count * 1.33,
                    "video_path": base_video_path
                }
            })


def test_p2_video_format_boundary(models_config, encoder, result_recorder):
    """
    P2-3: 视频格式兼容性测试（Base64 方式）

    使用 0.5MB 小体积母版视频，通过 ffmpeg 转码生成 MOV/AVI 格式，
    测试 VL 模型对 MP4、MOV、AVI 三种容器格式的接收与解析能力。
    """
    print(f"\n{'='*70}")
    print("【P2-3】视频格式兼容性测试 — Base64方式（0.5MB母版）")
    print(f"{'='*70}")

    # 视频专用 caller：120 秒超时
    video_caller = UnifiedAPICaller(timeout=120)
    print("⏱️ 视频测试使用 120 秒超时")

    # 检查 ffmpeg 是否可用
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        print("⚠️ 未找到 ffmpeg，无法生成测试视频格式")
        pytest.skip("缺少 ffmpeg 工具")
        return
    print(f"🎬 检测到 ffmpeg: {ffmpeg_path}")

    # ========== 定位 / 生成 0.5MB 母版 MP4 ==========
    output_dir = Path("data/generated")
    target_05 = output_dir / "video_0.5mb.mp4"
    fallback_mp4 = output_dir / "video_1mb.mp4"

    # 如果 0.5MB 文件不存在，尝试从 1MB 文件压缩生成
    if not target_05.exists():
        if fallback_mp4.exists():
            print(f"📹 未找到 {target_05}，尝试从 {fallback_mp4} 自动生成 0.5MB 版本...")
            try:
                subprocess.run(
                    [
                        ffmpeg_path, "-y", "-i", str(fallback_mp4),
                        "-b:v", "120k", "-fs", "524288",  # 限制码率 + 文件大小 512KB
                        "-pix_fmt", "yuv420p",
                        str(target_05)
                    ],
                    capture_output=True, text=True, check=True, timeout=60
                )
                print(f"   ✅ 自动生成成功: {target_05}")
            except subprocess.CalledProcessError as e:
                print(f"   ❌ 自动生成失败: {e.stderr[:200]}")
                pytest.skip("无法生成 0.5MB 测试母版")
                return
        else:
            print(f"⚠️ 找不到基础 MP4 文件: {fallback_mp4}")
            print(f"   请用 ffmpeg 手动生成：")
            print(f"   ffmpeg -f lavfi -i testsrc=duration=30:size=640x480:rate=30 -pix_fmt yuv420p -b:v 140k -fs 524288 -y {target_05}")
            pytest.skip(f"缺少基础 MP4 文件")
            return

    base_path = target_05
    actual_base_mb = base_path.stat().st_size / (1024 * 1024)
    print(f"📹 母版视频: {base_path} ({actual_base_mb:.2f}MB)")

    # 定义三种格式配置
    formats = [
        {
            "name": "MP4",
            "path": str(base_path),
            "convert": False,
        },
        {
            "name": "MOV",
            "path": str(output_dir / f"{base_path.stem}_format.mov"),
            "convert": True,
            "cmd": [
                ffmpeg_path, "-y", "-i", str(base_path),
                "-c", "copy", "-f", "mov"
            ],
        },
        {
            "name": "AVI",
            "path": str(output_dir / f"{base_path.stem}_format.avi"),
            "convert": True,
            "cmd": [
                ffmpeg_path, "-y", "-i", str(base_path),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-f", "avi"
            ],
        },
    ]

    # 生成缺失的格式文件（MOV / AVI）
    for fmt in formats:
        if fmt["convert"] and not Path(fmt["path"]).exists():
            print(f"   🔄 生成 {fmt['name']}: {fmt['path']}")
            cmd = fmt["cmd"] + [fmt["path"]]
            try:
                subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=60)
                print(f"   ✅ {fmt['name']} 生成成功")
            except subprocess.CalledProcessError as e:
                print(f"   ❌ {fmt['name']} 生成失败: {e.stderr[:200]}")
                fmt["skip"] = True
            except subprocess.TimeoutExpired:
                print(f"   ⏱️ {fmt['name']} 生成超时")
                fmt["skip"] = True
        elif fmt["convert"] and Path(fmt["path"]).exists():
            print(f"   ✅ {fmt['name']} 文件已存在: {fmt['path']}")

    # 从 .env 读取视频测试模型列表（同 P2-1/P2-2 逻辑）
    video_filter = os.getenv("VL_VIDEO_MODELS")
    if video_filter:
        video_filter = video_filter.strip().strip('"').strip("'").strip()
        allowed = [name.strip().strip('"').strip("'").strip() for name in video_filter.split(",")]
        video_models = [m for m in models_config if m.name in allowed]
        print(f"\n📹 从 .env 读取视频测试模型: {allowed}")
    else:
        video_models = [m for m in models_config if "vl" in m.model_id.lower() or "video" in (m.notes or "").lower()]
        print(f"\n📹 自动检测视频模型: {', '.join([m.name for m in video_models])}")

    if not video_models:
        pytest.skip("无支持视频的模型")
        return

    print(f"   实际测试: {', '.join([m.name for m in video_models])}")

    # 逐模型、逐格式执行测试
    for model in video_models:
        print(f"\n【模型】{model.name}")

        for fmt in formats:
            if fmt.get("skip"):
                print(f"   ⏭️ 跳过 {fmt['name']}（文件生成失败）")
                continue

            path = fmt["path"]
            actual_size_mb = Path(path).stat().st_size / (1024 * 1024)
            transfer_size_mb = encoder.calculate_transfer_size(actual_size_mb)

            print(f"\n   🔄 测试 {fmt['name']} 格式 ({actual_size_mb:.2f}MB, 传输~{transfer_size_mb:.2f}MB)...", end=" ")

            try:
                data_uri = encoder.encode_file(path)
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
                "test_case": f"P2-视频格式兼容-{fmt['name']}",
                "method": "base64",
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "format": fmt["name"],
                    "actual_size_mb": actual_size_mb,
                    "transfer_size_mb": transfer_size_mb,
                    "video_path": path,
                    "source_mp4": str(base_path),
                }
            })
