from openai import OpenAI
from . import BaseAdapter


class DeepSeekAdapter(BaseAdapter):
    def chat(self, system_prompt: str, user_prompt: str,
             api_key: str, api_base: str | None = None) -> str:
        client = OpenAI(api_key=api_key, base_url=api_base or "https://api.deepseek.com/v1")
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
        )
        return resp.choices[0].message.content or ""
