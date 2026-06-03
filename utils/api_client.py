import requests
from config.settings import API_KEY, BASE_URL, MODEL_NAME

def call_model(images=None, base64_images=None):
    url = f"{BASE_URL}/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    content = []

    if images:
        for img_url in images:
            content.append({
                "type": "image_url",
                "image_url": {"url": img_url}
            })

    if base64_images:
        for b64 in base64_images:
            content.append({
                "type": "image_base64",
                "image_base64": b64
            })

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": content + [{"type": "text", "text": "describe this image"}]
            }
        ]
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        return {
            "status_code": response.status_code,
            "success": response.status_code == 200,
            "response": response.text
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }