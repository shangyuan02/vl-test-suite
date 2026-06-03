"""
图像大小边界测试：验证文档声明的大小限制与实际API行为是否一致

核心发现点：
1. URL方式 vs Base64方式的差异（Qwen支持20MB URL但Base64仅10MB）
2. Base64编码膨胀：10MB图片 → 13.3MB Base64字符串
3. Kimi不支持URL，必须用Base64，但请求体限制100MB
4. Doubao请求体仅64MB，多图时容易触发
"""

import pytest
import time
from utils.image_gen import generate_image, get_image_info
from utils.encoder import encode_image_base64, build_data_uri, calculate_base64_size, get_file_size_mb


# ===== 测试矩阵：围绕文档限制的关键边界值 =====
# 设计思路：在每个限制点附近测试 0.5x, 0.9x, 1.0x, 1.01x, 1.5x, 2.0x
SIZE_TEST_MATRIX = [
    # (目标大小MB, 测试描述, 相对于哪个限制)
    (0.5,  "远低于限制", "baseline"),
    (5.0,  "中等大小", "baseline"),
    (9.0,  "接近限制（90%）", "10MB_limit"),
    (9.5,  "接近限制（95%）", "10MB_limit"),
    (10.0, "刚好达到文档限制", "10MB_limit"),      # 关键：Qwen Base64/Doubao URL限制
    (10.1, "略微超过限制（101%）", "10MB_limit"),    # 关键：验证边界是否严格
    (15.0, "明显超过限制", "10MB_limit"),
    (19.0, "接近URL限制（95%）", "20MB_limit"),      # Qwen URL特有
    (20.0, "刚好达到URL限制", "20MB_limit"),         # Qwen URL特有
    (20.1, "略微超过URL限制", "20MB_limit"),         # Qwen URL特有
    (25.0, "远超所有限制", "all_limits"),
]


class TestImageSizeBoundary:
    """
    图像大小边界测试类
    每个测试方法对应一种输入方式（URL/Base64）
    """
    
    # ===== URL方式测试 =====
    @pytest.mark.parametrize("target_mb,desc,limit_ref", SIZE_TEST_MATRIX)
    def test_image_size_url(self, model_caller, model_config, documented_limits, 
                            target_mb, desc, limit_ref, request):
        """
        测试URL方式的大小边界。
        注意：Kimi不支持URL方式，会自动跳过。
        """
        # 检查模型是否支持URL
        if "url" not in model_config.get("input_methods", []):
            pytest.skip(f"{model_config['name']} 不支持URL方式")
        
        # 生成测试图片
        img_path = generate_image(target_size_mb=target_mb, fmt="JPEG")
        img_info = get_image_info(img_path)
        
        # 获取URL（需要你自己实现上传逻辑）
        # 临时方案：使用本地文件路径的file://协议（部分SDK支持）
        # 生产方案：上传到OSS获取临时URL
        image_url = self._get_image_url(img_path)
        
        # 执行调用
        result = model_caller.call_with_url(
            image_url=image_url,
            prompt="请简要描述这张图片的内容，如果无法看到请说明原因。"
        )
        
        # 构建结果记录
        test_result = {
            "dimension": "image_size",
            "method": "url",
            "target_mb": target_mb,
            "actual_mb": img_info["size_mb"],
            "width": img_info["width"],
            "height": img_info["height"],
            "format": img_info["format"],
            "documented_limit_mb": documented_limits.get("image", {}).get("url_max_size", 0) / 1024 / 1024,
            "expected": "success" if target_mb <= 20 else "fail",  # 简化预期
            "actual": "success" if result.success else "fail",
            "error_type": result.error_type,
            "error_message": result.error_message,
            "latency_ms": result.latency_ms,
            "content_preview": result.content[:100] if result.content else None
        }
        
        # 记录到pytest（供conftest自动写入JSONL）
        request.node.user_properties.append(("test_result", test_result))
        
        # 断言策略：不硬失败，而是标记意外结果供人工复核
        if target_mb <= 20 and not result.success:
            # 文档说应该成功但实际失败 → 重要发现
            pytest.fail(f"意外失败：{target_mb}MB 在文档限制内但API拒绝，错误：{result.error_message}")
        
        elif target_mb > 20 and result.success:
            # 文档说应该失败但实际成功 → 真实边界高于文档
            pytest.xfail(f"意外通过：{target_mb}MB 超过文档限制但API接受，真实边界可能更高")
    
    # ===== Base64方式测试 =====
    @pytest.mark.parametrize("target_mb,desc,limit_ref", SIZE_TEST_MATRIX)
    def test_image_size_base64(self, model_caller, model_config, documented_limits,
                               target_mb, desc, limit_ref, request):
        """
        测试Base64方式的大小边界。
        所有模型都支持Base64，这是核心测试路径。
        """
        # 生成测试图片
        img_path = generate_image(target_size_mb=target_mb, fmt="JPEG")
        img_info = get_image_info(img_path)
        
        # Base64编码
        b64_str = encode_image_base64(img_path)
        b64_size_bytes = calculate_base64_size(b64_str)
        b64_size_mb = b64_size_bytes / 1024 / 1024
        
        # 构建Data URI（OpenAI SDK需要的格式）
        data_uri = build_data_uri(b64_str, mime_type=f"image/{img_info['format'].lower()}")
        data_uri_size_mb = len(data_uri.encode('utf-8')) / 1024 / 1024
        
        # 膨胀率
        expansion = b64_size_mb / img_info["size_mb"] if img_info["size_mb"] > 0 else 0
        
        # 执行调用
        result = model_caller.call_with_base64(
            base64_data_uri=data_uri,
            prompt="请简要描述这张图片的内容，如果无法看到请说明原因。"
        )
        
        # 获取文档限制
        doc_limit = documented_limits.get("image", {})
        base64_limit = doc_limit.get("base64_max_size", 0) / 1024 / 1024
        body_limit = doc_limit.get("base64_request_body_max", 0) / 1024 / 1024
        
        # 构建结果记录
        test_result = {
            "dimension": "image_size",
            "method": "base64",
            "target_mb": target_mb,
            "actual_file_mb": img_info["size_mb"],
            "base64_mb": round(b64_size_mb, 2),
            "data_uri_mb": round(data_uri_size_mb, 2),
            "expansion_ratio": round(expansion, 3),
            "documented_base64_limit_mb": round(base64_limit, 1),
            "documented_body_limit_mb": round(body_limit, 1),
            "actual": "success" if result.success else "fail",
            "error_type": result.error_type,
            "error_message": result.error_message,
            "latency_ms": result.latency_ms,
            "content_preview": result.content[:100] if result.content else None
        }
        
        request.node.user_properties.append(("test_result", test_result))
        
        # 关键发现判定
        if target_mb <= 10 and not result.success:
            pytest.fail(f"意外失败：{target_mb}MB(Base64后{b64_size_mb:.1f}MB)在文档限制内但API拒绝")
        
        elif target_mb > 10 and target_mb <= 15 and result.success:
            # 超过文档限制但仍成功 → 真实边界高于文档
            pytest.xfail(f"发现：{target_mb}MB(Base64后{b64_size_mb:.1f}MB)超过文档10MB限制但仍成功")
    
    # ===== 辅助方法 =====
    def _get_image_url(self, local_path: str) -> str:
        """
        获取图片的URL。
        
        实现方案（按优先级）：
        1. 上传到临时OSS获取预签名URL（推荐）
        2. 使用内网文件服务器
        3. 使用file://协议（部分SDK支持本地文件）
        4. 使用data URI（退化到Base64模式）
        
        当前使用方案3作为占位，你需要替换为实际方案
        """
        # TODO: 替换为你的实际上传逻辑
        # 临时方案：file协议（仅部分环境可用）
        abs_path = os.path.abspath(local_path)
        return f"file://{abs_path}"
        
        # 示例：阿里云OSS预签名URL
        # import oss2
        # auth = oss2.Auth('access_key', 'secret_key')
        # bucket = oss2.Bucket(auth, 'oss-cn-beijing.aliyuncs.com', 'your-bucket')
        # bucket.put_object_from_file('temp/test.jpg', local_path)
        # return bucket.sign_url('GET', 'temp/test.jpg', 3600)


# ===== 批量运行入口 =====
if __name__ == "__main__":
    """
    直接运行此文件进行快速测试（不依赖pytest）
    """
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    
    from utils.image_gen import generate_image
    from utils.encoder import encode_image_base64, build_data_uri, calculate_base64_size
    
    print("=" * 70)
    print("图像大小边界测试 - 快速验证")
    print("=" * 70)
    
    # 测试Base64膨胀
    print("\n【1】Base64编码膨胀验证")
    for mb in [1, 5, 10]:
        path = generate_image(target_size_mb=mb, fmt="JPEG")
        b64 = encode_image_base64(path)
        b64_mb = calculate_base64_size(b64) / 1024 / 1024
        file_mb = os.path.getsize(path) / 1024 / 1024
        print(f"  {mb}MB文件 → Base64后 {b64_mb:.2f}MB (膨胀率 {b64_mb/file_mb:.3f}x)")
    
    print("\n【2】测试用例矩阵预览")
    for target, desc, limit in SIZE_TEST_MATRIX:
        print(f"  {target:5.1f}MB | {desc:20s} | 参考限制: {limit}")
    
    print("\n运行完整测试请执行: pytest tests/test_image_size.py -v --model-id=qwen3-6-plus")