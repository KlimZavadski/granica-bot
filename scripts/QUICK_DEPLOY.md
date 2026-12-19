# Быстрый деплой прокси на ishosting

## Один командой

```bash
# 3proxy (рекомендуется - быстрый)
./scripts/deploy_proxy.sh 3proxy YOUR_VPS_IP root your_password

# Или Python прокси
./scripts/deploy_proxy.sh python YOUR_VPS_IP root your_password
```

Готово! Скрипт покажет URL для `.env`.

## Что нужно знать

1. **IP VPS** - найди в панели ishosting
2. **Пароль для прокси** - придумай сильный пароль
3. **SSH доступ** - должен быть настроен

## После деплоя

Добавь в `.env`:
```bash
BUSFOR_PROXY=http://root:your_password@YOUR_VPS_IP:3128
```

Проверь:
```bash
curl -x http://root:your_password@YOUR_VPS_IP:3128 https://api.ipify.org
```

## Если что-то пошло не так

См. `scripts/DEPLOY_PROXY.md` для детальной инструкции.
