# Multi-Platform Freelance Job Discord Bot

An intelligent, modular, and fully automated Discord bot system that monitors freelance marketplaces and work communities (**Upwork**, **Guru**, **Freelancer.com**, **PeoplePerHour**, **Truelancer**, **Facebook Groups**, **99freelas**, **Threads**, **Workana**, **Zinn Hub**, **DevOffer**, **iWork Freelancer**, **FreelanceXchain**, **Seemerce**, and **TaskLada**) in real-time, de-duplicates job postings via SQLite content hashing, and forwards alerts into **dedicated single channels per platform** (`#upwork`, `#guru`, `#freelancer`, `#peopleperhour`, `#truelancer`, `#facebook`, `#99freelas`, `#threads`, `#workana`, `#zinnhub`, `#devoffer`, `#iworkfreelancer`, `#freelancexchain`, `#seemerce`, `#tasklada`) with rich embeds and detailed auto-created discussion threads.

---

## 🌟 Key Features

- **Multi-Platform Architecture:** Modular design where each platform is an isolated package (`upwork/`, `guru/`, `freelancer/`, `peopleperhour/`, `truelancer/`, `facebook/`, `99freelas/`, `threads/`, `workana/`, `zinnhub/`, `devoffer/`, `iworkfreelancer/`, `freelancexchain/`, `seemerce/`, `tasklada/`) with its own scraper/listener, poller, formatter, and configuration.
- **Dedicated Single Channels:** All jobs for a platform (across any tracked search query or keyword) are sent to a single dedicated channel (`#upwork`, `#guru`, `#freelancer`, `#peopleperhour`, `#truelancer`, `#facebook`, `#99freelas`, `#threads`, `#workana`, `#zinnhub`, `#devoffer`, `#iworkfreelancer`, `#freelancexchain`, `#seemerce`, `#tasklada`). The channel is automatically created in your Discord server if it does not already exist.
- **Isolated SQLite Storage:** Jobs are stored in platform-specific tables (`upwork_jobs`, `guru_jobs`, `freelancer_jobs`, `peopleperhour_jobs`, `truelancer_jobs`, `facebook_jobs`, `99freelas_jobs`, `threads_jobs`, `workana_jobs`, `zinnhub_jobs`, `devoffer_jobs`, `iworkfreelancer_jobs`, `freelancexchain_jobs`, `seemerce_jobs`, `tasklada_jobs`) in `jobs.db` using SHA-256 content hashes to prevent duplicate alerts.
- **Fast, Lightweight Polling:**
  - **Upwork:** GraphQL search API with automatic headless Selenium visitor token refresh when expired (401/403). Includes resilient headless browser search fallback to bypass Cloudflare Turnstile blocks directly from Upwork's search page DOM. Private job checking with Selenium has been removed for blazing-fast cycles.
  - **Guru:** Fast public HTTP scraping (`curl_cffi` + `BeautifulSoup`) requiring zero tokens, zero cookies, and zero Selenium. Supports multi-page pagination when `jobs_per_page > 20`.
  - **Freelancer.com:** High-speed REST API client querying active projects ordered by `time_submitted` (newest first). Zero tokens, zero cookies, zero Selenium.
  - **PeoplePerHour:** Direct SSR React state extraction (`window.PPHReact.initialState`) via `curl_cffi` (chrome124) with zero tokens, zero cookies, and zero Selenium. Automatically routes keyword searches to PeoplePerHour's `/freelance-{slug}-jobs?sort=latest` with multi-page pagination.
  - **Facebook Groups:** Direct, lightweight HTTP notification poller (`curl_cffi`) powered by session cookies (`c_user` & `xs`). Autonomously polls `facebook.com/notifications` feed headlessly in the background without needing Facebook or any browser open. Also supports optional fallback email notification listener (`imaplib`).
  - **99freelas:** Ultra-fast SSR HTML scraper (`curl_cffi` with Chrome 124 TLS impersonation) for Brazil's top freelance network. Extracts exact millisecond epoch timestamps (`cp-datetime`), experience levels, client details, and proposal counts with zero tokens, cookies, or Selenium.
  - **Threads:** High-speed Meta Threads search monitor extracting latest posts, author details, like counts, and direct links without requiring official API tokens.
  - **Workana:** High-speed native JSON search client (`&format=json` via `curl_cffi` Chrome 124) for Latin America's premier freelance network. Extracts client country, payment verification, proposal count, and budget with zero Selenium, zero tokens, and automatic Spanish/Portuguese-to-English translation.
  - **Zinn Hub:** High-speed project scraper (`curl_cffi` Chrome 124) for London-based digital freelance marketplace (`zinnhub.com`). Extracts exact USD budgets from `data-usd-cents`, proposal counts, standard tier experience levels, client details, and 100% untruncated project descriptions with zero tokens, zero cookies, and zero Selenium.
  - **DevOffer:** Direct high-speed REST API client for Google Cloud Firestore (`firestore.googleapis.com/v1/projects/devoffer-org`) via `curl_cffi` (Chrome 124 TLS). Extracts 100% untruncated project descriptions, exact budgets, application counts, client names, and locations with zero tokens, zero cookies, and zero Selenium.
  - **iWork Freelancer:** Direct high-speed REST API client (`server.iworkfreelancer.com/v1/search/jobs`) via `curl_cffi` (Chrome 124 TLS) for Nairobi-based African freelance network (`iworkfreelancer.com`). Extracts complete project descriptions, budgets, bid counts, client verification, and skill tags with zero tokens, zero cookies, and zero Selenium.
  - **FreelanceXchain:** Headless Chromium Web3 DOM scraper with global mutex lock protection. Extracts smart contract escrow projects, milestones, multi-token cryptocurrency budgets, and client verification.
  - **Seemerce:** Direct high-speed HTTP server-rendered card scraper (`curl_cffi` Chrome 124 TLS) for Iranian freelance marketplace (`seemerce.com/projects/`). Normalizes Persian numerals, converts Toman budgets, and auto-translates Persian titles and descriptions to English with zero Selenium.
  - **TaskLada:** Direct high-speed Yo!Gigs search AJAX API client (`curl_cffi` Chrome 124 TLS) for online freelance task marketplace (`www.tasklada.com/jobs`). Extracts full project descriptions, deadlines, client profiles, and Nigerian Naira (NGN/USD) budgets with zero tokens, zero cookies, and zero Selenium.
- **🛡️ Strict Quality & Budget Filtering (`utils/job_filter.py`):** Centralized validation engine that guarantees high-conversion, relevant freelance opportunities across all platforms. Every freelance job must satisfy ALL 4 strict conditions before being posted to Discord:
  1. **Budget <= 100:** Numeric budget ceiling must be `<= 100` (e.g. $50, $15-$45/hr, £80, $100, Menos de USD 50). Missing or > 100 budgets are ignored.
  2. **Skill Level == Intermediate:** Requires Intermediate experience (`intermediate`, `intermediário`, `intermedio`, `mid-level`, `pleno`). Entry-level and expert jobs are ignored.
  3. **Client Payment Verified:** Client must have a verified payment method or pre-funded deposit on file (`payment_verified == True`).
  4. **Proposals < 5:** Total proposals / bids / quotes / applicants must be strictly `< 5` (`0`, `1`, `2`, `3`, or `4`).
  *(Note: Social post extraction platforms like Facebook and Threads bypass this filter).*
- **⚙️ Centralized Search Keyword Management (`config.json` & `sync_config.py`):** Single root `config.json` where you update your searching keyword (e.g. `"search_keyword": "automation"`). Any change automatically synchronizes across all 12 platform `config.json` files on bot startup, dynamically via a 30-second hot-reload background watcher in `main.py`, or immediately via `python sync_config.py` / `python main.py --sync`.
- **🔑 Standardized Single Query Model:** Every platform maintains dedicated channels while tracking the unified query across all marketplaces.
- **🌐 Automatic Language Translation:** Integrated, zero-dependency translation engine (`utils/translator.py`) powered by `curl_cffi` with Chrome 124 TLS fingerprinting. Automatically detects posts written in foreign languages (Portuguese, Japanese, Spanish, etc.) and translates title + description into fluent English before dispatching to Discord, while providing a language indicator badge and original text preview in the discussion thread.
- **🚀 30+ Platform Scaling Engine (`utils/scaling.py` & `SCALING_STRATEGY.md`):** Built-in architecture designed to scale seamlessly to 30+ concurrent platforms on a modest 2 vCPU, 4 GB RAM VPS:
  - **Batch Polling Cadence:** 10–15 minute intervals (`fetch_interval: 600`) with 20 jobs per batch, keeping network activity down to ~2–3 requests/minute total.
  - **Automatic Startup Jitter (Anti-Thundering Herd):** Platforms automatically stagger their first loop by `index * 20s`, preventing simultaneous startup bursts.
  - **Lock-Free Database Concurrency:** SQLite in Write-Ahead Logging (`WAL`) mode with `NORMAL` synchrony and 30-second busy timeout.
  - **Global Browser Mutex (`utils/browser_lock.py`):** Ensures at most one headless Chromium/Selenium instance ever executes across all platforms, strictly capping RAM at < 1.5 GB.
  - **Clustered Execution & PM2:** Group platforms into isolated clusters (`--cluster 1..5`) or run 24/7 with auto-restarts via `ecosystem.config.js`.
- **Flexible Execution Modes:** Run a single platform, run clustered groups, run custom comma-separated platforms, or run all platforms together.
- **Interactive Discussion Threads:** Creates a thread under each posted job with full client statistics, budget information, full description, and direct apply links.

---

## 🏗️ Directory Structure

```
├── main.py                        # 🚀 Multi-platform CLI runner (--platform, --cluster, --all, --sync)
├── discord_bot.py                 # 🔄 Backward-compatible entry point
├── config.json                    # ⚙️ ROOT CENTRAL CONFIGURATION: Single-point search keyword manager
├── sync_config.py                 # 🔄 Standalone CLI utility to sync root config.json to all platforms
├── db.py                          # 🗄️ Multi-platform SQLite database (WAL mode, timeout=30.0)
├── logger.py                      # 📝 Global logging setup
├── monitor.py                     # 📊 Status dashboard (:5000/status) with port collision fallback
├── ecosystem.config.js            # ⚙️ PM2 production configuration for clustered scaling
├── SCALING_STRATEGY.md            # 🚀 Canonical 30+ platform scaling blueprint
├── LAPTOP_RUNNER_GUIDE.md         # 💻 Windows laptop 24/7 setup guide (sleep & lid close settings)
├── start_bot_resilient.bat        # 🛡️ Always-Alive Windows Watchdog (auto-reconnects on Wi-Fi loss/reboot)
├── install_laptop_autostart.bat   # ⚙️ 1-Click installer to auto-start bot when Windows turns on
├── requirements.txt               # 📦 Project dependencies
├── brain.md                       # 🧠 System architecture documentation
├── claude.md                      # 🤖 Agent rulebook & new platform addition blueprint
├── jobs.db                        # 🗄️ SQLite database containing platform tables
│
├── utils/                         # 🧰 Shared cross-platform utilities
│   ├── discord_helpers.py         #   Retry logic, message chunking, timestamp parsing, channel creation
│   ├── job_filter.py              #   🛡️ Centralized freelance quality filter (Budget <= 100, Intermediate, Verified, Proposals < 5)
│   ├── config_sync.py             #   🔄 Centralized configuration synchronization engine (syncs root config.json)
│   ├── translator.py              #   🌐 Auto-translation engine for foreign language posts (GTX + curl_cffi)
│   ├── browser_lock.py            #   🔒 Global mutex lock for headless Chromium/Selenium sessions
│   ├── scaling.py                 #   ⚡ Scaling helper (startup stagger, platform clusters, dynamic intervals)
│   ├── resilience.py              #   🛡️ Network resilience engine (DNS socket probes, internet drop auto-pause & resume)
│   └── formatter.py               #   Backward-compatible formatter shim
│
├── upwork/                        # 🏢 Upwork platform package
│   ├── config.json                #   Upwork tracked queries & channel settings
│   ├── config.py                  #   Upwork configuration loader
│   ├── scraper.py                 #   GraphQL scraper
│   ├── auth_manager.py            #   Cloudflare Turnstile bypass & visitor auth
│   ├── poller.py                  #   Upwork polling loop (posts to #upwork)
│   ├── formatter.py               #   Upwork rich embed and thread formatter
│   └── commands.py                #   Upwork slash commands (/add_tracker, /list_trackers)
│
├── guru/                          # 🏢 Guru platform package
│   ├── config.json                #   Guru tracked queries & channel settings
│   ├── config.py                  #   Guru configuration loader
│   ├── scraper.py                 #   Guru HTTP scraper (curl_cffi + BeautifulSoup)
│   ├── poller.py                  #   Guru polling loop (posts to #guru)
│   ├── formatter.py               #   Guru rich embed (Cyan) and thread formatter
│   └── commands.py                #   Guru slash commands (/guru_add_tracker, /guru_list_trackers)
│
├── freelancer/                    # 🏢 Freelancer.com platform package
│   ├── config.json                #   Freelancer tracked queries & channel settings
│   ├── config.py                  #   Freelancer configuration loader
│   ├── scraper.py                 #   Freelancer REST API client (active projects)
│   ├── poller.py                  #   Freelancer polling loop (posts to #freelancer)
│   ├── formatter.py               #   Freelancer rich embed (Blue) and thread formatter
│   └── commands.py                #   Freelancer slash commands (/freelancer_add_tracker, etc.)
│
├── peopleperhour/                 # 🏢 PeoplePerHour platform package
│   ├── config.json                #   PeoplePerHour tracked queries & channel settings
│   ├── config.py                  #   PeoplePerHour configuration loader
│   ├── scraper.py                 #   SSR React state scraper (curl_cffi)
│   ├── poller.py                  #   PeoplePerHour polling loop (posts to #peopleperhour)
│   ├── formatter.py               #   PeoplePerHour rich embed (Orange) and thread formatter
│   └── commands.py                #   PeoplePerHour slash commands (/pph_add_tracker, etc.)
│
├── truelancer/                    # 🏢 Truelancer platform package
│   ├── config.json                #   Truelancer tracked queries & channel settings
│   ├── config.py                  #   Truelancer configuration loader
│   ├── scraper.py                 #   Next.js __NEXT_DATA__ scraper (curl_cffi)
│   ├── poller.py                  #   Truelancer polling loop (posts to #truelancer)
│   ├── formatter.py               #   Truelancer rich embed (Sky Blue) and thread formatter
│   └── commands.py                #   Truelancer slash commands (/truelancer_add_tracker, etc.)
│
├── facebook/                      # 🏢 Facebook platform package
│   ├── config.json                #   Facebook tracked queries & channel settings
│   ├── config.py                  #   Facebook configuration loader
│   ├── scraper.py                 #   Direct HTTP notification scraper (canonical permalinks + full post content extraction)
│   ├── email_listener.py          #   IMAP notification listener (imaplib + BeautifulSoup)
│   ├── poller.py                  #   Facebook polling loop (posts to #facebook)
│   ├── formatter.py               #   Facebook rich embed (Facebook Blue) and thread formatter
│   └── commands.py                #   Facebook slash commands (/facebook_add_tracker, /facebook_status)
│
├── 99freelas/                     # 🏢 99freelas platform package
│   ├── config.json                #   99freelas tracked queries & channel settings
│   ├── config.py                  #   99freelas configuration loader
│   ├── scraper.py                 #   99freelas HTTP scraper (curl_cffi + BeautifulSoup)
│   ├── poller.py                  #   99freelas polling loop (posts to #99freelas)
│   ├── formatter.py               #   99freelas rich embed (Emerald Green) and thread formatter
│   └── commands.py                #   99freelas slash commands (/99freelas_add_tracker, etc.)
│
├── threads/                       # 🏢 Meta Threads platform package
│   ├── config.json                #   Threads tracked queries & channel settings (#threads)
│   ├── config.py                  #   Threads configuration loader
│   ├── scraper.py                 #   Threads HTTP scraper (curl_cffi Chrome 124 + Relay JSON parser)
│   ├── poller.py                  #   Threads polling loop (posts to #threads)
│   ├── formatter.py               #   Threads rich embed (Dark 0x101010) and thread formatter
│   └── commands.py                #   Threads slash commands (/threads_add_tracker, etc.)
│
├── workana/                       # 🏢 Workana platform package
│   ├── config.json                #   Workana tracked queries & channel settings (#workana)
│   ├── config.py                  #   Workana configuration loader
│   ├── scraper.py                 #   Workana native JSON scraper (curl_cffi Chrome 124)
│   ├── poller.py                  #   Workana polling loop (posts to #workana)
│   ├── formatter.py               #   Workana rich embed (Cyan) and thread formatter
│   └── commands.py                #   Workana slash commands (/workana_add_tracker, etc.)
│
├── zinnhub/                       # 🏢 Zinn Hub platform package
│   ├── config.json                #   Zinn Hub tracked queries & channel settings (#zinnhub)
│   ├── config.py                  #   Zinn Hub configuration loader
│   ├── scraper.py                 #   Zinn Hub HTTP scraper (curl_cffi Chrome 124 + BeautifulSoup)
│   ├── poller.py                  #   Zinn Hub polling loop (posts to #zinnhub)
│   ├── formatter.py               #   Zinn Hub rich embed (Indigo 0x6366F1) and thread formatter
│   └── commands.py                #   Zinn Hub slash commands (/zinnhub_add_tracker, etc.)
│
├── devoffer/                      # 🏢 DevOffer platform package
│   ├── config.json                #   DevOffer tracked queries & channel settings (#devoffer)
│   ├── config.py                  #   DevOffer configuration loader
│   ├── scraper.py                 #   DevOffer Firestore REST scraper (curl_cffi Chrome 124)
│   ├── poller.py                  #   DevOffer polling loop (posts to #devoffer)
│   ├── formatter.py               #   DevOffer rich embed (Amber 0xF59E0B) and thread formatter
│   └── commands.py                #   DevOffer slash commands (/devoffer_add_tracker, etc.)
│
└── iworkfreelancer/               # 🏢 iWork Freelancer platform package
    ├── config.json                #   iWork tracked queries & channel settings (#iworkfreelancer)
    ├── config.py                  #   iWork configuration loader
    ├── scraper.py                 #   iWork REST API scraper (server.iworkfreelancer.com)
    ├── poller.py                  #   iWork polling loop (posts to #iworkfreelancer)
    ├── formatter.py               #   iWork rich embed (Emerald 0x00A86B) and thread formatter
    └── commands.py                #   iWork slash commands (/iwork_add_tracker, etc.)
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.9+
- Google Chrome installed (for Upwork's visitor token refresh)
- Discord Bot Token with Message Content Intent enabled

### 2. Installation
```powershell
git clone <repo-url>
cd Upwork-Discord-Bot
pip install -r requirements.txt
```

### 3. Environment Configuration
Copy `.env.example` to `.env`:
```env
DISCORD_TOKEN=your_discord_bot_token_here

# Optional: Facebook Group Notifications via Email
FB_EMAIL_USER=your_email@gmail.com
FB_EMAIL_PASSWORD=your_app_password
FB_EMAIL_HOST=imap.gmail.com
FB_EMAIL_PORT=993
```
*(Upwork visitor authentication tokens are automatically extracted and refreshed by the bot; no manual cookie or token copying is required).*

---

## 💻 Running the Bot

### Option 1: Run Upwork Only
```powershell
python main.py --platform upwork
```

### Option 2: Run Guru Only
```powershell
python main.py --platform guru
```

### Option 3: Run Freelancer Only
```powershell
python main.py --platform freelancer
```

### Option 4: Run PeoplePerHour Only
```powershell
python main.py --platform peopleperhour
```

### Option 5: Run Truelancer Only
```powershell
python main.py --platform truelancer
```

### Option 6: Run Facebook Only
```powershell
python main.py --platform facebook
```

### Option 7: Run 99freelas Only
```powershell
python main.py --platform 99freelas
```

### Option 8: Run Threads Only
```powershell
python main.py --platform threads
```

### Option 9: Run Workana Only
```powershell
python main.py --platform workana
```

### Option 10: Run Zinn Hub Only
```powershell
python main.py --platform zinnhub
```

### Option 11: Run DevOffer Only
```powershell
python main.py --platform devoffer
```

### Option 12: Run iWork Freelancer Only
```powershell
python main.py --platform iworkfreelancer
```

### Option 13: Run Clustered Platform Groups (Production Scaling)
```powershell
# Run Cluster 1 (Upwork, Guru, Freelancer, PeoplePerHour, Truelancer, 99freelas)
python main.py --cluster 1

# Run Cluster 2 (Facebook, Threads, Workana, Zinn Hub, DevOffer)
python main.py --cluster 2

# Run Cluster 3 (iWork Freelancer, FreelanceXchain)
python main.py --cluster 3
```

### Option 14: Run Custom Platform Subsets (Comma-Separated)
```powershell
python main.py --platform upwork,guru,workana,devoffer,iworkfreelancer,freelancexchain
```

### Option 15: Run All Platforms in One Process
```powershell
python main.py --all
```

### Option 16: Run 24/7 Production Daemon with PM2
```bash
# Start all platform clusters with auto-restart and memory safeguards
pm2 start ecosystem.config.js
pm2 save
pm2 startup
```

### Option 17: Run in Separate Terminals (Parallel)
- **Terminal 1:** `python main.py --platform upwork`
- **Terminal 2:** `python main.py --platform guru`
- **Terminal 3:** `python main.py --platform freelancer`
- **Terminal 4:** `python main.py --platform peopleperhour`
- **Terminal 5:** `python main.py --platform truelancer`
- **Terminal 6:** `python main.py --platform facebook`
- **Terminal 7:** `python main.py --platform 99freelas`
- **Terminal 8:** `python main.py --platform threads`
- **Terminal 9:** `python main.py --platform workana`
- **Terminal 10:** `python main.py --platform zinnhub`
- **Terminal 11:** `python main.py --platform devoffer`
- **Terminal 12:** `python main.py --platform iworkfreelancer`
- **Terminal 13:** `python main.py --platform freelancexchain`

---

## ⚙️ Configuration

### Centralized Root Configuration (`config.json`)
You can manage global search keywords and polling intervals centrally from root `config.json`:
```json
{
    "search_keyword": "automation",
    "search_label": "Automation",
    "tracked_queries": [
        { "query": "automation", "label": "Automation" },
        { "query": "Python", "label": "Python" }
    ],
    "fetch_interval": 600,
    "jobs_per_page": 15
}
```
- Modifying `config.json` automatically synchronizes all platforms on bot boot, via background watcher, or via `python sync_config.py`.
- **Smart Query Merging & Preservation:** Platform-specific custom queries added directly to individual `{platform}/config.json` files are preserved across reboots and sync cycles—the sync engine merges root queries without deleting your custom platform keywords.

### Platform-Specific Configuration (`{platform}/config.json`)
Each platform also retains its own config file (`upwork/config.json`, `iworkfreelancer/config.json`, etc.):
```json
{
    "channel_name": "iworkfreelancer",
    "channel_id": "1556938131243016323",
    "tracked_queries": [
        {
            "query": "automation",
            "label": "Automation",
            "url": "https://www.iworkfreelancer.com/jobs?q=automation"
        },
        {
            "query": "scraper",
            "label": "Scraper",
            "url": "https://www.iworkfreelancer.com/jobs?q=scraper"
        }
    ],
    "fetch_interval": 600,
    "jobs_per_page": 15
}
```
- Custom platform queries can be defined here directly and will never be overwritten on restart.

---

## ⏱️ Real-Time Recency & Exact Timestamps

All platforms poll the freshest, most recently posted jobs first:
- **Upwork:** Search API queries are sorted by `"sort": "recency"`.
- **Guru:** Search results are ordered by `Newest` by default.
- **Freelancer.com:** REST API queries are ordered by `sort_field=time_submitted` (newest first).
- **PeoplePerHour:** Search requests are ordered by `sort=latest` (newest first).
- **Truelancer:** Search queries fetch active open jobs ordered by newest published first.
- **Threads:** Search queries fetch recent public posts sorted by `filter=recent` with exact unix epoch timestamps (`taken_at`).

---

## 🛡️ Compulsory Job Fields & Quality Filters

Before any freelance job is broadcast to Discord, it is validated by `utils.job_filter.is_job_eligible(job, platform)` against mandatory quality rules:
1. 💰 **Budget <= 100:** Budget ceiling must be numeric and `<= 100` (e.g. `$50`, `$15-$45/hr`, `£80`, `$100`). Unspecified or higher budgets are rejected.
2. 📬 **Proposals < 5:** Strictly fewer than 5 bids / quotes / applicants (`0`, `1`, `2`, `3`, or `4`).
3. 🎯 **Skill Level == Intermediate:** Only Intermediate / Mid-Level jobs are eligible (`intermediate`, `intermediário`, `mid-level`, `pleno`).
4. 💳 **Client Payment Verified:** The client must have a verified payment method, pre-funded deposit, or escrow on file.
5. 👤 **Client Information Present:** Client location / country, client name, rating, or spend history must be present and verified.
6. 📝 **Full Description Present:** Meaningful, substantive project description (>= 20 characters) must be present.

### 📢 Full Untruncated Discord Data Forwarding
Every piece of information extracted from the platform is forwarded to Discord:
- **Discord Embed:** Displays `💰 Budget`, `📬 Proposals`, `🎯 Skill Level`, `👤 Client Info` (Location/Country + Payment Verification), `Exact & Relative Timestamps`, `🏷️ Keyword`, and `🛠️ Skills / Category`.
- **Detail Discussion Thread:** Auto-created under the post, containing the **100% Full, Untruncated Job Description** (chunked cleanly via `utils.discord_helpers.split_message`), **Complete Client Details** (Name, Location, Spend, Rating, Reviews, Payment status), and **Full Job Specifications** (Budget, Type, Duration, Skills, URL).

---

## 📋 Clear Step-by-Step Terminal Logs

Every polling cycle outputs numbered, platform-tagged log lines in the terminal:

```
[UPWORK] [Step 1/5] 🔍 Scanning query: 'Automation' (Batch limit: 20 jobs)...
[UPWORK] [Step 2/5] 🌐 Received 20 jobs from Upwork GraphQL API
[UPWORK] [Step 3/5] 🗄️ Checking 20 jobs against 'upwork_jobs' table...
[UPWORK] [Step 4/5] 💾 ✨ [NEW] Saved to 'upwork_jobs': 21031845... | RAG Chatbot Developer
[UPWORK] [Step 5/5] 💬 Sent to #upwork with details thread
[UPWORK] ✅ Cycle complete for 'Automation': 1 new jobs posted to #upwork.

[GURU] [Step 1/5] 🔍 Scanning query: 'Automation' (Batch limit: 20 jobs)...
[GURU] [Step 2/5] 🌐 Scraped 20 jobs from Guru search
[GURU] [Step 3/5] 🗄️ Checking 20 jobs against 'guru_jobs' table...
[GURU] ⏭️ Cycle complete for 'Automation': No new unposted jobs.

[FREELANCER] [Step 1/5] 🔍 Scanning query: 'Automation' (Batch limit: 20 jobs)...
[FREELANCER] [Step 2/5] 🌐 Received 20 jobs from Freelancer REST API
[FREELANCER] [Step 3/5] 🗄️ Checking 20 jobs against 'freelancer_jobs' table...
[FREELANCER] [Step 4/5] 💾 ✨ [NEW] Saved to 'freelancer_jobs': 40732644 | Comprehensive AI...
[FREELANCER] [Step 5/5] 💬 Sent to #freelancer with details thread
[FREELANCER] ✅ Cycle complete for 'Automation': 1 new jobs posted to #freelancer.

[PEOPLEPERHOUR] [Step 1/5] 🔍 Scanning query: 'automation' (Batch limit: 20 jobs)...
[PEOPLEPERHOUR] [Step 2/5] 🌐 Scraped 20 jobs from PeoplePerHour search
[PEOPLEPERHOUR] [Step 3/5] 🗄️ Checking 20 jobs against 'peopleperhour_jobs' table...
[PEOPLEPERHOUR] [Step 4/5] 💾 ✨ [NEW] Saved to 'peopleperhour_jobs': 3824109 | Build an Automation Tool
[PEOPLEPERHOUR] [Step 5/5] 💬 Sent to #peopleperhour with details thread
[PEOPLEPERHOUR] ✅ Cycle complete for 'automation': 1 new jobs posted to #peopleperhour.

[TRUELANCER] [Step 1/5] 🔍 Scanning query: 'Automation' (Batch limit: 15 jobs)...
[TRUELANCER] [Step 2/5] 🌐 Received 15 jobs from Truelancer
[TRUELANCER] [Step 3/5] 🗄️ Checking 15 jobs against 'truelancer_jobs' table...
[TRUELANCER] [Step 4/5] 💾 ✨ [NEW] Saved to 'truelancer_jobs': 659774 | AI Powered Lead Generation
[TRUELANCER] [Step 5/5] 💬 Sent to #truelancer with details thread
[TRUELANCER] ✅ Cycle complete for 'Automation': 1 new jobs posted to #truelancer.
```
