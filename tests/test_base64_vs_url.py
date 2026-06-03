import pytest
from utils.image_gen import generate_image
from utils.encoder import image_to_base64
from utils.api_client import call_model
from utils.logger import log_result

# ⚠️ 你需要替换为真实可访问的图片URL（建议放在OSS/CDN）
TEST_IMAGE_URL = "https://your-cdn.com/test.jpg"


def test_base64_vs_url():
    # 1. 生成测试图片
    path = generate_image(size_kb=500)

    # 2. Base64方式
    b64 = image_to_base64(path)
    result_base64 = call_model(base64_images=[b64])

    # 3. URL方式
    result_url = call_model(images=[TEST_IMAGE_URL])

    # 4. 记录结果
    log_result({
        "test": "base64_vs_url",
        "base64": result_base64,
        "url": result_url
    })

    # 5. 基础断言（这里只保证请求执行）
    assert result_base64 is not None
    assert result_url is not None