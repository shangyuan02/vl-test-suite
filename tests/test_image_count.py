import pytest
from utils.image_gen import generate_image
from utils.api_client import call_model
from utils.logger import log_result

counts = [1, 5, 10, 20]

@pytest.mark.parametrize("count", counts)
def test_image_count(count):
    images = []

    for i in range(count):
        path = generate_image()
        images.append(f"file://{path}")

    result = call_model(images=images)

    log_result({
        "test": "image_count",
        "count": count,
        "result": result
    })

    assert result is not None