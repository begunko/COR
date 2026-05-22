/**
 * ============================================================================
 * ФАЙЛ: static/js/core/WebSocketClient.js
 * ============================================================================
 * WebSocket КЛИЕНТ С АВТО-ПЕРЕПОДКЛЮЧЕНИЕМ
 * ============================================================================
 * 
 * ЗАЧЕМ ЭТОТ ФАЙЛ:
 *   - Управление WebSocket соединением
 *   - Автоматическое переподключение при обрыве
 *   - Обработка входящих/исходящих сообщений
 *   - Изоляция от низкоуровневых деталей WebSocket API
 * 
 * ПОЧЕМУ ОН УСТРОЕН ТАК:
 *   - Принимает URL и обработчики событий
 *   - Автоматически переподключается каждые 2 секунды при обрыве
 *   - Все сообщения автоматически парсятся из JSON
 *   - Отправка автоматически сериализует в JSON
 * 
 * ОТКУДА БЕРЁТ URL:
 *   - Из Config.wsUrl
 * 
 * КУДА ИДУТ СОБЫТИЯ:
 *   - В SyncManager, который обрабатывает welcome/object_created/object_updated
 * ============================================================================
 */

/**
 * ПРАВИЛА РАЗРАБОТКИ ДЛЯ ЭТОГО ФАЙЛА
 * ============================================================================
 * 1. НИКАКОЙ бизнес-логики — только управление соединением
 * 2. НЕ знает про типы сообщений — просто передаёт их в handlers
 * 3. Переподключение — ТОЛЬКО здесь, не во внешних модулях
 * 4. Все сообщения — JSON, никакого raw text
 * ============================================================================
 */

export class WebSocketClient {
    /**
     * @param {string} url - WebSocket URL (например, ws://localhost:8000/ws/chunk/123/)
     * @param {Object} handlers - Обработчики событий
     * @param {Function} [handlers.onOpen] - Вызывается при открытии соединения
     * @param {Function} [handlers.onMessage] - Вызывается для каждого сообщения (получает parsed JSON)
     * @param {Function} [handlers.onClose] - Вызывается при закрытии
     * @param {Function} [handlers.onError] - Вызывается при ошибке
     * @param {number} [reconnectDelay=2000] - Задержка перед переподключением (мс)
     */
    constructor(url, handlers = {}, reconnectDelay = 2000) {
        this.url = url;
        this.handlers = handlers;
        this.reconnectDelay = reconnectDelay;
        this.ws = null;
        this.shouldReconnect = true;
        this.reconnectTimeout = null;
    }

    /**
     * Установить соединение
     */
    connect() {
        // Очищаем таймер переподключения, если есть
        if (this.reconnectTimeout) {
            clearTimeout(this.reconnectTimeout);
            this.reconnectTimeout = null;
        }

        try {
            this.ws = new WebSocket(this.url);

            this.ws.onopen = () => {
                console.log('🔌 WebSocket connected to', this.url);
                if (this.handlers.onOpen) {
                    this.handlers.onOpen();
                }
            };

            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    if (this.handlers.onMessage) {
                        this.handlers.onMessage(data);
                    }
                } catch (err) {
                    console.error('❌ WebSocket: Ошибка парсинга сообщения:', err, event.data);
                }
            };

            this.ws.onclose = (event) => {
                console.log(`🔌 WebSocket disconnected (code: ${event.code}, reason: ${event.reason})`);
                if (this.handlers.onClose) {
                    this.handlers.onClose(event);
                }
                this._scheduleReconnect();
            };

            this.ws.onerror = (error) => {
                console.error('❌ WebSocket error:', error);
                if (this.handlers.onError) {
                    this.handlers.onError(error);
                }
            };
        } catch (err) {
            console.error('❌ WebSocket: Ошибка при создании соединения:', err);
            this._scheduleReconnect();
        }
    }

    /**
     * Отправить сообщение
     * @param {Object} data - Данные для отправки (будут сериализованы в JSON)
     * @returns {boolean} - true если отправлено, false если соединение закрыто
     */
    send(data) {
        if (this.isConnected()) {
            try {
                this.ws.send(JSON.stringify(data));
                return true;
            } catch (err) {
                console.error('❌ WebSocket: Ошибка при отправке:', err);
                return false;
            }
        }

        console.warn('⚠️ WebSocket: Не удалось отправить — соединение закрыто');
        return false;
    }

    /**
     * Проверить, активно ли соединение
     * @returns {boolean}
     */
    isConnected() {
        return this.ws && this.ws.readyState === WebSocket.OPEN;
    }

    /**
     * Закрыть соединение (без переподключения)
     */
    close() {
        this.shouldReconnect = false;
        if (this.reconnectTimeout) {
            clearTimeout(this.reconnectTimeout);
            this.reconnectTimeout = null;
        }
        if (this.ws && this.isConnected()) {
            this.ws.close();
        }
    }

    /**
     * Запланировать переподключение
     * @private
     */
    _scheduleReconnect() {
        if (!this.shouldReconnect) return;

        if (this.reconnectTimeout) {
            clearTimeout(this.reconnectTimeout);
        }

        this.reconnectTimeout = setTimeout(() => {
            console.log(`🔄 WebSocket: переподключение через ${this.reconnectDelay}ms...`);
            this.connect();
        }, this.reconnectDelay);
    }
}
