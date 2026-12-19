# Деплой прокси на ishosting VPS

## Быстрый старт

### Вариант 1: Автоматический деплой (рекомендуется)

```bash
# 3proxy (быстрый, легкий)
./scripts/deploy_proxy.sh 3proxy YOUR_VPS_IP root your_proxy_password

# Или Python прокси (проще, но медленнее)
./scripts/deploy_proxy.sh python YOUR_VPS_IP root your_proxy_password
```

Скрипт автоматически:
- Скопирует файлы на VPS
- Установит и настроит прокси
- Настроит firewall
- Запустит сервис
- Покажет URL для использования

### Вариант 2: Ручной деплой

#### 3proxy

```bash
# 1. Скопируй скрипт
scp scripts/setup_proxy.sh root@YOUR_VPS_IP:/root/

# 2. Подключись к VPS
ssh root@YOUR_VPS_IP

# 3. Запусти установку
bash /root/setup_proxy.sh

# 4. Настрой firewall
ufw allow 3128/tcp
ufw reload
```

#### Python прокси

```bash
# 1. Скопируй файлы
scp scripts/setup_python_proxy.py root@YOUR_VPS_IP:/root/
scp scripts/deploy_python_proxy.sh root@YOUR_VPS_IP:/root/

# 2. Подключись к VPS
ssh root@YOUR_VPS_IP

# 3. Запусти установку
PROXY_PASSWORD=your_password bash /root/deploy_python_proxy.sh
```

## После деплоя

### 1. Получи URL прокси

```bash
# На VPS
curl -s ifconfig.me  # Получи IP
```

### 2. Добавь в .env

```bash
BUSFOR_PROXY=http://username:password@VPS_IP:3128
```

### 3. Проверь работу

```bash
# Тест прокси
curl -x http://username:password@VPS_IP:3128 https://api.ipify.org
# Должен вернуть IP твоего VPS

# Тест с парсером
python test_gimmeproxy.py  # Использует BUSFOR_PROXY из .env
```

## Мониторинг

### 3proxy

```bash
# Логи
tail -f /usr/local/3proxy/logs/3proxy.log

# Статус
systemctl status 3proxy

# Перезапуск
systemctl restart 3proxy
```

### Python прокси

```bash
# Логи
journalctl -u python-proxy -f

# Статус
systemctl status python-proxy

# Перезапуск
systemctl restart python-proxy
```

## Troubleshooting

### Прокси не отвечает

1. **Проверь firewall:**
   ```bash
   ufw status
   # или
   iptables -L -n | grep 3128
   ```

2. **Проверь что сервис запущен:**
   ```bash
   systemctl status 3proxy  # или python-proxy
   ```

3. **Проверь что порт слушается:**
   ```bash
   netstat -tlnp | grep 3128
   # или
   ss -tlnp | grep 3128
   ```

4. **Проверь логи:**
   ```bash
   journalctl -u 3proxy -n 50  # или python-proxy
   ```

### Connection refused

- Убедись что прокси слушает на `0.0.0.0`, а не `127.0.0.1`
- Проверь firewall правила
- Проверь что порт не занят другим процессом

### Authentication failed

- Проверь формат в `.env`: `http://user:pass@host:port` (без пробелов)
- Для 3proxy: проверь хеш пароля в `/usr/local/3proxy/conf/3proxy.cfg`
- Для Python: проверь что пароль правильный в systemd service

### HTTPS не работает

- Убедись что Python прокси поддерживает CONNECT (должен быть в коде)
- Проверь что Playwright использует правильный формат прокси

## Безопасность

1. **Используй сильный пароль** (минимум 16 символов)
2. **Ограничь доступ по IP** (в 3proxy.cfg):
   ```
   allow YOUR_IP * * 80-443,8080,3128
   deny * * *
   ```
3. **Настрой fail2ban:**
   ```bash
   apt-get install fail2ban
   ```
4. **Используй нестандартный порт** (не 3128, а например 23456)

## Сравнение вариантов

| Параметр | 3proxy | Python |
|----------|--------|--------|
| Скорость | ⚡⚡⚡ Быстрый | ⚡ Средний |
| Память | 💾 Низкое | 💾💾 Среднее |
| Установка | 🔧 Компиляция | ✅ Простая |
| Поддержка HTTPS | ✅ Да | ✅ Да |
| Рекомендация | ✅ Для продакшена | ✅ Для тестов |

## Обновление

### 3proxy

```bash
# На VPS
systemctl stop 3proxy
# Обнови конфиг /usr/local/3proxy/conf/3proxy.cfg
systemctl start 3proxy
```

### Python прокси

```bash
# На локальной машине
scp scripts/setup_python_proxy.py root@VPS_IP:/root/

# На VPS
systemctl restart python-proxy
```
