# Решение проблемы с блокировкой busfor.by

## Проблема

Busfor.by использует **DataDome** — продвинутую антибот систему, которая блокирует автоматический скрапинг.

Твой IP заблокирован и получаешь капчу при попытке доступа.

---

## Решения

### ✅ Вариант 1: Использовать прокси (рекомендуется)

Парсер теперь поддерживает прокси. Установи переменную окружения:

```bash
export BUSFOR_PROXY="http://user:pass@proxy-host:port"
```

Или в `.env`:
```
BUSFOR_PROXY=http://user:pass@proxy-host:port
```

**Где взять прокси:**

1. **Residential proxies** (лучше для обхода DataDome):
   - https://brightdata.com (~$500/month, 20GB)
   - https://oxylabs.io (~$300/month, high quality)
   - https://smartproxy.com (~$75/month, 5GB)

2. **Datacenter proxies** (дешевле, но менее надежны):
   - https://proxy6.net (от $1.77/IP/месяц)
   - https://webshare.io (10 бесплатных, потом от $2.99/100 IP)

3. **Rotating proxies** (автоматическая ротация):
   - https://soax.com
   - https://geonode.com (бесплатные proxies, но медленные)

**Тест с прокси:**

```python
from agents.parsers.busfor import BusforParser

parser = BusforParser(proxy="http://user:pass@host:port")
# или через env: BUSFOR_PROXY
```

---

### ✅ Вариант 2: Подождать

Блокировка может быть временной (24-48 часов). Попробуй через день.

---

### ✅ Вариант 3: Использовать VPN

Быстрое решение для тестирования:

```bash
# Установи VPN (например, Windscribe, ProtonVPN)
# Подключись к серверу в Европе (Польша, Германия)
# Запусти парсер снова
```

Но для продакшена VPN не подойдет — нужны прокси.

---

### ✅ Вариант 4: Альтернативные источники данных

#### A. Парсить сайты перевозчиков напрямую

Busfor — агрегатор. Можно парсить напрямую:

1. **FlixBus** — https://flixbus.com
   - Есть неофициальное API
   - Меньше защиты

2. **Ecolines** — https://ecolines.net
   - Старый сайт, легче парсить

3. **Lux Express** — https://luxexpress.eu
   - API доступен через DevTools

4. **Simple Express** — https://simpleexpress.eu

#### B. Использовать открытые транспортные API

1. **Rome2rio API** — https://www.rome2rio.com/api
   - Платный, но официальный
   - Покрывает все маршруты

2. **Omio (GoEuro)** — https://www.omio.com
   - Есть партнерская программа
   - API доступен для партнеров

#### C. Контактировать busfor.by для официального API

Написать на [email protected] и запросить партнерский доступ.

---

## Следующие шаги

### Если используешь прокси:

1. Купи residential proxy (рекомендую Smartproxy — баланс цена/качество)
2. Добавь в `.env`:
   ```
   BUSFOR_PROXY=http://user:pass@gate.smartproxy.com:10000
   ```
3. Запусти тест:
   ```bash
   ./venv/bin/python test_playwright_parser.py
   ```

### Если используешь альтернативные источники:

Напиши мне какой перевозчик/API тебя интересует, и я создам парсер.

### Временное решение:

Пока парсер не работает, можешь вручную загрузить расписания в БД:

```bash
./venv/bin/python scripts/manual_schedule_import.py
```

(Создам этот скрипт, если нужно)

---

## Технические детали

### Что изменилось в парсере:

- ✅ Добавлена поддержка прокси
- ✅ Anti-detection: скрываем webdriver flag
- ✅ Правильные user-agent и headers
- ✅ networkidle waiting

### Что не помогает против DataDome:

- ❌ playwright-stealth — недостаточно
- ❌ Смена user-agent — детектит по fingerprint
- ❌ Headless vs headed — всё равно блокирует
- ❌ Задержки между запросами — IP уже в блеклисте

### Что работает:

- ✅ Residential proxies + ротация IP
- ✅ Прямые API перевозчиков
- ✅ Официальный partnership с busfor.by

---

## Рекомендации

**Для production:**

1. Используй **residential proxies** с автоматической ротацией
2. Добавь задержки между запросами (5-10 сек)
3. Парсь не чаще 1 раза в 4 часа для каждого маршрута
4. Логируй ошибки и переключайся на fallback источники

**Для development:**

1. Используй бесплатные прокси (webshare.io — 10 бесплатных)
2. Или парси альтернативные источники (FlixBus, Ecolines)
3. Или загружай данные вручную для тестирования

---

## Нужна помощь?

Скажи какой вариант выбираешь, и я помогу настроить.

