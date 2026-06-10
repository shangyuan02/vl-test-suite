#!/usr/bin/env python3
"""
generate_videos.py
精确生成指定大小的测试视频（使用 -fs 硬限制）
"""

import os
import subprocess
from pathlib import Path


def find_ffmpeg() -> str:

    return r"D:\ProgramFiles\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"


def generate_video(target_mb: float, duration: int = 30, resolution: str = "1920x1080"):
    """
    生成目标大小的 MP4 视频
    核心策略：使用 -fs（file size limit）硬限制，配合高码率确保快速填满
    """
    output_dir = Path("data/generated")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    filename = f"video_{target_mb}mb.mp4"
    output_path = output_dir / filename
    
    target_bytes = int(target_mb * 1024 * 1024)
    
    print(f"\n生成 {target_mb}MB 视频...")
    print(f"  目标大小: {target_mb}MB ({target_bytes:,} bytes)")
    print(f"  分辨率: {resolution}")
    print(f"  输出路径: {output_path}")
    
    ffmpeg_path = find_ffmpeg()
    
    # 关键修改：使用 -fs 硬限制文件大小
    # 给 3 倍时长上限，确保 -fs 在时长耗尽前触发
    max_duration = duration * 3
    
    cmd = [
        ffmpeg_path,
        "-f", "lavfi",
        "-i", f"testsrc=duration={max_duration}:size={resolution}:rate=30",
        "-pix_fmt", "yuv420p",
        "-c:v", "libx264",
        "-preset", "fast",
        "-b:v", "100M",  # 极高码率，确保快速填满目标大小
        "-fs", str(target_bytes),  # ← 核心：达到目标字节数时停止
        "-y",
        str(output_path)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"  ❌ ffmpeg 失败: {result.stderr[:300]}")
        return False
    
    # 验证实际大小
    actual_bytes = output_path.stat().st_size
    actual_mb = actual_bytes / (1024 * 1024)
    diff_pct = abs(actual_mb - target_mb) / target_mb * 100 if target_mb > 0 else 0
    
    print(f"  ✅ 完成")
    print(f"  实际大小: {actual_mb:.2f}MB ({actual_bytes:,} bytes)")
    print(f"  误差: {diff_pct:.1f}%")
    
    # 验证文件格式有效性
    probe_cmd = [ffmpeg_path, "-v", "error", "-i", str(output_path), "-f", "null", "-"]
    probe = subprocess.run(probe_cmd, capture_output=True, text=True)
    if probe.returncode == 0:
        print(f"  ✅ 文件格式有效")
    else:
        print(f"  ⚠️ 文件可能损坏: {probe.stderr[:100]}")
    
    return True


def main():
    targets = [1, 5, 10, 12, 15]
    
    print("=" * 50)
    print("批量生成测试视频（-fs 硬限制版）")
    print("=" * 50)
    
    for t in targets:
        generate_video(t)
    
    print(f"\n{'='*50}")
    print("生成完成")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()