from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class Choice(BaseModel):
    id: str = Field(..., description="选项唯一标识")
    text: str = Field(..., description="选项文本内容")


class GameResponse(BaseModel):
    narration: str = Field(..., description="叙述正文")
    choices: List[Choice] = Field(default_factory=list, description="可选项列表")
    game_over: bool = Field(default=False, description="游戏是否结束")


class PlayerAction(BaseModel):
    choice_id: Optional[str] = Field(None, description="选择的选项ID")
    custom_action: Optional[str] = Field(None, description="自定义行动文本")


class GameState(BaseModel):
    game_id: str = Field(..., description="游戏唯一标识")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list, description="对话历史")
    current_narration: str = Field(default="", description="当前叙述")
    current_choices: List[Choice] = Field(default_factory=list, description="当前可选项")
    game_over: bool = Field(default=False, description="游戏是否结束")
    player_info: Dict[str, Any] = Field(default_factory=dict, description="玩家信息")
    world_state: Dict[str, Any] = Field(default_factory=dict, description="世界状态")


class GameCreateRequest(BaseModel):
    game_id: Optional[str] = Field(None, description="游戏ID（可选，自动生成）")
    player_name: Optional[str] = Field(None, description="玩家名称")
    initial_prompt: Optional[str] = Field(None, description="初始提示词")


class GameActionRequest(BaseModel):
    action: PlayerAction = Field(..., description="玩家行动")


class GameInfo(BaseModel):
    game_id: str
    created_at: datetime
    updated_at: datetime
    game_over: bool
    player_name: Optional[str] = None


class GameListResponse(BaseModel):
    games: List[GameInfo] = Field(default_factory=list)
    total: int = Field(0)
