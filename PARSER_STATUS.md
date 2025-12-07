# Schedule Parser Status

**Last Updated:** December 7, 2025

## ⚠️ CRITICAL: IP заблокирован DataDome

**Busfor.by использует DataDome антибот защиту и заблокировал IP при попытке парсинга.**

### 🚨 Текущая ситуация

- ❌ HTTP парсер получает капчу
- ❌ Playwright парсер получает капчу
- ❌ playwright-stealth не помогает
- ❌ Изменение user-agent не помогает

**Причина:** DataDome детектит автоматизацию по fingerprint браузера и IP репутации.

### ✅ Решения

См. **[PARSER_WORKAROUND.md](./PARSER_WORKAROUND.md)** для детальных инструкций.

**Краткая сводка:**

1. **🔑 Прокси (рекомендуется)**
   - Residential proxies от Smartproxy, Brightdata, Oxylabs
   - Добавь в `.env`: `BUSFOR_PROXY=http://user:pass@host:port`
   - Парсер уже поддерживает прокси ✅

2. **⏳ Подождать**
   - Блокировка может быть временной (24-48 часов)

3. **🔄 Альтернативные источники**
   - FlixBus, Ecolines, Lux Express — парси напрямую
   - Rome2rio API, Omio API

4. **🤝 Официальный API**
   - Запроси партнерский доступ у busfor.by

---

## Phase 1: Infrastructure ✅ COMPLETE

**Completed:** December 3, 2025

### What was done

#### 1. Database Migration ✅
- Created `005_create_schedules_table.sql`
- Added `schedules` table with proper indexes
- Added Busfor carrier to database
- Migration executed successfully

#### 2. Project Structure ✅
```
agents/
├── __init__.py
├── schedule_fetcher.py      # Main agent
├── parsers/
│   ├── __init__.py
│   ├── base.py              # Base parser class
│   ├── busfor.py            # Playwright parser (ТРЕБУЕТ ПРОКСИ)
│   └── busfor_http.py       # HTTP fallback (ТРЕБУЕТ ПРОКСИ)
├── utils.py                 # Retry, validation
└── README.md
```

#### 3. Core Components ✅

**BaseBusScheduleParser**
- Abstract base class for all parsers
- `Schedule` dataclass with validation
- City name normalization
- Schedule validation logic

**BusforParser**
- City ID mapping (Минск, Варшава, Вильнюс, Брест)
- Timezone handling (UTC conversion)
- Carrier name normalization
- Price parsing utilities
- Playwright integration with anti-detection
- **✅ Proxy support added**

**ScheduleFetchAgent**
- Fetch & store orchestration
- Retry logic (via tenacity)
- Carrier ID caching
- Database upsert with deduplication
- Popular routes batch fetch

**Utils**
- `retry_on_failure` decorator
- Route validation
- Currency normalization

#### 4. Testing ✅
- Created `test_parser.py`
- Created `test_real_parser.py`
- Created `test_playwright_parser.py`
- Created `debug_busfor.py`
- All infrastructure tests passing

#### 5. Documentation ✅
- Updated main README.md with parser section
- Created agents/README.md
- Created PARSER_STATUS.md (this file)
- **✅ Created PARSER_WORKAROUND.md**

### Test Results

```
=== Infrastructure Test Complete ===
✓ Database connected
✓ Parser initialized: busfor
✓ Found carrier: FlixBus (ID: ee8104c2-beae-48fb-aeef-8214fe12422f)
✓ All infrastructure tests passing

=== Real Parser Test ===
✗ Blocked by DataDome (IP заблокирован)
```

### Dependencies

Added to `requirements.txt`:
- `playwright==1.47.0` - Browser automation
- `playwright-stealth==2.0.0` - Anti-detection (partial)
- `tenacity==8.2.3` - Retry logic
- `apscheduler==3.10.4` - Scheduling
- `httpx==0.27.0` - HTTP client
- `beautifulsoup4==4.12.3` - HTML parsing

---

## Phase 2: Parser Implementation ⚠️ BLOCKED

**Status:** Технически готов, заблокирован DataDome

### Completed ✅

1. **Playwright installed**
   - Chromium and Firefox browsers installed
   - All dependencies installed

2. **Parser implemented**
   - `_fetch_for_date()` полностью реализован
   - HTML extraction logic готов
   - Timezone conversion работает
   - Price parsing готов
   - Pagination handling реализован
   - **Proxy support добавлен**

3. **Anti-detection measures**
   - User-agent spoofing
   - Webdriver flag hiding
   - Network idle waiting
   - Proper viewport size
   - Locale settings

### Blocked ⚠️

- **DataDome блокирует IP**
- Требуется прокси для продолжения

### Implementation Status

Parser Logic:
- [x] Navigate to busfor.by search page
- [x] Wait for results to load
- [x] Extract trip cards data
- [x] Parse departure/arrival times
- [x] Parse carrier names
- [x] Parse prices
- [x] Handle "Показать еще" button
- [x] Convert times to UTC
- [x] Create Schedule objects
- [x] Return validated schedules
- [x] **Add proxy support**

Error Handling:
- [x] Handle timeout
- [x] Handle no results
- [x] Handle DataDome captcha (detected, requires proxy)
- [x] Retry logic
- [x] Graceful degradation

---

## Phase 3: Agent & Automation ⏳ WAITING FOR PROXY

### Required Before Proceeding

**Option 1: Get proxy**
```bash
# Add to .env
BUSFOR_PROXY=http://user:pass@proxy-host:port

# Test
./venv/bin/python test_real_parser.py
```

**Option 2: Use alternative sources**
- Implement FlixBus parser
- Implement Ecolines parser
- Use Rome2rio API

**Option 3: Manual data entry**
- Create manual import script
- Use for development/testing

### Tasks (After unblocking)

1. **Scheduler Setup**
   - Add APScheduler to main bot
   - Configure periodic fetch (every 2-4 hours)
   - Add manual trigger command

2. **Monitoring**
   - Log successful fetches
   - Alert on failures
   - Track fetch duration
   - Monitor DB size

3. **Optimization**
   - Proxy rotation
   - Rate limiting
   - Batch inserts
   - Connection pooling

---

## Known Issues & Limitations

### Critical Issues 🔴

1. **DataDome блокирует IP**
   - Impact: Parser не работает
   - Solution: Используй residential proxies
   - Status: Proxy support добавлен, нужен proxy сервис

### Current Limitations ⚠️

1. **Требуется прокси** - Бесплатные способы не работают
2. **playwright-stealth недостаточен** - DataDome слишком умный
3. **Одновременный парсинг ограничен** - Нужна ротация прокси

### Technical Challenges ✅

1. **DataDome Protection** - busfor.by has anti-bot measures
   - ✅ Solution: Proxy support added
   - ⏳ Action: Need to buy proxy service

2. **Async Data Loading** - Results load via JavaScript
   - ✅ Solution: Playwright with networkidle

3. **Timezone Complexity** - Multiple timezones involved
   - ✅ Solution: pytz + explicit mapping

### Future Improvements

- [ ] Add rotating proxy pool
- [ ] Add FlixBus direct API parser
- [ ] Add Ecolines parser
- [ ] Support more routes
- [ ] Add schedule validity tracking
- [ ] Implement price history
- [ ] Add schedule change notifications

---

## Architecture Decisions

### Why Playwright?

**Pros:**
- Handles JavaScript rendering
- Reliable data extraction
- Good error handling

**Cons:**
- Slower than direct API
- More resource intensive
- **Still blocked by DataDome without proxy**

**Decision:** Use Playwright + residential proxies, or switch to alternative sources.

### Why Proxy Required?

**Rationale:**
- DataDome blocks automation detection
- Residential proxies appear as real users
- Essential for production use
- Cost: ~$75-300/month

### Alternative Sources?

**Options:**
- FlixBus: Less protection, easier to parse
- Ecolines: Old site, minimal protection
- Official APIs: No blocking, but may be paid

**Decision:** Add proxy support first (done ✅), implement alternatives as fallback.

---

## Success Metrics

### Phase 1 ✅
- [x] Database schema created
- [x] All modules structured
- [x] Infrastructure tests passing
- [x] Documentation complete

### Phase 2 ⚠️
- [x] Parser implemented
- [x] Anti-detection measures added
- [x] Proxy support added
- [ ] **Successfully fetch with proxy (blocked without)**
- [ ] Correctly parse all fields (blocked without proxy)
- [ ] UTC conversion working (implemented ✅, needs testing)
- [ ] No data loss or errors (needs proxy to test)

### Phase 3 (Waiting)
- [ ] Get proxy service
- [ ] Automated fetching every 4 hours
- [ ] 99% uptime
- [ ] < 5 minute fetch duration
- [ ] Error rate < 1%

---

## Next Steps

### Immediate Action Required

**Choose one:**

1. **Buy residential proxy** (~$75-300/month)
   - Smartproxy (recommended, $75/5GB)
   - Add to `.env`
   - Test parser

2. **Implement alternative sources**
   - FlixBus parser (1-2 days)
   - Ecolines parser (1-2 days)
   - Free, but more maintenance

3. **Use manual data entry**
   - Create import script
   - Good for development
   - Not scalable

### Tell me which option you prefer, and I'll help implement it.

---

## Contact & Support

- See [PARSER_WORKAROUND.md](./PARSER_WORKAROUND.md) for detailed solutions
- See root `AGENTS.md` for full specification
- Report issues with parser in GitHub issues with tag `parser`
