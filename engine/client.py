"""
OpenRouter klient.

Jedno API, veľa modelov. Tu sa rieši: volanie, retry pri chybe,
meranie latencie a tokenov (potrebné pre cost tracking).

Prečo vlastný klient a nie len holé requests.post:
- potrebujeme JEDNOTNE merať latenciu a tokeny pre KAŽDÝ model
- modely občas vrátia 429/5xx -> bez retry by benchmark padol v polovici
- chceme oddeliť "model zlyhal" od "úloha bola ťažká" (error handling)
"""

import time
import requests


class OpenRouterClient:
    BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, api_key: str, timeout: int = 90, max_retries: int = 3):
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries

    def call(self, model_id: str, prompt: str, system: str | None = None) -> dict:
        """
        Zavolá jeden model s jedným promptom.

        Vracia jednotný dict bez ohľadu na to či volanie uspelo:
          ok            - True/False
          text          - odpoveď modelu (alebo "" pri chybe)
          prompt_tokens / completion_tokens - z usage (pre cost)
          latency_s     - meraný čas volania
          error         - text chyby ak ok == False
        """
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {"model": model_id, "messages": messages}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            start = time.perf_counter()
            try:
                resp = requests.post(
                    self.BASE_URL, json=payload, headers=headers, timeout=self.timeout
                )
                latency = time.perf_counter() - start

                # 429 = rate limit, 5xx = chyba servera -> oplatí sa retry
                if resp.status_code in (429, 500, 502, 503, 504):
                    last_error = f"HTTP {resp.status_code}"
                    time.sleep(2 * attempt)  # backoff: 2s, 4s, 6s
                    continue

                resp.raise_for_status()
                data = resp.json()

                text = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})

                return {
                    "ok": True,
                    "text": text,
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get("completion_tokens", 0),
                    "latency_s": round(latency, 3),
                    "error": None,
                }

            except requests.exceptions.RequestException as e:
                last_error = str(e)
                time.sleep(2 * attempt)

        # všetky pokusy zlyhali - vrátime to ako dáta, NEpadneme
        return {
            "ok": False,
            "text": "",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "latency_s": 0.0,
            "error": last_error or "unknown error",
        }
