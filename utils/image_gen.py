from PIL import Image
import os
import random

def generate_image(size_kb=100, resolution=(512, 512), save_path="data/images/test.jpg"):
    img = Image.new(
        "RGB",
        resolution,
        (
            random.randint(0, 255),
            random.randint(0, 255),
            random.randint(0, 255)
        )
    )

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    img.save(save_path, "JPEG", quality=95)

    return save_path