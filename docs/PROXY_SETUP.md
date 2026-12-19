# Настройка собственного прокси на VPS

## Вариант 1: 3proxy (рекомендуется)

### Шаги:

1. **Подключись к VPS по SSH:**
   ```bash
   ssh root@your-vps-ip
   ```

2. **Скопируй скрипт на сервер:**
   ```bash
   # На локальной машине
   scp scripts/setup_proxy.sh root@your-vps-ip:/root/
   ```

3. **Запусти скрипт на VPS:**
   ```bash
   ssh root@your-vps-ip
   bash /root/setup_proxy.sh
   ```

4. **Настрой firewall (ufw):**
   ```bash
   ufw allow 3128/tcp
   ufw reload
   ```

5. **Или для iptables:**
   ```bash
   iptables -A INPUT -p tcp --dport 3128 -j ACCEPT
   iptables-save
   ```

### Использование:

Добавь в `.env`:
```bash
BUSFOR_PROXY=http://username:password@your-vps-ip:3128
```

### Проверка:

```bash
curl -x http://username:password@your-vps-ip:3128 https://api.ipify.org
# Должен вернуть IP твоего VPS
```

---

## Вариант 2: Python прокси (проще, но менее производительный)

### Шаги:

1. **Установи Python 3 на VPS:**
   ```bash
   apt-get update && apt-get install -y python3 python3-pip
   ```

2. **Скопируй скрипт:**
   ```bash
   scp scripts/setup_python_proxy.py root@your-vps-ip:/root/
   ```

3. **Запусти как systemd service:**
   ```bash
   # Создай /etc/systemd/system/python-proxy.service:
   ```

   ```ini
   [Unit]
   Description=Python HTTP Proxy
   After=network.target

   [Service]
   Type=simple
   User=root
   WorkingDirectory=/root
   ExecStart=/usr/bin/python3 /root/setup_python_proxy.py --port 3128 --user myuser --password mypass
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=multi-user.target
   ```

4. **Запусти:**
   ```bash
   systemctl daemon-reload
   systemctl enable python-proxy
   systemctl start python-proxy
   systemctl status python-proxy
   ```

---

## Вариант 3: Squid (мощный, но сложнее)

```bash
apt-get install -y squid

# Настрой /etc/squid/squid.conf:
http_port 3128
auth_param basic program /usr/lib/squid/basic_ncsa_auth /etc/squid/passwords
auth_param basic realm proxy
acl authenticated proxy_auth REQUIRED
http_access allow authenticated

# Создай пользователя:
htpasswd -c /etc/squid/passwords myuser

# Перезапусти:
systemctl restart squid
```

---

## Безопасность

1. **Используй сильный пароль**
2. **Ограничь доступ по IP (в 3proxy.cfg):**
   ```
   allow YOUR_IP * * 80-443,8080,3128
   deny * * *
   ```

3. **Настрой fail2ban для защиты от брутфорса:**
   ```bash
   apt-get install fail2ban
   ```

4. **Используй нестандартный порт** (не 3128, а например 23456)

---

## Мониторинг

### Логи 3proxy:
```bash
tail -f /usr/local/3proxy/logs/3proxy.log
```

### Статус:
```bash
systemctl status 3proxy
```

### Тест скорости:
```bash
time curl -x http://user:pass@your-vps:3128 https://busfor.by
```

---

## Troubleshooting

### Прокси не отвечает:
1. Проверь firewall: `ufw status` или `iptables -L`
2. Проверь что сервис запущен: `systemctl status 3proxy`
3. Проверь логи: `journalctl -u 3proxy -f`

### Connection refused:
- Убедись что прокси слушает на `0.0.0.0`, а не `127.0.0.1`
- Проверь что порт открыт: `netstat -tlnp | grep 3128`

### Authentication failed:
- Проверь формат в `.env`: `http://user:pass@host:port` (без пробелов)
- Проверь хеш пароля в `/usr/local/3proxy/conf/3proxy.cfg`

---

## Стоимость

ishosting.com VPS:
- Минимум: ~$5-10/месяц (1GB RAM, 1 CPU)
- Рекомендуется: ~$10-15/месяц (2GB RAM, 2 CPU)

Для парсинга busfor.by достаточно минимального VPS.
