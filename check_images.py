#!/usr/bin/env python3
"""
检查生成的图片是否有效
"""

from pathlib import Path
from PIL import Image

folder = Path("data/gen_copy")

print("=" * 50)
print("检查图片文件有效性")
print("=" * 50)

if not folder.exists():
    print(f"❌ 目录不存在: {folder}")
    exit(1)

files = list(folder.glob("*.jpg"))
if not files:
    print(f"❌ 目录为空: {folder}")
    exit(1)

for f in sorted(files):
    size_mb = f.stat().st_size / (1024 * 1024)
    print(f"\n{f.name}: {size_mb:.2f} MB")
    
    try:
        with Image.open(f) as img:
            print(f"  ✅ 有效图像: {img.format} {img.size} {img.mode}")
            # 尝试读取完整数据，验证文件完整性
            img.load()
            print(f"  ✅ 文件完整可读")
    except Exception as e:
        print(f"  ❌ 损坏/无法打开: {e}")

print(f"\n{'='*50}")
print("检查完成")
print(f"{'='*50}")