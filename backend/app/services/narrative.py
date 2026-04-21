import json
import re
from typing import Optional, List, Dict, Any, Tuple

from app.models.schemas import GameState, GameResponse, Choice, PlayerAction
from app.services.llm import llm_service


class NarrativeEngine:
    def __init__(self):
        self.max_history_length = 20
        self.system_prompt = self._get_system_prompt()
    
    def _get_system_prompt(self) -> str:
        return """你是一个专业的文字冒险游戏叙事引擎。你的任务是根据玩家的行动和游戏历史，生成引人入胜的剧情发展。

**规则说明：**
1. 你必须以JSON格式返回响应，格式如下：
   {
     "narration": "叙述正文，描述当前场景和剧情发展",
     "choices": [
       {"id": "1", "text": "第一个选项的描述"},
       {"id": "2", "text": "第二个选项的描述"},
       {"id": "3", "text": "第三个选项的描述"}
     ],
     "game_over": false
   }

2. 叙述正文要求：
   - 生动描绘场景、氛围和角色动作
   - 保持剧情的连贯性和趣味性
   - 字数控制在100-300字之间

3. 选项要求：
   - 提供2-4个清晰的行动选项
   - 每个选项应该是具体的、可执行的行动
   - 选项应该相互独立，代表不同的发展方向
   - 选项ID使用简单的字符串，如"1", "2", "3"

4. 游戏结束：
   - 当玩家做出导致游戏结束的选择时（如死亡、通关等），将game_over设为true
   - 游戏结束时可以不提供选项，或只提供"重新开始"等选项

5. 风格要求：
   - 保持奇幻冒险的氛围
   - 语言流畅自然
   - 适当加入悬念和惊喜元素

请严格按照JSON格式返回，不要添加任何额外的说明文字。"""
    
    def _prepare_user_input(
        self,
        game_state: GameState,
        action: PlayerAction
    ) -> str:
        if action.custom_action:
            return f"玩家行动：{action.custom_action}"
        elif action.choice_id:
            selected_choice = None
            for choice in game_state.current_choices:
                if choice.id == action.choice_id:
                    selected_choice = choice
                    break
            
            if selected_choice:
                return f"玩家选择了：{selected_choice.text}"
            else:
                return f"玩家选择了选项ID: {action.choice_id}"
        
        return "玩家开始了新的冒险。"
    
    def _update_conversation_history(
        self,
        game_state: GameState,
        user_input: str,
        response: GameResponse
    ) -> GameState:
        game_state.conversation_history.append({
            "role": "user",
            "content": user_input
        })
        
        game_state.conversation_history.append({
            "role": "assistant",
            "content": response.narration
        })
        
        if len(game_state.conversation_history) > self.max_history_length * 2:
            game_state.conversation_history = game_state.conversation_history[-self.max_history_length * 2:]
        
        return game_state
    
    def _parse_llm_response(self, response_text: str) -> Optional[GameResponse]:
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                json_str = json_match.group()
                data = json.loads(json_str)
            else:
                data = json.loads(response_text)
            
            narration = data.get("narration", "")
            choices_data = data.get("choices", [])
            game_over = data.get("game_over", False)
            
            choices = []
            for choice_data in choices_data:
                if isinstance(choice_data, dict):
                    choice = Choice(
                        id=str(choice_data.get("id", str(len(choices) + 1))),
                        text=choice_data.get("text", "")
                    )
                    choices.append(choice)
                elif isinstance(choice_data, str):
                    choices.append(Choice(
                        id=str(len(choices) + 1),
                        text=choice_data
                    ))
            
            return GameResponse(
                narration=narration,
                choices=choices,
                game_over=game_over
            )
            
        except json.JSONDecodeError as e:
            print(f"解析LLM响应失败: {e}")
            print(f"响应内容: {response_text}")
            return None
        except Exception as e:
            print(f"处理响应时出错: {e}")
            return None
    
    def _create_fallback_response(self, error_context: str = "") -> GameResponse:
        return GameResponse(
            narration=f"剧情暂时中断...{error_context}请重新尝试你的行动。",
            choices=[
                Choice(id="1", text="继续探索"),
                Choice(id="2", text="回到之前的地点")
            ],
            game_over=False
        )
    
    async def generate_response(
        self,
        game_state: GameState,
        action: PlayerAction
    ) -> Tuple[GameState, GameResponse]:
        user_input = self._prepare_user_input(game_state, action)
        
        llm_response = await llm_service.generate(
            system_prompt=self.system_prompt,
            conversation_history=game_state.conversation_history,
            user_input=user_input,
            max_tokens=2000,
            temperature=0.8
        )
        
        if llm_response:
            game_response = self._parse_llm_response(llm_response)
            if not game_response:
                game_response = self._create_fallback_response("模型响应格式异常。")
        else:
            game_response = self._create_fallback_response("无法连接到AI模型。")
        
        game_state = self._update_conversation_history(game_state, user_input, game_response)
        game_state.current_narration = game_response.narration
        game_state.current_choices = game_response.choices
        game_state.game_over = game_response.game_over
        
        return game_state, game_response
    
    async def generate_initial_scene(
        self,
        player_name: Optional[str] = None,
        custom_prompt: Optional[str] = None
    ) -> GameResponse:
        initial_input = "开始一个新的文字冒险游戏。"
        if custom_prompt:
            initial_input = f"开始一个新的文字冒险游戏，设定如下：{custom_prompt}"
        
        if player_name:
            initial_input += f" 玩家名称是：{player_name}"
        
        llm_response = await llm_service.generate(
            system_prompt=self.system_prompt,
            conversation_history=[],
            user_input=initial_input,
            max_tokens=2000,
            temperature=0.9
        )
        
        if llm_response:
            game_response = self._parse_llm_response(llm_response)
            if game_response:
                return game_response
        
        return GameResponse(
            narration="你在一片迷雾笼罩的森林中醒来，四周一片寂静。远处隐约可见一座古老的城堡轮廓。你需要探索这片未知的土地，揭开隐藏的秘密。",
            choices=[
                Choice(id="1", text="向城堡方向前进"),
                Choice(id="2", text="探索周围的森林"),
                Choice(id="3", text="在原地休息观察")
            ],
            game_over=False
        )


narrative_engine = NarrativeEngine()
