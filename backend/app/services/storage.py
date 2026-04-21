import json
import os
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path

from app.config import settings
from app.models.schemas import GameState, GameInfo, Choice


class GameStorage:
    def __init__(self):
        self.save_dir = Path(settings.SAVE_DATA_DIR)
        self.save_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_game_path(self, game_id: str) -> Path:
        return self.save_dir / f"{game_id}.json"
    
    def generate_game_id(self) -> str:
        return str(uuid.uuid4())[:8]
    
    def create_game(
        self,
        game_id: Optional[str] = None,
        player_name: Optional[str] = None,
        initial_narration: str = "",
        initial_choices: List[Choice] = None
    ) -> GameState:
        if not game_id:
            game_id = self.generate_game_id()
        
        game_state = GameState(
            game_id=game_id,
            current_narration=initial_narration,
            current_choices=initial_choices or [],
            player_info={"name": player_name} if player_name else {}
        )
        
        self.save_game(game_state)
        return game_state
    
    def save_game(self, game_state: GameState) -> bool:
        try:
            game_state.updated_at = datetime.now()
            
            game_dict = game_state.model_dump()
            game_dict["created_at"] = game_state.created_at.isoformat()
            game_dict["updated_at"] = game_state.updated_at.isoformat()
            
            game_path = self._get_game_path(game_state.game_id)
            with open(game_path, 'w', encoding='utf-8') as f:
                json.dump(game_dict, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"保存游戏失败: {e}")
            return False
    
    def load_game(self, game_id: str) -> Optional[GameState]:
        try:
            game_path = self._get_game_path(game_id)
            if not game_path.exists():
                return None
            
            with open(game_path, 'r', encoding='utf-8') as f:
                game_dict = json.load(f)
            
            game_dict["created_at"] = datetime.fromisoformat(game_dict["created_at"])
            game_dict["updated_at"] = datetime.fromisoformat(game_dict["updated_at"])
            
            return GameState(**game_dict)
        except Exception as e:
            print(f"加载游戏失败: {e}")
            return None
    
    def delete_game(self, game_id: str) -> bool:
        try:
            game_path = self._get_game_path(game_id)
            if game_path.exists():
                game_path.unlink()
                return True
            return False
        except Exception as e:
            print(f"删除游戏失败: {e}")
            return False
    
    def list_games(self) -> List[GameInfo]:
        games = []
        try:
            for json_file in self.save_dir.glob("*.json"):
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        game_dict = json.load(f)
                    
                    game_info = GameInfo(
                        game_id=game_dict["game_id"],
                        created_at=datetime.fromisoformat(game_dict["created_at"]),
                        updated_at=datetime.fromisoformat(game_dict["updated_at"]),
                        game_over=game_dict.get("game_over", False),
                        player_name=game_dict.get("player_info", {}).get("name")
                    )
                    games.append(game_info)
                except Exception as e:
                    print(f"读取存档 {json_file} 失败: {e}")
                    continue
            
            games.sort(key=lambda x: x.updated_at, reverse=True)
        except Exception as e:
            print(f"列出游戏失败: {e}")
        
        return games
    
    def game_exists(self, game_id: str) -> bool:
        return self._get_game_path(game_id).exists()


game_storage = GameStorage()
