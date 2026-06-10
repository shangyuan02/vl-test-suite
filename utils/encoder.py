"""
utils/encoder.py
编码工具：Base64、膨胀率计算、Data URI构建
"""

import base64
from pathlib import Path


class ImageEncoder:
    """
    图像编码器
    职责：把图像文件转换为API可接受的格式
    """
    
    def __init__(self):
        # Base64 膨胀率：每3字节二进制 → 4字节文本，所以是 4/3 ≈ 1.333
        self.expansion_rate = 4 / 3
    
    def to_base64(self, image_path: str) -> str:
        """
        图像文件 → Base64字符串
        返回纯Base64字符串（不含 data:image 前缀）
        """
        with open(image_path, "rb") as f:
            binary_data = f.read()
            return base64.b64encode(binary_data).decode("utf-8")
    
    def to_data_uri(self, base64_str: str, mime_type: str = "image/jpeg") -> str:
        """
        Base64字符串 → Data URI（API请求用的完整格式）
        格式：data:image/jpeg;base64,xxxxxx
        """
        return f"data:{mime_type};base64,{base64_str}"
    
    def encode_file(self, image_path: str, mime_type: str = None) -> str:
        """
        一步到位：文件 → Data URI
        自动根据文件扩展名推断 MIME 类型（.mp4 → video/mp4, .jpg → image/jpeg）
        """
        b64 = self.to_base64(image_path)
        
        # 如果未指定 mime_type，自动推断
        if mime_type is None:
            mime_type = self.get_mime_type(image_path)
        
        return self.to_data_uri(b64, mime_type)
    
    def calculate_transfer_size(self, file_size_mb: float) -> float:
        """
        计算Base64编码后的传输大小
        实际传输大小 = 文件大小 × 1.333
        """
        return file_size_mb * self.expansion_rate
    
    def get_mime_type(self, filepath: str) -> str:
        """
        根据文件扩展名获取MIME类型
        """
        ext = Path(filepath).suffix.lower()
        mapping = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp",
            ".gif": "image/gif",
            ".bmp": "image/bmp",
            ".tiff": "image/tiff",
            ".heic": "image/heic",
            ".mp4": "video/mp4", 
        }
        return mapping.get(ext, "image/jpeg")
    
    ##todo 上传到OSS
    def to_url(self, image_path: str) -> str:
        """
        本地文件 → URL（一期简化版）
        实际使用需要部署临时文件服务器或上传到OSS
        这里返回 file:// 协议路径（仅部分环境支持）
        """
        abs_path = Path(image_path).resolve()
        return f"file://{abs_path}"