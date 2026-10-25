# 🤖 Agent Instructions — Multi-Platform Freelance Job Discord Bot

> This file is the **rulebook for AI Agents** working on this repository.
> **READ THIS FILE FIRST before every single task.** Then follow the rules below.

---

## 1. Mandatory Reading Order

Before touching *any* code, config, or answer:

1. ⬅️ **READ `brain.md`** — the canonical project-knowledge file (architecture, multi-platform flows, directory structure, data contracts, and gotchas).
2. ⬅️ **READ `claude.md`** (this file) — the agent rulebook and platform addition blueprint.
3. Only then explore the actual source files for the task at hand.

> **🔍 EXPLORATION RULE:** For **every exploration task**, the agent MUST ground itself with
> **`brain.md`** as the starting map. Do not re-derive project structure from scratch;
> `brain.md` is the single source of truth for architecture.

> **📐 CONSISTENCY RULE:** If you find *any* mismatch between `brain.md` and the actual code,
> trust the **code**, fix `brain.md`, and note it in your task summary.

---

## 2. Project in One Line

A modular, multi-platform Discord bot system that polls freelancing platforms (Upwork, Guru, PeoplePerHour, etc.) for new jobs, de-duplicates and tracks updates via dedicated SQLite tables per platform, and posts rich embeds + detail threads to single dedicated channels (`#upwork`, `#guru`, etc.).

---

## 3. Architecture & File Structure Rule

The codebase is split into **Global Files** (in root & `utils/`) and **Platform-Specific Packages** (inside `{platform}/` folders):

```
E:\Upwork-Discord-Bot\
│
├── main.py                        # 🚀 Multi-platform CLI runner (--platform upwork / --platform all)
├── discord_bot.py                 # 🔄 Backward-compatible entry point
├── config.json                    # ⚙️ ROOT CENTRAL CONFIG: Single-point search keyword & intervals manager
├── sync_config.py                 # 🔄 Standalone CLI utility to sync root config.json to all platform configs
├── db.py                          # 🗄️ Global SQLite database layer (per-platform tables: upwork_jobs, guru_jobs)
├── logger.py                      # 📝 Global logging setup
├── monitor.py                     # 📊 Global Flask status dashboard (:5000/status) with port collision fallback
├── .env                           # 🔒 Global environment secrets (DISCORD_TOKEN, platform tokens)
├── .env.example                   # 📄 Environment template
├── requirements.txt               # 📦 Global dependencies
├── ecosystem.config.js            # ⚙️ Production PM2 configuration for multi-cluster scaling (up to 30+ platforms)
├── brain.md                       # 🧠 Canonical project knowledge
├── claude.md                      # 🤖 Agent rulebook & platform guide (this file)
├── SCALING_STRATEGY.md            # 🚀 30+ platform scaling strategy & operational blueprint
├── LAPTOP_RUNNER_GUIDE.md         # 💻 Windows laptop 24/7 setup guide (sleep & lid close settings)
├── start_bot_resilient.bat        # 🛡️ Always-Alive Windows Watchdog (auto-reconnects on Wi-Fi loss/reboot)
├── install_laptop_autostart.bat   # ⚙️ 1-Click installer to auto-start bot when Windows turns on
├── jobs.db                        # 🗄️ SQLite database containing platform tables (WAL mode active)
│
├── utils/                         # 🧰 Global shared utilities
│   ├── __init__.py
│   ├── discord_helpers.py         #   Shared Discord utilities (send_with_retry, split_message, get_or_create_platform_channel)
│   ├── job_filter.py              #   🛡️ Centralized freelance quality filter (Budget <= 100, Intermediate, Verified, Proposals < 5)
│   ├── config_sync.py             #   🔄 Centralized config synchronization engine (propagates root config.json to all platforms)
│   ├── translator.py              #   🌐 Global auto-translation engine for foreign language posts (GTX + curl_cffi)
│   ├── browser_lock.py            #   🔒 Global mutex lock for headless Chromium/Selenium (keeps RAM < 1.5GB across 30+ platforms)
│   ├── scaling.py                 #   ⚡ Centralized scaling engine (startup stagger jitter, clusters, dynamic intervals)
│   └── resilience.py              #   🛡️ Network resilience engine (DNS probes, internet drop auto-pause & resume)
│
└── upwork/                        # 🏢 Upwork platform package
    ├── __init__.py                #   Package init & setup helper
    ├── config.py                  #   Upwork configs, queries, headers, env vars
    ├── config.json                #   Upwork tracked queries & single channel config (#upwork)
    ├── scraper.py                 #   Upwork GraphQL scraper & parser
    ├── auth_manager.py            #   Upwork Cloudflare bypass & Selenium session refresh
    ├── poller.py                  #   Upwork polling loop (posts to #upwork, saves to upwork_jobs, syncs to SEO bot)
    ├── seo_sync.py                #   Upwork-SEO-Bot sync (inserts Python & Automation jobs into upwork_jobs.db)
    ├── formatter.py               #   Upwork embed and detail thread formatter
    └── commands.py                #   Upwork slash commands (/add_tracker, /delete_tracker, /list_trackers)
```

### Core Architecture Rules:
1. **Global files live in root or `utils/`**: Anything that serves all platforms (logging, database engine, Flask dashboard, Discord retry helpers, runner CLI) remains at root.
2. **Platform-specific files live inside `{platform}/`**: Every platform has its own folder containing its config, scraper, poller, formatter, and slash commands.
3. **Single Channel Per Platform**: All jobs from any given platform (regardless of keyword/query) are sent to a single dedicated channel named after that platform (e.g. `#upwork`, `#guru`, `#peopleperhour`). The matched keyword is tagged in the job embed.
4. **Dedicated DB Table Per Platform**: Every platform has its own table in `jobs.db` (`{platform}_jobs`), preventing cross-platform collision.
5. **No Selenium Private Job Verification**: Upwork private job inspection via Selenium has been removed. Listings are processed and de-duplicated directly via content hashing (`sha256` of `title|description|budget`).
6. **Centralized Job Quality Filter (`utils/job_filter.py`)**: All freelance platforms filter incoming jobs through `is_job_eligible` before broadcasting to Discord.
7. **Upwork Resilient Browser Fallback (`upwork/scraper.py`)**: When Upwork's direct GraphQL API returns 401/403 (due to Cloudflare bot protection), Upwork automatically uses an integrated headless browser search fallback (`fetch_jobs_via_browser`) under mutex lock to extract live job listings directly from Upwork's search page DOM.
8. **Foolproof Multi-Level Deduplication (`db.py`)**: Platforms check `is_job_duplicate(job_id, content_hash, platform)` to prevent duplicate Discord posts by both ID and content hash. Facebook tracking parameters (`notif_id`, `ref`, etc.) are stripped from URLs.
9. **Centralized Keyword Synchronization (`config.json` & `utils/config_sync.py`)**: The root `config.json` provides single-point management for search keywords across all platforms. Modifying `config.json` automatically synchronizes all platform `config.json` files on bot startup, via the 30-second hot-reload background watcher in `main.py`, or immediately via `python sync_config.py` / `python main.py --sync`. Platform-specific custom queries added directly to `{platform}/config.json` are preserved across restarts and sync cycles via persistent hash tracking and smart merging.

---

## 4. Mandatory Freelance Job Requirements & Quality Filters (All Current & Future 30+ Platforms)

Before ANY freelance job is sent to Discord, it MUST satisfy **ALL COMPULSORY FIELDS & CRITERIA** evaluated via `utils.job_filter.is_job_eligible(job, platform)`:

1. 💰 **Budget <= 100**: The numeric value of the job budget / rate ceiling must be `<= 100` (e.g., `$50`, `$15-$45/hr`, `£80`, `$100`, `Menos de USD 50`). Projects with budget `> 100`, or where budget is missing/negotiable ("A combinar", "Negotiable"), **MUST be ignored**.
2. 📬 **Proposals < 5**: The project must have strictly fewer than 5 proposals / bids / quotes / applicants (`0`, `1`, `2`, `3`, or `4`). Jobs with 5 or more proposals **MUST be ignored**.
3. 🎯 **Skill Level == Intermediate**: The required experience / skill level must be Intermediate (`intermediate`, `intermediário`, `intermedio`, `mid-level`, `pleno`). Jobs for Entry Level / Beginners or Experts / Seniors **MUST be ignored**.
4. 💳 **Client Payment Verified**: The client must have a verified payment method or pre-funded deposit on file (`payment_verified == True`, `isPreFundedJob == True`, or escrow/deposit). Unverified clients **MUST be ignored**.
5. 👤 **Client Information Present**: Client details (location/country, client name, spend history, rating, or verification) must be known and non-empty.
6. 📝 **Full Description Present**: A complete, substantive project description (>= 20 characters, not placeholder) must be present.

### Compulsory Discord Data Transmission Rule:
- 📢 **Every single piece of data provided by the platform MUST be forwarded to Discord**:
  - **Discord Embed**: Prominently shows `💰 Budget`, `📬 Proposals`, `🎯 Skill Level`, `👤 Client Info` (Location/Country + Verification badge), `Exact & Relative Posted Time`, `🏷️ Keyword Tag`, and `🛠️ Skills / Category`.
  - **Detail Discussion Thread**: Automatically created under every job post, contains the **Full Job Description (100% complete, UNTRUNCATED)** chunked cleanly via `utils.discord_helpers.split_message`, **Complete Client Details** (Name, Country, Spent, Rating, Reviews, Payment status), and **Full Job Specifications** (Budget, Type, Duration, Skills, URL). Detail threads are auto-archived immediately upon delivery via `archive_thread_safely` so they do not count against Discord's 1,000 active thread limit (`160006`).

### Critical Platform Rules:
- 🔒 **ALL CHECKS MANDATORY**: Every check must evaluate to `True`. If even one check fails, the job **MUST be ignored** and never sent to Discord.
- 🚫 **EXCLUDED PLATFORMS**: These freelance filters apply **ONLY to freelance job marketplaces**. They do **NOT** apply to social post extraction platforms (`facebook` and `threads`), where raw community posts are monitored.
- 🔑 **SEARCH QUERIES**: Managed centrally via root `config.json` or customized per-platform in `{platform}/config.json`. Custom queries are preserved across restarts and sync cycles.


---

## 5. Blueprint: How to Add a New Freelancing Platform (e.g. Guru, PeoplePerHour)

When it is time to add another freelancing platform, follow this exact step-by-step checklist:

### Step 1: Create Platform Directory
Create a new folder in the root named after the platform: `{platform}/` (e.g. `guru/` or `peopleperhour/`).

### Step 2: Create `{platform}/config.json`
Configure the dedicated channel name and the single tracked search query `"automation"`:
```json
{
    "channel_name": "{platform}",
    "channel_id": "",
    "tracked_queries": [
        { "query": "automation", "label": "Automation" }
    ],
    "fetch_interval": 600,
    "jobs_per_page": 20
}
```

### Step 3: Create `{platform}/config.py`
Load environment variables from root `.env` (e.g. `{PLATFORM}_API_KEY` or credentials), read `{platform}/config.json`, and define tracker mutation functions (`add_new_tracker`, `remove_tracker_by_label`, `set_channel_id`).

### Step 4: Create `{platform}/scraper.py`
Implement the platform's HTTP client or scraper:
- Method `fetch_jobs(query: str) -> list[dict]`
- Ensure `parse_job(raw)` normalizes data into standard dictionary keys:
  `job_id, title, description, budget, skills, posted_time, proposals_count, payment_verified, experience_level` (plus platform specifics like `url`).

### Step 5: Create `{platform}/formatter.py`
Build the Discord presentation:
- `format_job_message(job, details, is_updated, query_label) -> (content, discord.Embed)`
- `format_thread_details(details, job) -> str`
- Include the platform brand color and the matched keyword tag.

### Step 6: Create `{platform}/poller.py`
Implement a `commands.Cog` polling loop:
- In `poll_platform()`, resolve/create the single dedicated channel using:
  `channel = await get_or_create_platform_channel(bot, platform_name="{platform}", preferred_channel_id=CHANNEL_ID, save_id_callback=set_channel_id)`
- Compute content hash: `hashlib.sha256(f"{title}|{description}|{budget}".encode("utf-8")).hexdigest()`.
- Check de-duplication: `db.get_job_hash(job_id, query, platform="{platform}")`.
- Save job to SQLite: `db.save_job(job, query, current_hash, platform="{platform}")`.
- **Apply Freelance Job Filter**:
  ```python
  from utils.job_filter import is_job_eligible

  eligible, reason = is_job_eligible(job, platform="{platform}")
  if not eligible:
      logger.info(f"[{platform.upper()}] ⏭️ Ignored job '{job_id}' ({reason})")
      continue
  ```
- **Apply Scaling Startup Stagger (MANDATORY)**:
  ```python
  from utils.scaling import wait_for_platform_stagger

  @poll_{platform}.before_loop
  async def before_poll(self):
      await self.bot.wait_until_ready()
      await wait_for_platform_stagger(self.bot, platform_name="{platform}")
  ```
  *(This automatically slots the new platform into the 20-second startup stagger schedule, preventing network spikes and API rate limit storms across 30+ platforms).*
- **Apply Loop Resilience & Network Pause (MANDATORY)**:
  ```python
  from utils.resilience import wait_for_internet_connection, handle_loop_exception

  # In fetch try/except:
  except Exception as e:
      logger.warning(f"[{platform.upper()}] ⚠️ Fetch error: {e}")
      await wait_for_internet_connection(check_interval=10.0)
      continue

  # Loop error handler at bottom of Cog:
  @poll_{platform}.error
  async def on_poll_error(self, error):
      await handle_loop_exception("{platform}", error, self.poll_{platform})
  ```
- Post to `channel` using `send_with_retry` and create a details thread.

### Step 7: Create `{platform}/commands.py` (Optional)
Implement platform-specific slash commands (e.g. `/{platform}_add_tracker`, `/{platform}_delete_tracker`, `/{platform}_list_trackers`).

### Step 8: Create `{platform}/__init__.py`
Export setup helper:
```python
async def setup_{platform}(bot):
    await bot.add_cog({Platform}Commands(bot))
    await bot.add_cog({Platform}Poller(bot))
```

### Step 9: Register in `main.py`
In `main.py`, add the platform to `AVAILABLE_PLATFORMS`:
```python
AVAILABLE_PLATFORMS["{platform}"] = {
    "name": "{Platform}",
    "setup": lambda bot: _setup_{platform}_platform(bot),
}
```
When `main.py` boots, `db.init_db("{platform}")` automatically creates the `{platform}_jobs` SQLite table with WAL mode concurrency, and `utils.scaling` automatically registers it for staggered execution.

---

## 6. Execution Modes

You can run platforms in any combination:

1. **Run a single platform**:
   ```powershell
   python main.py --platform upwork
   ```

2. **Run a specific cluster of platforms (Clustered Scaling)**:
   ```powershell
   # Cluster 1: upwork, guru, freelancer, peopleperhour, truelancer, 99freelas
   python main.py --cluster 1

   # Cluster 2: facebook, threads, workana, zinnhub
   python main.py --cluster 2
   ```

3. **Run custom subset of platforms (Comma-separated)**:
   ```powershell
   python main.py --platform upwork,guru,workana,zinnhub
   ```

4. **Run all platforms in parallel in a single process**:
   ```powershell
   python main.py --platform all
   # or
   python main.py --all
   ```

5. **Run in 24/7 Production via PM2**:
   ```bash
   pm2 start ecosystem.config.js
   pm2 save
   ```

6. **Run platforms in parallel across separate terminals**:
   - Terminal 1: `python main.py --platform upwork`
   - Terminal 2: `python main.py --platform guru`
   - Terminal 3: `python main.py --platform freelancer`
   - Terminal 4: `python main.py --platform peopleperhour`
   - Terminal 5: `python main.py --platform truelancer`
   - Terminal 6: `python main.py --platform facebook`
   - Terminal 7: `python main.py --platform 99freelas`
   - Terminal 8: `python main.py --platform threads`
   - Terminal 9: `python main.py --platform workana`
   - Terminal 10: `python main.py --platform zinnhub`
   - Terminal 11: `python main.py --platform devoffer`
   - Terminal 12: `python main.py --platform iworkfreelancer`
   - Terminal 13: `python main.py --platform freelancexchain`
   - Terminal 14: `python main.py --platform seemerce`
   - Terminal 15: `python main.py --platform tasklada`
   - Terminal 16: `python main.py --platform indeelancer`
   - Terminal 17: `python main.py --platform hourspent`
   - Terminal 18: `python main.py --platform freelancermap`
   - Terminal 19: `python main.py --platform 20pila`
   - Terminal 20: `python main.py --platform soyfreelancer`
   *(Port conflict on `:5000` is handled automatically by `monitor.py`)*

7. **Backward-compatible execution**:
   ```powershell
   python discord_bot.py
   ```

---

## 7. Verification Commands

```powershell
# Compile-check all Python files
python -m py_compile main.py discord_bot.py sync_config.py db.py logger.py monitor.py utils/discord_helpers.py utils/job_filter.py utils/config_sync.py utils/translator.py utils/browser_lock.py utils/scaling.py utils/resilience.py upwork/config.py upwork/scraper.py upwork/auth_manager.py upwork/formatter.py upwork/poller.py upwork/commands.py guru/config.py guru/scraper.py guru/formatter.py guru/poller.py guru/commands.py freelancer/config.py freelancer/scraper.py freelancer/formatter.py freelancer/poller.py freelancer/commands.py freelancer/__init__.py peopleperhour/config.py peopleperhour/scraper.py peopleperhour/formatter.py peopleperhour/poller.py peopleperhour/commands.py peopleperhour/__init__.py truelancer/config.py truelancer/scraper.py truelancer/formatter.py truelancer/poller.py truelancer/commands.py truelancer/__init__.py facebook/config.py facebook/email_listener.py facebook/formatter.py facebook/poller.py facebook/commands.py facebook/__init__.py 99freelas/config.py 99freelas/scraper.py 99freelas/formatter.py 99freelas/poller.py 99freelas/commands.py 99freelas/__init__.py threads/config.py threads/scraper.py threads/formatter.py threads/poller.py threads/commands.py threads/__init__.py workana/config.py workana/scraper.py workana/formatter.py workana/poller.py workana/commands.py workana/__init__.py zinnhub/config.py zinnhub/scraper.py zinnhub/formatter.py zinnhub/poller.py zinnhub/commands.py zinnhub/__init__.py devoffer/config.py devoffer/scraper.py devoffer/formatter.py devoffer/poller.py devoffer/commands.py devoffer/__init__.py iworkfreelancer/config.py iworkfreelancer/scraper.py iworkfreelancer/formatter.py iworkfreelancer/poller.py iworkfreelancer/commands.py iworkfreelancer/__init__.py freelancexchain/config.py freelancexchain/scraper.py freelancexchain/formatter.py freelancexchain/poller.py freelancexchain/commands.py freelancexchain/__init__.py seemerce/config.py seemerce/scraper.py seemerce/formatter.py seemerce/poller.py seemerce/commands.py seemerce/__init__.py tasklada/config.py tasklada/scraper.py tasklada/formatter.py tasklada/poller.py tasklada/commands.py tasklada/__init__.py indeelancer/config.py indeelancer/scraper.py indeelancer/formatter.py indeelancer/poller.py indeelancer/commands.py indeelancer/__init__.py hourspent/config.py hourspent/scraper.py hourspent/formatter.py hourspent/poller.py hourspent/commands.py hourspent/__init__.py freelancermap/config.py freelancermap/scraper.py freelancermap/formatter.py freelancermap/poller.py freelancermap/commands.py freelancermap/__init__.py 20pila/config.py 20pila/scraper.py 20pila/formatter.py 20pila/poller.py 20pila/commands.py 20pila/__init__.py



# Run filter tests
python -c "import sys; sys.path.insert(0, '.'); from utils.job_filter import is_job_eligible; ok, r = is_job_eligible({'budget':'50','proposals_count':'2','payment_verified':True,'experience_level':'Intermediate','client_location':'US','description':'Valid project description for testing automation.'}); print('Filter Test:', ok, r)"

# CLI help validation
python main.py --help

# Test database tables and migration
python -c "import db; print(db.get_all_job_counts())"
```

---

## 8. Git & Documentation Workflow (Mandatory Before Every Push)

Before running `git push` to GitHub:
1. 📝 **Update `README.md`**: Document any new platform capabilities, configuration options, timestamp formats, or CLI flags.
2. 🧠 **Update `brain.md`**: Keep canonical architecture and component status synchronized.
3. 🤖 **Update `claude.md`**: Ensure platform checklists and blueprints match current patterns.
4. 🧪 **Validate Python Code**: Run `python -m py_compile` across all files to ensure no syntax errors.
5. 🚀 **Commit & Push**: Stage changed files, create clean descriptive commits, and push to GitHub (`git push origin main`).

---

## 9. Final Checklist Before You Finish

- [ ] Read `claude.md` + `brain.md` before making edits
- [ ] No secrets exposed, logged, or committed in `.env`
- [ ] Platform code isolated in its `{platform}/` directory
- [ ] Each platform uses its dedicated single channel (`#{platform}`) and DB table (`{platform}_jobs`)
- [ ] Terminal logs clearly specify every step and prefix with `[{PLATFORM}]`
- [ ] Freelance jobs strictly pass all 4 filters (Budget <= 100, Intermediate level, Verified payment, Proposals < 5)
- [ ] Social platforms (Facebook, Threads) bypass freelance filtering
- [ ] Single query `"automation"` configured in all platforms' `config.json`
- [ ] `brain.md` and `claude.md` updated and kept in root
- [ ] **Always update `README.md` before pushing to GitHub**
- [ ] `python -m py_compile` passes cleanly
- [ ] Push verified changes to GitHub (`git push`)