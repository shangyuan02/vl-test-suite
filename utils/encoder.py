"""
编码工具：Base64转换 + 膨胀率计算
核心问题：Base64编码会使数据膨胀约 4/3 倍（每3字节→4字符）
"""

import base64
import os


def encode_image_base64(image_path: str) -> str:
    """
    将图片文件转为Base64字符串。
    
    Returns:
        纯Base64字符串（不含 data:image/xxx;base64, 前缀）
    """
    with open(image_path, "rb") as f:
        raw_bytes = f.read()
    return base64.b64encode(raw_bytes).decode('utf-8')


def calculate_base64_size(base64_str: str) -> int:
    """
    计算Base64字符串的字节大小。
    
    注意：这是字符串在UTF-8编码下的字节数，不是原始数据大小。
    传输时这个值决定了请求体大小。
    """
    return len(base64_str.encode('utf-8'))


def calculate_expansion_ratio(original_bytes: int, base64_bytes: int) -> float:
    """
    计算Base64膨胀率。
    
    理论值：4/3 ≈ 1.333
    实际值可能略高（因为字符串编码开销）
    """
    if original_bytes == 0:
        return 0.0
    return base64_bytes / original_bytes


def build_data_uri(base64_str: str, mime_type: str = "image/jpeg") -> str:
    """
    构建完整的Data URI，用于OpenAI SDK的image_url字段。
    
    格式：data:image/jpeg;base64,/9j/4AAQ...
    """
    return f"data:{mime_type};base64,{base64_str}"


def get_file_size_mb(filepath: str) -> float:
    """获取文件大小（MB）"""
    return os.path.getsize(filepath) / 1024 / 1024


def analyze_encoding_impact(image_path: str) -> dict:
    """
    分析一张图片的Base64编码影响。
    
    Returns:
        {
            "original_mb": 原始文件大小,
            "base64_mb": Base64字符串大小,
            "expansion_ratio": 膨胀率,
            "data_uri_mb": 完整Data URI大小,
            "overhead_mb": 协议头开销
        }
    """
    original_bytes = os.path.getsize(image_path)
    b64_str = encode_image_base64(image_path)
    b64_bytes = calculate_base64_size(b64_str)
    data_uri = build_data_uri(b64_str)
    data_uri_bytes = len(data_uri.encode('utf-8'))
    
    return {
        "original_mb": round(original_bytes / 1024 / 1024, 2),
        "base64_mb": round(b64_bytes / 1024 / 1024, 2),
        "expansion_ratio": round(calculate_expansion_ratio(original_bytes, b64_bytes), 3),
        "data_uri_mb": round(data_uri_bytes / 1024 / 1024, 2),
        "overhead_mb": round((data_uri_bytes - b64_bytes) / 1024 / 1024, 4)
    }


# ===== 测试入口 =====
if __name__ == "__main__":
    from image_gen import generate_image
    
    print("=" * 60)
    print("Base64编码膨胀分析")
    print("=" * 60)
    
    for target_mb in [1, 5, 10, 15, 20]:
        path = generate_image(target_size_mb=target_mb, fmt="JPEG")
        analysis = analyze_encoding_impact(path)
        
        print(f"\n目标: {target_mb}MB")
        print(f"  原始文件: {analysis['original_mb']}MB")
        print(f"  Base64后: {analysis['base64_mb']}MB")
        print(f"  膨胀率: {analysis['expansion_ratio']}x")
        print(f"  Data URI: {analysis['data_uri_mb']}MB")
        print(f"  协议头开销: {analysis['overhead_mb']}MB")