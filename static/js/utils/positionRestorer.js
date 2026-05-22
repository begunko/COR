// static/js/utils/positionRestorer.js
// Восстанавливает правильные позиции объектов в чанке

export function restorePositionsFromHistory(chunkId) {
    // Здесь нужна история позиций — либо из бэкапа, либо пересчёт
    // Если есть исходные данные — можно восстановить

    console.log('📍 Восстановление позиций для чанка:', chunkId);

    // Пример: разбросать объекты по кругу
    fetch(`/api/chunk/${chunkId}/load/`)
        .then(r => r.json())
        .then(data => {
            const objects = data.objects || {};
            const entries = Object.entries(objects);
            const radius = 8;

            entries.forEach(([id, obj], index) => {
                const angle = (index / entries.length) * Math.PI * 2;
                const x = Math.cos(angle) * radius;
                const z = Math.sin(angle) * radius;

                obj.position = { x, y: obj.position?.y || 0, z };

                console.log(`📦 ${obj.params?.geometry}: (${x.toFixed(1)}, ${obj.position?.y || 0}, ${z.toFixed(1)})`);
            });

            // Сохранить обратно
            fetch(`/api/chunk/${chunkId}/save/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ objects, chunk_type: 'full' })
            }).then(() => console.log('💾 Позиции сохранены'));
        });
}
