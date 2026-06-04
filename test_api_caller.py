#!/usr/bin/env python3
"""
test_api_caller.py
api_caller 最小验证脚本
目的：用1个模型 + 1张图 + 1次调用，确认api_caller能正常工作
"""

from config.loader import load_models
from utils.image_gen import ImageGenerator
from utils.encoder import ImageEncoder
from utils.api_caller import UnifiedAPICaller


def main():
    print("=" * 60)
    print("🔧 api_caller 最小验证")
    print("=" * 60)
    
    # 1. 加载配置（只取第一个模型）
    print("\n1. 加载模型配置...")
    models = load_models()
    if not models:
        print("❌ 没有加载到任何模型配置")
        return 1
    
    model = models[0]
    print(f"   ✅ 使用模型: {model.name}")
    print(f"   base_url: {model.base_url}")
    print(f"   api_key前20字符: {model.api_key[:20]}...")
    
    # 2. 生成测试图（1MB，快速生成）
    print("\n2. 生成测试图（1MB JPEG）...")
    gen = ImageGenerator()
    img = gen.generate(target_size_mb=1.0, filename="api_caller_test.jpg")
    print(f"   ✅ 路径: {img['path']}")
    print(f"   实际大小: {img['actual_size_mb']:.2f}MB")
    
    # 3. 编码为Base64
    print("\n3. Base64编码...")
    enc = ImageEncoder()
    data_uri = enc.encode_file(img["path"])
    print(f"   ✅ Data URI长度: {len(data_uri)} 字符")
    print(f"   前60字符: {data_uri[:60]}...")
    
    # 4. 执行API调用
    print(f"\n4. 调用API [{model.name}]...")
    caller = UnifiedAPICaller(timeout=30)
    
    result = caller.call(
        model=model,
        method="base64",
        image_data=data_uri,
        prompt="请简要描述这张图片"
    )
    
    # 5. 打印结果
    print(f"\n{'='*60}")
    print("【调用结果】")
    print(f"{'='*60}")
    print(f"成功: {result.success}")
    print(f"耗时: {result.latency_ms:.1f}ms")
    
    if result.success:
        print(f"\n✅ API调用成功！")
        print(f"响应内容前100字:")
        print(f"  {result.response_text[:100]}...")
    else:
        print(f"\n❌ API调用失败")
        print(f"错误类型: {result.error_type}")
        print(f"错误信息: {result.error_msg}")
        
        # 给出诊断建议
        print(f"\n{'='*60}")
        print("【故障排查建议】")
        if result.error_type == "auth":
            print("1. 检查 .env 中的 BEARER_TOKEN 是否正确")
            print("2. 确认 api_key 是否被重复加了 Bearer（应只加一次）")
        elif result.error_type == "timeout":
            print("1. 检查网络是否能访问 base_url")
            print("2. 尝试增加超时时间")
        elif result.error_type == "size_limit":
            print("1. 图像可能超过模型限制，尝试生成更小的图（0.5MB）")
        elif result.error_type == "unknown":
            print("1. 检查 base_url 格式是否正确")
            print("2. 尝试把 model 参数从 'default' 改为 model_id")
        print(f"{'='*60}")
    
    return 0 if result.success else 1


if __name__ == "__main__":
    exit(main())