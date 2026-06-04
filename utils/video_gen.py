# 生成指定大小/时长/分辨率的视频
# 之后再试试看，或许可以让AI生成视频然后AI测

"""
utils/video_gen.py
视频生成器
职责：调用ffmpeg生成指定大小/时长的测试视频
"""

import subprocess
from pathlib import Path


class VideoGenerator:
    """
    视频生成器
    依赖：系统必须安装 ffmpeg（https://ffmpeg.org/download.html）
    """
    
    def __init__(self, output_dir: str = "data/generated"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 检查 ffmpeg 是否可用
        self._check_ffmpeg()
    
    def _check_ffmpeg(self):
        """检查 ffmpeg 是否安装"""
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise RuntimeError(
                "未找到 ffmpeg！请安装：\n"
                "Windows: 下载 https://ffmpeg.org/download.html 并添加到PATH\n"
                "Mac: brew install ffmpeg\n"
                "Linux: sudo apt install ffmpeg"
            )
    
    def generate(
        self,
        duration: int = 30,
        resolution: str = "640x480",
        target_size_mb: float = None,
        bitrate: str = None,
        format: str = "mp4",
        filename: str = None
    ) -> str:
        """
        生成测试视频
        
        参数：
            duration: 视频时长（秒）
            resolution: 分辨率，如 "640x480", "1920x1080"
            target_size_mb: 目标大小（MB），与 bitrate 二选一
            bitrate: 直接指定码率，如 "500k", "10M"
            format: 视频格式：mp4, mov, avi
            filename: 自定义文件名
        
        返回：
            生成的视频文件路径
        """
        if filename is None:
            filename = f"test_{duration}s_{resolution}_{target_size_mb or bitrate}mb.{format}"
        
        output_path = self.output_dir / filename
        
        # 计算码率
        if bitrate is None and target_size_mb is not None:
            # 码率 = 目标大小(MB) * 8 * 1024 / 时长(秒) = kbps
            bitrate_kbps = int(target_size_mb * 8 * 1024 / duration)
            bitrate = f"{bitrate_kbps}k"
        elif bitrate is None:
            bitrate = "1000k"  # 默认1Mbps
        
        # ffmpeg 命令
        # testsrc: 生成测试图案（彩条）
        # pix_fmt yuv420p: 确保兼容性
        # -y: 覆盖输出文件
        cmd = [
            "ffmpeg",
            "-f", "lavfi",
            "-i", f"testsrc=duration={duration}:size={resolution}:rate=30",
            "-pix_fmt", "yuv420p",
            "-b:v", bitrate,
            "-y",
            str(output_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg 失败: {result.stderr}")
        
        return str(output_path)
    
    def generate_formats(self, duration: int = 30, resolution: str = "640x480", target_size_mb: float = 5.0) -> dict:
        """
        生成多种格式的同一内容视频
        返回：{格式: 路径}
        """
        formats = ["mp4", "mov", "avi"]
        results = {}
        for fmt in formats:
            path = self.generate(
                duration=duration,
                resolution=resolution,
                target_size_mb=target_size_mb,
                format=fmt,
                filename=f"format_test_{fmt}.{fmt}"
            )
            results[fmt] = path
        return results