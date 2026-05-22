// static/js/utils/assetFixer.js
// ВРЕМЕННЫЙ скрипт для восстановления испорченных ассетов
// Запускать в консоли браузера

export async function scanAndFixAssets() {
    console.log('🔍 Сканирую ассеты на предмет неправильной геометрии...');

    const response = await fetch('/api/v1/assets/');
    const data = await response.json();
    const assets = data.assets || [];

    let fixed = 0;
    let total = 0;

    for (const asset of assets) {
        total++;
        let needSave = false;
        const children = asset.data?.children || [];

        for (const child of children) {
            // Проверяем, не потерялись ли параметры
            if (child.geometry === 'BoxGeometry') {
                // Если есть scale и scale[0] !== scale[1] — возможно, это цилиндр или сфера
                if (child.scale && child.scale[0] !== child.scale[1]) {
                    // Высокий и тонкий → цилиндр
                    if (child.scale[0] < child.scale[1] * 0.5) {
                        console.log(`🔄 Фикс: ${asset.name} — меняю Box на Cylinder`);
                        child.geometry = 'CylinderGeometry';
                        needSave = true;
                    }
                }
                // Если scale похож на сферу (все стороны равны)
                if (child.scale && child.scale[0] === child.scale[1] && child.scale[1] === child.scale[2]) {
                    console.log(`🔄 Фикс: ${asset.name} — меняю Box на Sphere`);
                    child.geometry = 'SphereGeometry';
                    needSave = true;
                }
            }
        }

        if (needSave) {
            const saveResponse = await fetch(`/api/v1/assets/${asset.id}/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name: asset.name,
                    description: asset.description,
                    data: asset.data
                })
            });
            if (saveResponse.ok) {
                fixed++;
                console.log(`✅ Исправлен: ${asset.name}`);
            }
        }
    }

    console.log(`📊 Готово! Проверено: ${total}, Исправлено: ${fixed}`);
    return { total, fixed };
}

// Запуск в консоли: scanAndFixAssets()