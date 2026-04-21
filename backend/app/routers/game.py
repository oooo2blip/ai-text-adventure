from typing import Optional
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from app.models.schemas import (
    GameCreateRequest,
    GameActionRequest,
    GameResponse,
    GameState,
    GameListResponse,
    GameInfo
)
from app.services.storage import game_storage
from app.services.narrative import narrative_engine

router = APIRouter(prefix="/api/game", tags=["game"])


@router.post("/create", response_model=GameState)
async def create_game(request: GameCreateRequest):
    initial_response = await narrative_engine.generate_initial_scene(
        player_name=request.player_name,
        custom_prompt=request.initial_prompt
    )
    
    game_state = game_storage.create_game(
        game_id=request.game_id,
        player_name=request.player_name,
        initial_narration=initial_response.narration,
        initial_choices=initial_response.choices
    )
    
    return game_state


@router.get("/list", response_model=GameListResponse)
async def list_games():
    games = game_storage.list_games()
    return GameListResponse(games=games, total=len(games))


@router.get("/{game_id}", response_model=GameState)
async def get_game(game_id: str):
    game_state = game_storage.load_game(game_id)
    if not game_state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"游戏 {game_id} 不存在"
        )
    return game_state


@router.post("/{game_id}/action", response_model=GameResponse)
async def perform_action(game_id: str, request: GameActionRequest):
    game_state = game_storage.load_game(game_id)
    if not game_state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"游戏 {game_id} 不存在"
        )
    
    if game_state.game_over:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="游戏已结束，请创建新游戏"
        )
    
    if not request.action.choice_id and not request.action.custom_action:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="必须提供选择ID或自定义行动"
        )
    
    game_state, game_response = await narrative_engine.generate_response(
        game_state=game_state,
        action=request.action
    )
    
    game_storage.save_game(game_state)
    
    return game_response


@router.delete("/{game_id}")
async def delete_game(game_id: str):
    if not game_storage.game_exists(game_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"游戏 {game_id} 不存在"
        )
    
    if game_storage.delete_game(game_id):
        return {"message": f"游戏 {game_id} 已删除", "success": True}
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除游戏失败"
        )


@router.get("/{game_id}/info", response_model=GameInfo)
async def get_game_info(game_id: str):
    game_state = game_storage.load_game(game_id)
    if not game_state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"游戏 {game_id} 不存在"
        )
    
    return GameInfo(
        game_id=game_state.game_id,
        created_at=game_state.created_at,
        updated_at=game_state.updated_at,
        game_over=game_state.game_over,
        player_name=game_state.player_info.get("name")
    )
