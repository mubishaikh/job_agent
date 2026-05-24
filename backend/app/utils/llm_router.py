import os
import re
import requests
from app.core import config
from app.core import agent_mapping as am

# ── Try new google.genai SDK first, fall back to legacy ─────────────────────
try:
    from google import genai as google_genai
    _USE_NEW_SDK = True
except ImportError:
    import google.generativeai as genai_legacy
    _USE_NEW_SDK = False


class LLMRouter:
    def __init__(self):
        self.reload_config()

    def reload_config(self):
        self.ollama_host = config.settings.OLLAMA_HOST
        self._gemini_client = None
        
        # Load from agent mapping
        self.mapping = am.load_agent_mapping()
        am.agent_mapping = self.mapping
        
        self._gemini_model_name = self.mapping.models.get("gemini", "gemini-2.5-pro")

        api_key = config.settings.GEMINI_API_KEY or os.environ.get("GOOGLE_API_KEY", "")
        if api_key:
            try:
                if _USE_NEW_SDK:
                    self._gemini_client = google_genai.Client(api_key=api_key)
                else:
                    genai_legacy.configure(api_key=api_key)
                    self._gemini_client = genai_legacy.GenerativeModel(self._gemini_model_name)
            except Exception as e:
                print(f"[LLM Router] Gemini init error: {e}")
        else:
            print("[LLM Router] WARNING: No Gemini API key found. Gemini calls will be skipped.")

    async def generate_with_gemini(self, prompt: str) -> str:
        if not self._gemini_client:
            print("[LLM Router] Gemini not configured — falling back to local scoring.")
            return ""
        try:
            if _USE_NEW_SDK:
                response = self._gemini_client.models.generate_content(
                    model=self._gemini_model_name,
                    contents=prompt
                )
                return response.text or ""
            else:
                response = self._gemini_client.generate_content(prompt)
                return response.text or ""
        except Exception as e:
            print(f"[LLM Router] Gemini API error: {e}")
            return ""

    async def generate_with_ollama(self, prompt: str, model_name: str = None) -> str:
        try:
            model = model_name or self.mapping.models.get("ollama", "gemma4:e4b")
            payload = {"model": model, "prompt": prompt, "stream": False}
            response = requests.post(
                f"{self.ollama_host}/api/generate", json=payload, timeout=120
            )
            response.raise_for_status()
            return response.json().get("response", "")
        except Exception as e:
            print(f"[LLM Router] Ollama error: {e}")
            return ""

    async def generate_with_openclaw(self, prompt: str, model_name: str = None) -> str:
        # Stub for OpenClaw integration
        print("[LLM Router] OpenClaw called but not fully implemented yet.")
        return ""

    async def _execute_provider(self, provider: str, prompt: str) -> str:
        if provider == "gemini":
            return await self.generate_with_gemini(prompt)
        elif provider == "ollama":
            return await self.generate_with_ollama(prompt)
        elif provider == "openclaw":
            return await self.generate_with_openclaw(prompt)
        return ""

    async def route_task(self, task_type: str, prompt: str) -> str:
        """
        Routes tasks to appropriate LLM based on agent_mapping.json.
        """
        task_config = self.mapping.task_mappings.get(task_type)
        if not task_config:
            print(f"[LLM Router] Warning: No mapping found for {task_type}, defaulting to gemini -> ollama")
            task_config = am.TaskMapping(primary="gemini", fallback="ollama")

        # Try primary
        result = await self._execute_provider(task_config.primary, prompt)
        if result:
            return result
            
        # Try fallback
        if task_config.fallback and task_config.fallback != task_config.primary:
            print(f"[LLM Router] Primary ({task_config.primary}) failed for {task_type}, using fallback ({task_config.fallback})")
            result = await self._execute_provider(task_config.fallback, prompt)
            if result:
                return result

        return ""  # Both unavailable


llm_router = LLMRouter()
