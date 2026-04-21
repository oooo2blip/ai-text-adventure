const API_BASE = '/api/game';

class GameApp {
    constructor() {
        this.currentGameId = null;
        this.currentGameState = null;
        this.isLoading = false;
        this.typewriterInterval = null;
        this.isTypewriterRunning = false;
        this.typewriterSpeed = 50;
        
        this.initElements();
        this.initEventListeners();
    }

    initElements() {
        this.screens = {
            start: document.getElementById('start-screen'),
            game: document.getElementById('game-screen'),
            saves: document.getElementById('saves-screen')
        };

        this.elements = {
            playerName: document.getElementById('player-name'),
            gamePrompt: document.getElementById('game-prompt'),
            narrationContent: document.getElementById('narration-content'),
            choicesList: document.getElementById('choices-list'),
            customAction: document.getElementById('custom-action'),
            currentGameId: document.getElementById('current-game-id'),
            currentPlayerName: document.getElementById('current-player-name'),
            loadingIndicator: document.getElementById('loading-indicator'),
            gameOverScreen: document.getElementById('game-over-screen'),
            gameOverMessage: document.getElementById('game-over-message'),
            savesList: document.getElementById('saves-list')
        };

        this.buttons = {
            start: document.getElementById('btn-start'),
            newGame: document.getElementById('btn-new-game'),
            saves: document.getElementById('btn-saves'),
            save: document.getElementById('btn-save'),
            menu: document.getElementById('btn-menu'),
            customAction: document.getElementById('btn-custom-action'),
            closeSaves: document.getElementById('btn-close-saves'),
            restart: document.getElementById('btn-restart'),
            backToMenu: document.getElementById('btn-back-to-menu')
        };
    }

    initEventListeners() {
        this.buttons.start.addEventListener('click', () => this.startNewGame());
        this.buttons.newGame.addEventListener('click', () => this.showScreen('start'));
        this.buttons.saves.addEventListener('click', () => this.showSaves());
        this.buttons.save.addEventListener('click', () => this.saveCurrentGame());
        this.buttons.menu.addEventListener('click', () => this.showScreen('start'));
        this.buttons.customAction.addEventListener('click', () => this.performCustomAction());
        this.buttons.closeSaves.addEventListener('click', () => this.hideSaves());
        this.buttons.restart.addEventListener('click', () => this.showScreen('start'));
        this.buttons.backToMenu.addEventListener('click', () => this.showScreen('start'));

        this.elements.customAction.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.performCustomAction();
            }
        });
    }

    showScreen(screenName) {
        Object.values(this.screens).forEach(screen => {
            screen.classList.remove('active');
        });
        if (this.screens[screenName]) {
            this.screens[screenName].classList.add('active');
        }

        if (screenName === 'start') {
            this.clearGameState();
        }
    }

    clearGameState() {
        this.currentGameId = null;
        this.currentGameState = null;
        this.elements.playerName.value = '';
        this.elements.gamePrompt.value = '';
        this.elements.narrationContent.innerHTML = '';
        this.elements.choicesList.innerHTML = '';
        this.elements.gameOverScreen.classList.add('hidden');
    }

    showLoading(show) {
        this.isLoading = show;
        if (show) {
            this.elements.loadingIndicator.classList.remove('hidden');
        } else {
            this.elements.loadingIndicator.classList.add('hidden');
        }
    }

    showToast(message, type = 'info') {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.animation = 'slideIn 0.3s ease-out reverse';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    async apiRequest(endpoint, method = 'GET', data = null) {
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json'
            }
        };

        if (data) {
            options.body = JSON.stringify(data);
        }

        try {
            const response = await fetch(`${API_BASE}${endpoint}`, options);
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || `请求失败: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API请求错误:', error);
            throw error;
        }
    }

    async startNewGame() {
        const playerName = this.elements.playerName.value.trim();
        const gamePrompt = this.elements.gamePrompt.value.trim();

        if (this.isLoading) return;

        this.showLoading(true);

        try {
            const requestData = {};
            if (playerName) {
                requestData.player_name = playerName;
            }
            if (gamePrompt) {
                requestData.initial_prompt = gamePrompt;
            }

            const gameState = await this.apiRequest('/create', 'POST', requestData);
            
            this.currentGameId = gameState.game_id;
            this.currentGameState = gameState;

            this.updateGameUI(gameState);
            this.showScreen('game');
            this.showToast('游戏创建成功！', 'success');

        } catch (error) {
            this.showToast(`创建游戏失败: ${error.message}`, 'error');
        } finally {
            this.showLoading(false);
        }
    }

    updateGameUI(gameState, appendMode = false, hideLoadingAfterTypewriter = false) {
        this.elements.currentGameId.textContent = gameState.game_id;
        
        const playerName = gameState.player_info?.name || '匿名玩家';
        this.elements.currentPlayerName.textContent = playerName;

        if (appendMode) {
            this.appendNarrationWithTypewriter(gameState.current_narration, hideLoadingAfterTypewriter);
        } else {
            this.elements.narrationContent.innerHTML = this.formatNarration(gameState.current_narration);
        }

        this.renderChoices(gameState.current_choices);

        if (gameState.game_over) {
            this.elements.gameOverScreen.classList.remove('hidden');
            this.elements.gameOverMessage.textContent = gameState.current_narration;
        } else {
            this.elements.gameOverScreen.classList.add('hidden');
        }

        this.scrollToBottom();
    }

    formatNarration(text) {
        return `<div class="narration-paragraph">${this.escapeHtml(text)}</div>`;
    }

    appendNarrationWithTypewriter(text, hideLoadingAfterTypewriter = false) {
        if (this.typewriterInterval) {
            clearInterval(this.typewriterInterval);
            this.typewriterInterval = null;
        }

        const separator = '<div class="narration-separator">■■■■■■■■■■</div>';
        this.elements.narrationContent.innerHTML += separator;

        const paragraphContainer = document.createElement('div');
        paragraphContainer.className = 'narration-paragraph';
        this.elements.narrationContent.appendChild(paragraphContainer);

        const cursor = document.createElement('span');
        cursor.className = 'typewriter-cursor';
        cursor.textContent = '■';
        this.elements.narrationContent.appendChild(cursor);

        this.isTypewriterRunning = true;
        this.disableChoices(true);

        const chars = Array.from(text);
        let index = 0;

        this.typewriterInterval = setInterval(() => {
            if (index < chars.length) {
                paragraphContainer.textContent += chars[index];
                index++;
                this.scrollToBottom();
            } else {
                clearInterval(this.typewriterInterval);
                this.typewriterInterval = null;
                this.isTypewriterRunning = false;
                
                if (cursor.parentNode) {
                    cursor.parentNode.removeChild(cursor);
                }
                
                this.disableChoices(false);
                this.scrollToBottom();
                
                if (hideLoadingAfterTypewriter) {
                    this.showLoading(false);
                }
            }
        }, this.typewriterSpeed);
    }

    appendNarration(text) {
        const separator = '<div class="narration-separator">────────────────────</div>';
        const newContent = this.formatNarration(text);
        this.elements.narrationContent.innerHTML += separator + newContent;
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    scrollToBottom() {
        const narrationArea = document.getElementById('narration-area');
        if (narrationArea) {
            narrationArea.scrollTop = narrationArea.scrollHeight;
        }
    }

    renderChoices(choices) {
        this.elements.choicesList.innerHTML = '';

        if (!choices || choices.length === 0) {
            return;
        }

        choices.forEach((choice, index) => {
            const button = document.createElement('button');
            button.className = 'choice-btn';
            button.innerHTML = `
                <span class="choice-number">${index + 1}</span>
                <span>${choice.text}</span>
            `;
            button.addEventListener('click', () => this.selectChoice(choice.id));
            this.elements.choicesList.appendChild(button);
        });
    }

    async selectChoice(choiceId) {
        if (this.isLoading || !this.currentGameId) return;

        this.showLoading(true);
        this.disableChoices(true);

        try {
            const response = await this.apiRequest(`/${this.currentGameId}/action`, 'POST', {
                action: {
                    choice_id: choiceId
                }
            });

            this.currentGameState.current_narration = response.narration;
            this.currentGameState.current_choices = response.choices;
            this.currentGameState.game_over = response.game_over;

            this.updateGameUI(this.currentGameState, true, true);

        } catch (error) {
            this.showToast(`执行行动失败: ${error.message}`, 'error');
            this.showLoading(false);
            this.disableChoices(false);
        }
    }

    async performCustomAction() {
        const actionText = this.elements.customAction.value.trim();
        
        if (!actionText || this.isLoading || !this.currentGameId) {
            if (!actionText) {
                this.showToast('请输入行动内容', 'info');
            }
            return;
        }

        this.showLoading(true);
        this.disableChoices(true);

        try {
            const response = await this.apiRequest(`/${this.currentGameId}/action`, 'POST', {
                action: {
                    custom_action: actionText
                }
            });

            this.currentGameState.current_narration = response.narration;
            this.currentGameState.current_choices = response.choices;
            this.currentGameState.game_over = response.game_over;

            this.elements.customAction.value = '';
            this.updateGameUI(this.currentGameState, true, true);

        } catch (error) {
            this.showToast(`执行行动失败: ${error.message}`, 'error');
            this.showLoading(false);
            this.disableChoices(false);
        }
    }

    disableChoices(disabled) {
        const buttons = this.elements.choicesList.querySelectorAll('.choice-btn');
        buttons.forEach(btn => {
            btn.disabled = disabled;
        });
        this.buttons.customAction.disabled = disabled;
    }

    async saveCurrentGame() {
        if (!this.currentGameId) {
            this.showToast('没有可保存的游戏', 'info');
            return;
        }

        this.showLoading(true);

        try {
            const gameState = await this.apiRequest(`/${this.currentGameId}`, 'GET');
            
            this.currentGameState = gameState;
            this.showToast('游戏已保存', 'success');

        } catch (error) {
            this.showToast(`保存失败: ${error.message}`, 'error');
        } finally {
            this.showLoading(false);
        }
    }

    async showSaves() {
        this.showScreen('saves');
        await this.loadSavesList();
    }

    hideSaves() {
        if (this.currentGameId) {
            this.showScreen('game');
        } else {
            this.showScreen('start');
        }
    }

    async loadSavesList() {
        this.elements.savesList.innerHTML = '<p class="loading-text">加载中...</p>';

        try {
            const response = await this.apiRequest('/list', 'GET');
            const games = response.games || [];

            if (games.length === 0) {
                this.elements.savesList.innerHTML = `
                    <div class="empty-saves">
                        <p>暂无存档</p>
                        <p style="margin-top: 0.5rem; font-size: 0.9rem;">点击"新游戏"开始你的冒险</p>
                    </div>
                `;
                return;
            }

            this.elements.savesList.innerHTML = '';
            games.forEach(game => {
                const saveItem = document.createElement('div');
                saveItem.className = 'save-item';
                
                const playerName = game.player_name || '匿名玩家';
                const statusClass = game.game_over ? 'ended' : 'active';
                const statusText = game.game_over ? '已结束' : '进行中';
                
                const updatedAt = new Date(game.updated_at);
                const formattedDate = updatedAt.toLocaleString('zh-CN', {
                    year: 'numeric',
                    month: '2-digit',
                    day: '2-digit',
                    hour: '2-digit',
                    minute: '2-digit'
                });

                saveItem.innerHTML = `
                    <div class="save-info">
                        <h3>${playerName} <span class="save-status ${statusClass}">${statusText}</span></h3>
                        <p>游戏ID: ${game.game_id} | 更新时间: ${formattedDate}</p>
                    </div>
                    <div class="save-actions">
                        <button class="btn btn-small btn-primary" data-action="load" data-id="${game.game_id}">加载</button>
                        <button class="btn btn-small btn-danger" data-action="delete" data-id="${game.game_id}">删除</button>
                    </div>
                `;

                this.elements.savesList.appendChild(saveItem);
            });

            this.elements.savesList.querySelectorAll('[data-action="load"]').forEach(btn => {
                btn.addEventListener('click', () => {
                    const gameId = btn.dataset.id;
                    this.loadGame(gameId);
                });
            });

            this.elements.savesList.querySelectorAll('[data-action="delete"]').forEach(btn => {
                btn.addEventListener('click', () => {
                    const gameId = btn.dataset.id;
                    this.deleteGame(gameId);
                });
            });

        } catch (error) {
            this.elements.savesList.innerHTML = `
                <div class="empty-saves">
                    <p style="color: var(--danger);">加载存档列表失败</p>
                    <p style="margin-top: 0.5rem; font-size: 0.9rem;">${error.message}</p>
                </div>
            `;
        }
    }

    async loadGame(gameId) {
        try {
            const gameState = await this.apiRequest(`/${gameId}`, 'GET');
            
            this.currentGameId = gameState.game_id;
            this.currentGameState = gameState;

            this.updateGameUI(gameState);
            this.showScreen('game');
            this.showToast('游戏加载成功！', 'success');

        } catch (error) {
            this.showToast(`加载游戏失败: ${error.message}`, 'error');
        }
    }

    async deleteGame(gameId) {
        if (!confirm('确定要删除这个存档吗？此操作不可撤销。')) {
            return;
        }

        try {
            await this.apiRequest(`/${gameId}`, 'DELETE');
            
            if (this.currentGameId === gameId) {
                this.currentGameId = null;
                this.currentGameState = null;
                this.showScreen('start');
            }

            await this.loadSavesList();
            this.showToast('存档已删除', 'success');

        } catch (error) {
            this.showToast(`删除存档失败: ${error.message}`, 'error');
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.gameApp = new GameApp();
});
