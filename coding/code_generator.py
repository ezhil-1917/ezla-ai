from ai_engine import ollama_client as ol
async def generate(task, model="qwen2.5:1.5b", lang="python"):
    msg = [{"role": "user", "content": f"Write {lang} code for: {task}. Reply with one code block only."}]
    return "".join([t async for t in ol.chat_stream(model, msg)])
