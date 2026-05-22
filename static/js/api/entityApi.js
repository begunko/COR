/**
 * ============================================================================
 * ФАЙЛ: static/js/api/entityApi.js
 * ============================================================================
 * ПРАВИЛА РАЗРАБОТКИ ДЛЯ ЭТОГО ФАЙЛА
 * ============================================================================
 * 1. НИКАКОЙ бизнес-логики — только HTTP-запросы
 * 2. НЕ ЗНАЕТ про типы сущностей
 * 3. Принимает URL и payload — возвращает данные
 * ============================================================================
 */

export async function loadEntity(url) {
    try {
        const response = await fetch(url);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (err) {
        console.error(`❌ Ошибка загрузки:`, err.message);
        return null;
    }
}

export async function saveEntity(url, payload) {
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        const result = await response.json();
        if (!response.ok) return { status: 'error', error: result.error };
        return result;
    } catch (err) {
        console.error(`❌ Ошибка сохранения:`, err.message);
        return { status: 'error', error: err.message };
    }
}