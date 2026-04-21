import json
import httpx
from typing import Optional, List, Dict, Any
from app.config import settings


class LLMService:
    def __init__(self):
        self.api_key = settings.LLM_API_KEY
        self.api_base = settings.LLM_API_BASE.rstrip('/')
        self.model = settings.LLM_MODEL
        self.timeout = 60.0
    
    def _get_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers
    
    def _build_messages(
        self,
        system_prompt: str,
        conversation_history: List[Dict[str, Any]],
        user_input: str
    ) -> List[Dict[str, str]]:
        messages = [{"role": "system", "content": system_prompt}]
        
        for msg in conversation_history:
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")
            })
        
        messages.append({"role": "user", "content": user_input})
        
        return messages
    
    async def generate(
        self,
        system_prompt: str,
        conversation_history: List[Dict[str, Any]],
        user_input: str,
        max_tokens: int = 2000,
        temperature: float = 0.7
    ) -> Optional[str]:
        if not self.api_key:
            print("警告: 未配置LLM_API_KEY，使用模拟模式")
            return self._generate_mock_response(user_input)
        
        messages = self._build_messages(system_prompt, conversation_history, user_input)
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_base}/chat/completions",
                    headers=self._get_headers(),
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                
                if "choices" in data and len(data["choices"]) > 0:
                    return data["choices"][0]["message"]["content"]
                else:
                    print(f"LLM响应格式异常: {data}")
                    return None
                    
        except httpx.TimeoutException:
            print("LLM请求超时")
            return None
        except httpx.HTTPStatusError as e:
            print(f"LLM请求错误: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            print(f"LLM调用异常: {e}")
            return None
    
    def _generate_mock_response(self, user_input: str) -> str:
        mock_responses = [
            {
                "narration": "你来到了一个神秘的森林深处，四周弥漫着淡淡的雾气。阳光透过茂密的树冠洒下斑驳的光影，远处传来阵阵鸟鸣声。突然，你发现前方有两条小径：一条通向幽深的洞穴，另一条通向一座古老的石桥。",
                "choices": [
                    {"id": "1", "text": "探索幽深的洞穴"},
                    {"id": "2", "text": "走过古老的石桥"},
                    {"id": "3", "text": "在原地仔细观察周围环境"}
                ],
                "game_over": False
            },
            {
                "narration": "洞穴内部阴暗潮湿，墙壁上闪烁着微弱的荧光。你隐约听到前方传来水滴落下的声音。空气中弥漫着一股淡淡的霉味。",
                "choices": [
                    {"id": "1", "text": "继续深入洞穴"},
                    {"id": "2", "text": "返回入口选择其他路径"}
                ],
                "game_over": False
            }
        ]
        
        import random
        selected = random.choice(mock_responses)
        return json.dumps(selected, ensure_ascii=False, indent=2)


llm_service = LLMService()
