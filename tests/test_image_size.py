import pytest
from utils.image_gen import generate_image
from utils.encoder import image_to_base64
from utils.api_client import call_model
from utils.logger import log_result

sizes_kb = [100, 500, 1000, 5000]

@pytest.mark.parametrize("size", sizes_kb)
def test_image_size_base64(size):
    path = generate_image(size_kb=size)

    b64 = image_to_base64(path)

    result = call_model(base64_images=[b64])

    log_result({
        "test": "image_size_base64",
        "size_kb": size,
        "result": result
    })

    assert result is not None