#!/usr/bin/env python3
"""
generate_test_images.py
批量生成测试图片到 data/gen_copy/
用于后续上传图床
"""

from pathlib import Path
from utils.image_gen import ImageGenerator


def main():
    # 目标大小列表（MB）
    sizes = [ 19.5]
    
    # 使用指定输出目录
    output_dir = "data/gen_copy"
    gen = ImageGenerator(output_dir=output_dir)
    
    # 确保目录存在
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    print("=" * 50)
    print("开始生成测试图片")
    print(f"输出目录: {output_dir}")
    print("=" * 50)
    
    for size in sizes:
        # 文件名：1mb.jpg, 5mb.jpg, 10.1mb.jpg
        filename = f"{size}mb.jpg".replace(".", "_")  # 10.1 → 10_1mb.jpg，避免文件名含小数点问题
        # 如果你坚持要 10.1mb.jpg，把上面改成：filename = f"{size}mb.jpg"
        
        print(f"\n生成 {size}MB 图片 → {filename} ...", end=" ")
        
        try:
            result = gen.generate(
                target_size_mb=size,
                width=1920,
                height=1080,
                format="JPEG",
                filename=filename
            )
            print(f"✅ 完成")
            print(f"   实际大小: {result['actual_size_mb']:.2f}MB")
            print(f"   路径: {result['path']}")
        except Exception as e:
            print(f"❌ 失败: {e}")
    
    print(f"\n{'='*50}")
    print("生成完成")
    print(f"请检查 {output_dir}/ 目录下的文件")
    print("下一步：上传至图床，获取URL填入 config/image_urls.yaml")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()