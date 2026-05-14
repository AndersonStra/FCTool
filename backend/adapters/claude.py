from anthropic import Anthropic
from . import BaseAdapter


class ClaudeAdapter(BaseAdapter):
    def chat(self, system_prompt: str, user_prompt: str,
             api_key: str, api_base: str | None = None) -> str:
        kwargs = {"api_key": api_key}
        if api_base:
            kwargs["base_url"] = api_base
        client = Anthropic(**kwargs)
        resp = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return resp.content[0].text
