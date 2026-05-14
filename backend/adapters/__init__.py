from abc import ABC, abstractmethod


class BaseAdapter(ABC):
    @abstractmethod
    def chat(self, system_prompt: str, user_prompt: str,
             api_key: str, api_base: str | None = None) -> str:
        ...
