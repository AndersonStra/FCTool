from openai import OpenAI
from . import BaseAdapter


class KimiAdapter(BaseAdapter):
    def chat(self, system_prompt: str, user_prompt: str,
             api_key: str, api_base: str | None = None) -> str:
        client = OpenAI(api_key=api_key, base_url=api_base or "https://api.moonshot.cn/v1")
        resp = client.chat.completions.create(
            model="moonshot-v1-8k",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
        )
        return resp.choices[0].message.content or ""
