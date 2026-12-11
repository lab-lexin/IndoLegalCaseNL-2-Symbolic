"""OpenRouter identity/network policy over the shared durable chat transport."""

from spo_legal.models.chat_transport import ChatClient


class OpenRouterClient(ChatClient):
    provider = "openrouter"
    use_environment_proxy = True

    def model_matches(self, requested: str, returned: str | None) -> bool:
        # Explicit catalog aliases denote the same snapshot, not fallback models.
        accepted = self.connection["model_aliases"].get(requested, [])
        return returned == requested or returned in accepted
