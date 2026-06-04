#!/usr/bin/env python3
"""
vl-plus 单独诊断脚本
测试不同大小、不同提示词，定位失败原因
"""

from config.loader import load_models
from utils.image_gen import ImageGenerator
from utils.encoder import ImageEncoder
from utils.api_caller import UnifiedAPICaller


def main():
    # 加载模型
    models = load_models()
    vl = [m for m in models if "vl-plus" in m.name]
    if not vl:
        print("❌ 找不到 vl-plus 模型")
        return 1
    model = vl[0]
    
    print(f"诊断模型: {model.name}")
    print(f"model_id: {model.model_id}")
    print(f"base_url: {model.base_url}")
    print(f"size_limit: {model.size_limit_mb}")
    print("=" * 60)
    
    gen = ImageGenerator()
    enc = ImageEncoder()
    caller = UnifiedAPICaller(timeout=30)
    
    # 测试不同大小
    test_sizes = [0.5, 1.0, 2.0, 3.0]
    
    for size in test_sizes:
        print(f"\n--- 测试 {size}MB JPEG ---")
        try:
            img = gen.generate(
                target_size_mb=size,
                filename=f"vl_debug_{size}mb.jpg"
            )
            print(f"图像生成: {img['actual_size_mb']:.2f}MB")
            
            data = enc.encode_file(img["path"])
            print(f"Base64编码: {len(data)} 字符")
            
            result = caller.call(
                model=model,
                method="base64",
                image_data=data,
                prompt="请描述这张图片"
            )
            
            print(f"成功: {result.success}")
            print(f"耗时: {result.latency_ms:.1f}ms")
            print(f"错误类型: {result.error_type}")
            print(f"错误信息: {result.error_msg}")
            if result.success:
                print(f"响应: {result.response_text[:80]}...")
                
        except Exception as e:
            print(f"异常: {type(e).__name__}: {e}")
    
    # 对比：测试 vl-235b（已知通过的模型）
    print(f"\n{'='*60}")
    print("对比测试：qwen3-vl-235b（已知通过）")
    vl235b = [m for m in models if "235b" in m.name]
    if vl235b:
        model235b = vl235b[0]
        img = gen.generate(target_size_mb=1.0, filename="vl235b_debug.jpg")
        data = enc.encode_file(img["path"])
        result = caller.call(model=model235b, method="base64", image_data=data, prompt="描述")
        
        # 修复：安全打印 error_msg
        err_msg = result.error_msg or "无"
        print(f"235b 结果: {'✅通过' if result.success else '❌失败'} | {result.error_type} | {err_msg[:100]}")
    return 0


if __name__ == "__main__":
    exit(main())