"""
utils/image_gen.py
精确大小图像生成器
"""

import io
import random
from pathlib import Path
from PIL import Image


class ImageGenerator:
    """
    图像生成器
    核心能力：生成指定大小的测试图像（精确到0.1MB）
    """
    
    def __init__(self, output_dir: str = "data/generated"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(
        self,
        target_size_mb: float,
        width: int = 1920,
        height: int = 1080,
        format: str = "JPEG",
        quality: int = None,
        filename: str = None
    ) -> dict:
        """
        生成指定大小的图像
        """
        # 创建图像：随机噪点（复杂内容压缩率低，更容易生成大文件）
        img = self._create_image(width, height)
        
        if filename is None:
            filename = f"test_{width}x{height}_{target_size_mb}mb.{format.lower()}"
        
        path = self.output_dir / filename
        
        if quality is not None:
            # 指定质量：直接生成
            return self._save_to_disk(img, path, format, quality, width, height)
        
        # 未指定质量：二分查找精确大小
        return self._generate_exact_size(img, target_size_mb, path, format, width, height)
    
    def _create_image(self, width: int, height: int) -> Image.Image:
        """创建随机噪点测试图"""
        pixels = [(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
                  for _ in range(width * height)]
        img = Image.new('RGB', (width, height))
        img.putdata(pixels)
        return img
    
    def _save_to_disk(self, img, path: Path, format: str, quality: int, width: int, height: int) -> dict:
        """
        把图像写入硬盘，返回结果字典
        """
        buffer = io.BytesIO()
        save_kwargs = {"format": format}
        if format == "JPEG":
            save_kwargs["quality"] = quality
        
        img.save(buffer, **save_kwargs)
        path.write_bytes(buffer.getvalue())
        
        actual_size_mb = len(buffer.getvalue()) / (1024 * 1024)
        
        return {
            "path": str(path),
            "actual_size_mb": actual_size_mb,
            "width": width,
            "height": height,
            "format": format,
            "quality": quality
        }
    
    def _generate_exact_size(self, img, target_size_mb: float, path: Path, format: str, width: int, height: int) -> dict:
        """
        二分查找精确大小
        只操作内存，找到最佳质量后一次性写入硬盘
        """
        # 先尝试最高质量，看能否达到目标
        max_buffer, max_size_mb = self._render_to_buffer(img, format, 95)
        if max_size_mb < target_size_mb:
            # 最高质量都不够大，增加分辨率
            return self._increase_resolution(target_size_mb, path, format, width, height)
        
        # 二分查找（1-95）
        low, high = 1, 95
        best_quality = 95
        best_buffer = max_buffer
        best_size = max_size_mb
        best_diff = abs(max_size_mb - target_size_mb)
        
        for _ in range(12):  # 12轮足够精确
            mid = (low + high) // 2
            buffer, size_mb = self._render_to_buffer(img, format, mid)
            diff = abs(size_mb - target_size_mb)
            
            # 记录最佳结果
            if diff < best_diff:
                best_diff = diff
                best_quality = mid
                best_buffer = buffer
                best_size = size_mb
            
            # 误差小于0.1MB，提前结束
            if diff < 0.1:
                best_quality = mid
                best_buffer = buffer
                best_size = size_mb
                break
            
            if size_mb > target_size_mb:
                high = mid - 1
            else:
                low = mid + 1
        
        # 一次性写入最终文件
        path.write_bytes(best_buffer.getvalue())
        
        return {
            "path": str(path),
            "actual_size_mb": best_size,
            "width": width,
            "height": height,
            "format": format,
            "quality": best_quality
        }
    
    def _render_to_buffer(self, img, format: str, quality: int) -> tuple[io.BytesIO, float]:
        """
        渲染到内存缓冲区，返回 (buffer, size_mb)
        不写入硬盘，供二分查找反复调用
        """
        buffer = io.BytesIO()
        save_kwargs = {"format": format}
        if format == "JPEG":
            save_kwargs["quality"] = quality
        
        img.save(buffer, **save_kwargs)
        size_mb = len(buffer.getvalue()) / (1024 * 1024)
        return buffer, size_mb
    
    def _increase_resolution(self, target_size_mb: float, path: Path, format: str, width: int, height: int) -> dict:
        """
        质量调到最高也无法达到目标大小时，增加分辨率
        """
        scale = 1.5
        max_pixels = 100_000_000  # 安全上限：约10000x10000
        
        while True:
            new_width = int(width * scale)
            new_height = int(height * scale)
            
            if new_width * new_height > max_pixels:
                raise ValueError(f"无法生成 {target_size_mb}MB 的图像，已超出安全分辨率上限")
            
            # 创建大图
            big_img = self._create_image(new_width, new_height)
            buffer, size_mb = self._render_to_buffer(big_img, format, 95)
            
            if size_mb >= target_size_mb:
                # 现在可以二分查找了
                return self._generate_exact_size(big_img, target_size_mb, path, format, new_width, new_height)
            
            scale *= 1.5
    
    def generate_multi(self, count: int, **kwargs) -> list[dict]:
        """批量生成多张相同规格的图像"""
        results = []
        for i in range(count):
            kwargs["filename"] = f"batch_{i:04d}_{kwargs.get('target_size_mb', 'x')}mb.jpg"
            result = self.generate(**kwargs)
            results.append(result)
        return results