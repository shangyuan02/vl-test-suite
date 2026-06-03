"""
图像生成工具：精确控制文件大小、分辨率、格式
核心算法：通过调整JPEG质量 + 填充随机噪点，实现目标大小的精确控制
"""

import os
import io
import random
from PIL import Image
from typing import Tuple, Optional
import numpy as np


def generate_image(
    target_size_mb: float,
    width: int = 1920,
    height: int = 1080,
    fmt: str = "JPEG",
    output_dir: str = "data/generated"
) -> str:
    """
    生成指定文件大小的图片。
    
    原理：
    1. 创建随机噪点图像（避免纯色被过度压缩）
    2. 通过二分查找调整JPEG质量参数，逼近目标大小
    3. 若质量参数边界内无法命中，通过调整分辨率微调
    
    Args:
        target_size_mb: 目标文件大小（MB）
        width: 图像宽度
        height: 图像高度
        fmt: 图像格式（JPEG/PNG/WEBP/BMP/GIF/HEIC/TIFF）
        output_dir: 输出目录
    
    Returns:
        生成的图片文件路径
    """
    target_bytes = int(target_size_mb * 1024 * 1024)
    os.makedirs(output_dir, exist_ok=True)
    
    # 生成随机噪点图像（高熵内容，压缩率稳定）
    np.random.seed(42)  # 固定种子保证可复现
    noise = np.random.randint(0, 256, (height, width, 3), dtype=np.uint8)
    img = Image.fromarray(noise, mode='RGB')
    
    # 不同格式的生成策略
    if fmt.upper() in ["JPEG", "JPG"]:
        return _generate_jpeg(img, target_bytes, width, height, fmt, output_dir)
    elif fmt.upper() == "PNG":
        return _generate_png(img, target_bytes, width, height, output_dir)
    elif fmt.upper() == "WEBP":
        return _generate_webp(img, target_bytes, width, height, output_dir)
    elif fmt.upper() == "BMP":
        return _generate_bmp(img, width, height, output_dir)
    elif fmt.upper() == "GIF":
        return _generate_gif(img, target_bytes, width, height, output_dir)
    elif fmt.upper() in ["HEIC", "HEIF"]:
        return _generate_heic(img, target_bytes, width, height, output_dir)
    elif fmt.upper() == "TIFF":
        return _generate_tiff(img, target_bytes, width, height, output_dir)
    else:
        raise ValueError(f"不支持的格式: {fmt}")


def _generate_jpeg(img: Image.Image, target_bytes: int, width: int, height: int, 
                   fmt: str, output_dir: str) -> str:
    """JPEG格式：通过质量参数二分查找控制大小"""
    
    # JPEG质量范围 1-95（100在某些库中不稳定）
    low, high = 1, 95
    best_buffer = None
    best_diff = float('inf')
    best_quality = 75
    
    # 二分查找最优质量
    while low <= high:
        mid = (low + high) // 2
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=mid, optimize=True)
        size = buf.tell()
        diff = abs(size - target_bytes)
        
        if diff < best_diff:
            best_diff = diff
            best_buffer = buf
            best_quality = mid
        
        # 5%误差内认为命中
        if diff <= target_bytes * 0.05:
            break
        
        if size < target_bytes:
            low = mid + 1
        else:
            high = mid - 1
    
    # 如果质量参数无法达到目标（通常是因为目标太大或太小），调整分辨率
    final_buffer = best_buffer
    final_size = final_buffer.tell() if final_buffer else 0
    final_width, final_height = width, height
    
    # 目标远大于当前：需要增大分辨率
    if final_size < target_bytes * 0.95:
        scale = (target_bytes / final_size) ** 0.5 if final_size > 0 else 2.0
        final_width = int(width * scale)
        final_height = int(height * scale)
        np.random.seed(42)
        noise = np.random.randint(0, 256, (final_height, final_width, 3), dtype=np.uint8)
        img = Image.fromarray(noise, mode='RGB')
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=95, optimize=True)
        final_buffer = buf
    
    # 目标远小于当前：需要减小分辨率
    elif final_size > target_bytes * 1.05:
        scale = (target_bytes / final_size) ** 0.5
        final_width = max(1, int(width * scale))
        final_height = max(1, int(height * scale))
        np.random.seed(42)
        noise = np.random.randint(0, 256, (final_height, final_width, 3), dtype=np.uint8)
        img = Image.fromarray(noise, mode='RGB')
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=1, optimize=True)
        final_buffer = buf
    
    # 保存文件
    actual_mb = final_buffer.tell() / 1024 / 1024
    filename = f"img_{target_bytes // 1024 // 1024}mb_{final_width}x{final_height}_{fmt.lower()}.jpg"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "wb") as f:
        f.write(final_buffer.getvalue())
    
    print(f"[image_gen] 生成 {filename}: 目标 {target_size_mb}MB, 实际 {actual_mb:.2f}MB")
    return filepath


def _generate_png(img: Image.Image, target_bytes: int, width: int, height: int, output_dir: str) -> str:
    """PNG格式：PNG是无损压缩，大小主要由分辨率决定，控制精度较低"""
    # PNG大小 ≈ 宽度 × 高度 × 3（RGB）× 压缩率(通常0.3-0.7)
    # 先尝试原始分辨率
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    actual_size = buf.tell()
    
    # 调整分辨率以逼近目标
    if actual_size < target_bytes * 0.9 or actual_size > target_bytes * 1.1:
        scale = (target_bytes / actual_size) ** 0.5 if actual_size > 0 else 1.0
        new_w = max(1, int(width * scale))
        new_h = max(1, int(height * scale))
        np.random.seed(42)
        noise = np.random.randint(0, 256, (new_h, new_w, 3), dtype=np.uint8)
        img = Image.fromarray(noise, mode='RGB')
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
    
    actual_mb = buf.tell() / 1024 / 1024
    filename = f"img_{target_bytes // 1024 // 1024}mb_{img.width}x{img.height}.png"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "wb") as f:
        f.write(buf.getvalue())
    
    print(f"[image_gen] 生成 {filename}: 目标 {target_bytes/1024/1024:.1f}MB, 实际 {actual_mb:.2f}MB")
    return filepath


def _generate_webp(img: Image.Image, target_bytes: int, width: int, height: int,
                   output_dir: str) -> str:
    """WEBP格式：支持有损/无损，通过质量参数控制"""
    # 类似JPEG策略，使用quality参数
    low, high = 1, 100
    best_buffer = None
    best_diff = float('inf')
    
    while low <= high:
        mid = (low + high) // 2
        buf = io.BytesIO()
        img.save(buf, format="WEBP", quality=mid, method=6)
        size = buf.tell()
        diff = abs(size - target_bytes)
        
        if diff < best_diff:
            best_diff = diff
            best_buffer = buf
        
        if diff <= target_bytes * 0.05:
            break
        
        if size < target_bytes:
            low = mid + 1
        else:
            high = mid - 1
    
    actual_mb = best_buffer.tell() / 1024 / 1024
    filename = f"img_{target_bytes // 1024 // 1024}mb_{width}x{height}.webp"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "wb") as f:
        f.write(best_buffer.getvalue())
    
    return filepath


def _generate_bmp(img: Image.Image, width: int, height: int, output_dir: str) -> str:
    """BMP格式：无压缩，大小固定 = 宽度 × 高度 × 3 + 文件头"""
    # BMP大小完全由分辨率决定，无法精确控制到MB级别
    buf = io.BytesIO()
    img.save(buf, format="BMP")
    
    filename = f"img_{buf.tell() // 1024 // 1024}mb_{width}x{height}.bmp"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "wb") as f:
        f.write(buf.getvalue())
    
    return filepath


def _generate_gif(img: Image.Image, target_bytes: int, width: int, height: int,
                  output_dir: str) -> str:
    """GIF格式：256色，通过帧数和颜色数控制"""
    # 简化为单帧GIF
    buf = io.BytesIO()
    img = img.convert("P", palette=Image.ADAPTIVE, colors=256)
    img.save(buf, format="GIF", optimize=True)
    
    filename = f"img_{buf.tell() // 1024 // 1024}mb_{width}x{height}.gif"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "wb") as f:
        f.write(buf.getvalue())
    
    return filepath


def _generate_heic(img: Image.Image, target_bytes: int, width: int, height: int,output_dir: str) -> str:
    """HEIC格式:需要pillow-heif插件"""
    try:
        from pillow_heif import register_heif_opener
        register_heif_opener()
    except ImportError:
        raise ImportError("请安装 pillow-heif: pip install pillow-heif")
    
    # HEIC通过quality控制
    buf = io.BytesIO()
    img.save(buf, format="HEIF", quality=75)
    
    filename = f"img_{buf.tell() // 1024 // 1024}mb_{width}x{height}.heic"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "wb") as f:
        f.write(buf.getvalue())
    
    return filepath


def _generate_tiff(img: Image.Image, target_bytes: int, width: int, height: int,
                   output_dir: str) -> str:
    """TIFF格式：支持多种压缩"""
    buf = io.BytesIO()
    img.save(buf, format="TIFF", compression="jpeg")
    
    filename = f"img_{buf.tell() // 1024 // 1024}mb_{width}x{height}.tiff"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "wb") as f:
        f.write(buf.getvalue())
    
    return filepath


def generate_image_by_resolution(width: int, height: int, fmt: str = "JPEG",
                                  output_dir: str = "data/generated") -> str:
    """
    生成指定分辨率的图片（用于分辨率边界测试）。
    不控制精确大小，只保证分辨率准确。
    """
    os.makedirs(output_dir, exist_ok=True)
    
    np.random.seed(42)
    noise = np.random.randint(0, 256, (height, width, 3), dtype=np.uint8)
    img = Image.fromarray(noise, mode='RGB')
    
    ext = fmt.lower().replace("jpeg", "jpg")
    filename = f"res_{width}x{height}.{ext}"
    filepath = os.path.join(output_dir, filename)
    
    if fmt.upper() in ["JPEG", "JPG"]:
        img.save(filepath, format="JPEG", quality=85, optimize=True)
    elif fmt.upper() == "PNG":
        img.save(filepath, format="PNG", optimize=True)
    else:
        img.save(filepath, format=fmt.upper())
    
    actual_size = os.path.getsize(filepath) / 1024 / 1024
    print(f"[image_gen] 生成 {filename}: {width}x{height}, 实际 {actual_size:.2f}MB")
    return filepath


def get_image_info(filepath: str) -> dict:
    """获取图片的元信息"""
    from PIL import Image
    size_bytes = os.path.getsize(filepath)
    
    with Image.open(filepath) as img:
        return {
            "path": filepath,
            "size_mb": round(size_bytes / 1024 / 1024, 2),
            "size_bytes": size_bytes,
            "width": img.width,
            "height": img.height,
            "format": img.format,
            "mode": img.mode
        }


# ===== 测试入口 =====
if __name__ == "__main__":
    # 快速验证
    print("=" * 50)
    print("测试图像生成器")
    print("=" * 50)
    
    test_cases = [0.5, 1.0, 5.0, 9.5, 10.0, 10.1, 15.0, 20.0]
    
    for mb in test_cases:
        path = generate_image(target_size_mb=mb, fmt="JPEG")
        info = get_image_info(path)
        print(f"  目标: {mb}MB | 实际: {info['size_mb']}MB | 分辨率: {info['width']}x{info['height']}")
    
    print("\n分辨率测试:")
    for w, h in [(224, 224), (1920, 1080), (3840, 2160), (7680, 4320)]:
        path = generate_image_by_resolution(w, h, "JPEG")
        info = get_image_info(path)
        print(f"  {w}x{h}: {info['size_mb']}MB")