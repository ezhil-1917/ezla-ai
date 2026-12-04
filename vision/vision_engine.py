import base64
from ai_engine import ollama_client as ol
async def describe(path, model="qwen3.5:4b", prompt="Describe this image."):
    img = base64.b64encode(open(path, "rb").read()).decode()
    return "".join([t async for t in ol.chat_stream(model, [{"role": "user", "content": prompt, "images": [img]}])])
