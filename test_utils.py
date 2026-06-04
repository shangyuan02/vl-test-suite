#!/usr/bin/env python3
"""
test_utils.py
模块3验证脚本
"""

from utils.image_gen import ImageGenerator
from utils.encoder import ImageEncoder
from utils.video_gen import VideoGenerator


def test_image_gen():
    print("\n" + "="*60)
    print("🖼️ 测试图像生成")
    print("="*60)
    
    gen = ImageGenerator()
    
    # 测试1：生成1MB图像
    print("\n1. 生成 1MB JPEG...")
    r1 = gen.generate(target_size_mb=1.0, filename="test_1mb.jpg")
    print(f"   ✅ 路径: {r1['path']}")
    print(f"   实际大小: {r1['actual_size_mb']:.2f}MB")
    
    # 测试2：生成5MB图像
    print("\n2. 生成 5MB JPEG...")
    r2 = gen.generate(target_size_mb=5.0, filename="test_5mb.jpg")
    print(f"   ✅ 路径: {r2['path']}")
    print(f"   实际大小: {r2['actual_size_mb']:.2f}MB")
    
    # 测试3：生成PNG
    print("\n3. 生成 2MB PNG...")
    r3 = gen.generate(target_size_mb=2.0, format="PNG", filename="test_2mb.png")
    print(f"   ✅ 路径: {r3['path']}")
    print(f"   实际大小: {r3['actual_size_mb']:.2f}MB")
    
    return r1, r2, r3


def test_encoder(images):
    print("\n" + "="*60)
    print("🔤 测试编码器")
    print("="*60)
    
    enc = ImageEncoder()
    
    for img in images:
        path = img['path']
        print(f"\n编码: {path}")
        
        # Base64
        b64 = enc.to_base64(path)
        print(f"   Base64长度: {len(b64)} 字符")
        
        # Data URI
        uri = enc.encode_file(path)
        print(f"   Data URI前50字符: {uri[:50]}...")
        
        # 传输大小估算
        transfer = enc.calculate_transfer_size(img['actual_size_mb'])
        print(f"   文件大小: {img['actual_size_mb']:.2f}MB → 传输大小: {transfer:.2f}MB")


def test_video_gen():
    print("\n" + "="*60)
    print("🎬 测试视频生成")
    print("="*60)
    
    try:
        gen = VideoGenerator()
        
        print("\n1. 生成 5MB MP4 (30秒)...")
        path = gen.generate(duration=30, target_size_mb=5.0, filename="test_5mb.mp4")
        print(f"   ✅ 路径: {path}")
        
        print("\n2. 生成多格式视频...")
        paths = gen.generate_formats(duration=10, target_size_mb=2.0)
        for fmt, p in paths.items():
            print(f"   ✅ {fmt}: {p}")
            
    except RuntimeError as e:
        print(f"   ⚠️ 跳过: {e}")


def main():
    print("🔧 模块3验证：工具模块测试")
    
    # 测试图像生成
    images = test_image_gen()
    
    # 测试编码
    test_encoder(images)
    
    # 测试视频
    test_video_gen()
    
    print("\n" + "="*60)
    print("🎉 模块3验证完成！")
    print("="*60)
    return 0


if __name__ == "__main__":
    exit(main())