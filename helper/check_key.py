"""Check that API key works"""

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()
reply = client.messages.create(
    model="claude-haiku-5-5", max_tokens=1000,
    messages=[{"role":"user", "content":"Say hello."}]
)
for block in reply.content:
    if block.type == "text":
        print(block.text)
        break