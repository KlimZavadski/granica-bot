# Agents

Autonomous background agents for GranicaBot.

## Overview

Agents handle background processing tasks:
- Schedule fetching and parsing
- Analytics aggregation
- GPS inference
- Notifications
- Data integrity checks

See root `AGENTS.md` for full specification.

## Structure

```
agents/
├── __init__.py
├── schedule_fetcher.py      # Schedule Fetch Agent
├── parsers/
│   ├── __init__.py
│   ├── base.py              # Base parser class
│   └── busfor.py            # busfor.by parser
├── utils.py                 # Shared utilities
└── README.md                # This file
```

## Schedule Fetch Agent

### Purpose

Fetch bus schedules from external sources (busfor.by) and store in database.

### Usage

```python
from database.db import get_db
from agents.schedule_fetcher import ScheduleFetchAgent
from datetime import date

# Initialize
db = get_db()
agent = ScheduleFetchAgent(db)

# Fetch for specific route
count = await agent.fetch_and_store(
    origin="Минск",
    destination="Варшава",
    date_from=date.today(),
    source="busfor"
)

# Fetch popular routes
total = await agent.fetch_popular_routes(days_ahead=7)
```

### Adding New Parsers

1. Create parser class inheriting from `BaseBusScheduleParser`
2. Implement required methods:
   - `fetch_schedules()`
   - `normalize_carrier_name()`
3. Add to agent initialization:

```python
from agents.parsers.myparser import MyParser

agent = ScheduleFetchAgent(db, parsers=[BusforParser(), MyParser()])
```

## Testing

```bash
# Test infrastructure
python test_parser.py

# Run with logging
python test_parser.py 2>&1 | tee parser_test.log
```

## Setup

1. Run migration:
```bash
scripts/run_migration.sh database/migrations/005_create_schedules_table.sql
```

2. Install dependencies:
```bash
pip install -r requirements.txt
playwright install chromium
```

3. Configure (optional):
```python
# Custom retry settings
from agents.utils import retry_on_failure

@retry_on_failure(max_attempts=5)
async def my_fetch():
    ...
```

## Principles

All agents follow these rules:

1. **Deterministic** - Same input → same output
2. **UTC timestamps** - All times in UTC
3. **Idempotent** - Safe to re-run
4. **Graceful failure** - Log errors, never crash
5. **Data validation** - Validate before write
6. **No user data deletion** - Mark as anomalous instead

## Monitoring

Agents log to standard output with structured logging:

```
2025-12-02 10:15:23 - agents.schedule_fetcher - INFO - Fetching schedules: Минск → Варшава
2025-12-02 10:15:25 - agents.schedule_fetcher - INFO - Fetched 16 schedules from busfor
2025-12-02 10:15:26 - agents.schedule_fetcher - INFO - Saved 16 schedules to database
```

## Roadmap

- [ ] Implement Playwright scraping in busfor.py
- [ ] Add APScheduler for periodic runs
- [ ] Add GPS Inference Agent
- [ ] Add Analytics Aggregation Agent
- [ ] Add Alert Trigger Agent

## See Also

- Root `AGENTS.md` - Full agent specification
- `database/migrations/005_create_schedules_table.sql` - Database schema
- `test_parser.py` - Test script
