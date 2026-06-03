from openai import OpenAI
import os

client = OpenAI(
    api_key=os.getenv("QWEN36_API_KEY"),  # 纯 token
    base_url=os.getenv("BEARER_TOKEN")
)

# 测试连通性
try:
    response = client.chat.completions.create(
        model="qwen3.6-plus",  # 确认这个 model_id 是否正确
        messages=[{"role": "user", "content": "你好"}],
        max_tokens=10
    )
    print("✅ 连接成功", response.choices[0].message.content)
except Exception as e:
    print("❌ 失败", e)