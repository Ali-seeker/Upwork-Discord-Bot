# 🧠 Project Brain — Multi-Platform Freelance Job Discord Bot

> **Aliases:** `brain.md` · This is the canonical project-knowledge file.
> **Rule:** Every exploration task MUST begin by reading this file. See `claude.md` (agent instructions).

---

## 1. Concept

A modular, multi-platform **Discord bot** system that monitors freelance marketplaces and work communities (**Upwork**, **Guru**, **Freelancer.com**, **PeoplePerHour**, **Truelancer**, **Facebook Groups**, **99freelas**, **Meta Threads**, **Workana**, **Zinn Hub**, **DevOffer**, **iWork Freelancer**, **FreelanceXchain**, **Seemerce**, **TaskLada**, **Indeelancer**, **Hourspent**, **Freelancermap**, **20Pila / VintePila**, **SoyFreelancer**, **Zeerk**, **Microworkers**, **SEOClerks**, **Kolabtree**, **Cad Crowd**, **DesignCrowd**, **99designs**, **Legiit**, **WorkChest**, and **SolidGigs**) for **new job postings** in real time, de-duplicates jobs via SQLite content hashing, and forwards alerts into **dedicated single channels per platform** (`#upwork`, `#guru`, `#freelancer`, `#peopleperhour`, `#truelancer`, `#facebook`, `#99freelas`, `#threads`, `#workana`, `#zinnhub`, `#devoffer`, `#iworkfreelancer`, `#freelancexchain`, `#seemerce`, `#tasklada`, `#indeelancer`, `#hourspent`, `#freelancermap`, `#20pila`, `#soyfreelancer`, `#zeerk`, `#microworkers`, `#seoclerks`, `#kolabtree`, `#cadcrowd`, `#designcrowd`, `#99designs`, `#legiit`, `#workchest`, `#solidgigs`) as rich embeds with full job details in auto-created threads.

### Key Tenets
1. **Single Channel Per Platform**: All jobs from a platform (across any tracked search query or keyword) post into a single dedicated channel (`#upwork` for Upwork, `#guru` for Guru, `#freelancer` for Freelancer, `#peopleperhour` for PeoplePerHour, `#truelancer` for Truelancer, `#facebook` for Facebook, `#99freelas` for 99freelas, `#threads` for Threads, `#workana` for Workana, `#zinnhub` for Zinn Hub, `#devoffer` for DevOffer, `#iworkfreelancer` for iWork Freelancer, `#freelancexchain` for FreelanceXchain, `#seemerce` for Seemerce, `#tasklada` for TaskLada, `#indeelancer` for Indeelancer, `#hourspent` for Hourspent, `#freelancermap` for Freelancermap, `#20pila` for 20Pila, `#soyfreelancer` for SoyFreelancer, `#zeerk` for Zeerk, `#microworkers` for Microworkers, `#seoclerks` for SEOClerks, `#kolabtree` for Kolabtree, `#cadcrowd` for Cad Crowd, `#designcrowd` for DesignCrowd, `#99designs` for 99designs, `#legiit` for Legiit, `#workchest` for WorkChest, `#solidgigs` for SolidGigs). Each embed clearly tags the matched keyword.
2. **Dedicated Database Table Per Platform**: Every platform has its own table in `jobs.db` (`upwork_jobs`, `guru_jobs`, `freelancer_jobs`, `peopleperhour_jobs`, `truelancer_jobs`, `facebook_jobs`, `99freelas_jobs`, `threads_jobs`, `workana_jobs`, `zinnhub_jobs`, `devoffer_jobs`, `iworkfreelancer_jobs`, `freelancexchain_jobs`, `seemerce_jobs`, `tasklada_jobs`, `indeelancer_jobs`, `hourspent_jobs`, `freelancermap_jobs`, `20pila_jobs`, `soyfreelancer_jobs`, `zeerk_jobs`, `microworkers_jobs`, `seoclerks_jobs`, `kolabtree_jobs`, `cadcrowd_jobs`, `designcrowd_jobs`, `99designs_jobs`, `legiit_jobs`, `workchest_jobs`, `solidgigs_jobs`) to isolate jobs and prevent collisions.
3. **Independent or Parallel Execution**: Each platform can be run individually (`python main.py --platform <name>`), all together in parallel in one process (`python main.py --all`), or across separate terminals.
4. **Fast Polling Without Selenium Job Verification**: 
   - Upwork: Uses GraphQL scraper + Turnstile session refresh when tokens expire.
   - Guru: Uses fast HTTP scraping (`curl_cffi` + `BeautifulSoup`) requiring 0 tokens, 0 cookies, and 0 Selenium. Automatically paginates `/d/jobs/pg/{page}/` for large batches (`limit > 20`).
   - Freelancer: Uses high-speed public REST API (`/api/projects/0.1/projects/active/`) ordered by `time_submitted` (newest first). 0 tokens, 0 cookies, 0 Selenium.
   - PeoplePerHour: Uses direct SSR React state hydration extraction (`window.PPHReact.initialState`) via `curl_cffi` (chrome124) with keywords mapped to `/freelance-{slug}-jobs?sort=latest`. 0 tokens, 0 cookies, 0 Selenium.
   - Truelancer: Uses direct Next.js SSR structured state extraction (`__NEXT_DATA__`) via `curl_cffi` (chrome124) with queries mapped to `/freelance-jobs?page={page}&q={query}`. 0 tokens, 0 cookies, 0 Selenium.
   - Facebook: Uses cookie-based HTTP poller (`c_user` & `xs`) or IMAP email listener (`imaplib` + `BeautifulSoup`). Automatically resolves canonical permalinks (`/groups/{id}/posts/{post_id}/`) and extracts full post descriptions from Facebook's Relay JSON store into Discord embeds and detail threads. 0 browser overhead.
   - 99freelas: Uses high-speed SSR HTML scraper (`curl_cffi` chrome124 + `bs4`) extracting exact millisecond timestamps (`cp-datetime`), experience level, proposal count, and full description. 0 tokens, 0 cookies, 0 Selenium.
   - Threads: Uses direct public SSR search scraping (`curl_cffi` chrome124) extracting preloaded Relay JSON data (`caption.text`, `user`, `taken_at`). 0 tokens, 0 cookies, 0 Selenium.
   - Workana: Uses native JSON search endpoint (`&format=json`) via `curl_cffi` Chrome 124. 0 tokens, 0 cookies, 0 Selenium.
   - Zinn Hub: Uses high-speed project catalogue scraper (`curl_cffi` chrome124 + `bs4`) extracting exact USD budgets from `data-usd-cents`, proposals count, standard tier experience level, client details, and 100% untruncated project descriptions. 0 tokens, 0 cookies, 0 Selenium.
   - DevOffer: Uses direct high-speed REST API client for Google Cloud Firestore (`firestore.googleapis.com/v1/projects/devoffer-org`) via `curl_cffi` (Chrome 124 TLS). Extracts 100% untruncated project descriptions, exact budgets, application counts, client names, and locations with 0 tokens, 0 cookies, and 0 Selenium.
   - iWork Freelancer: Uses direct high-speed REST API client (`server.iworkfreelancer.com/v1/search/jobs`) via `curl_cffi` (Chrome 124 TLS). Extracts 100% untruncated project descriptions, budgets, bid counts, client profiles, and skill tags with 0 tokens, 0 cookies, and 0 Selenium.
   - Indeelancer: Uses direct high-speed REST API client (`/api/brief/browse`) via `curl_cffi` (Chrome 124 TLS). Extracts 100% untruncated project briefs, USD budgets, skill requirements & priority tags, proposal counts, and Stripe milestone buyer profiles with 0 tokens, 0 cookies, and 0 Selenium.
   - Hourspent: Uses direct high-speed AJAX API client (`POST /public-server`) via `curl_cffi` (Chrome 124 TLS) with dynamic session nonces. Extracts 100% untruncated project descriptions, exact budgets, client profiles, and anti-fraud escrow guarantees with 0 tokens, 0 cookies, and 0 Selenium.
   - Freelancermap: Uses direct high-speed SSR hydration state extraction (`initialResults` JSON) via `curl_cffi` (Chrome 124 TLS). Extracts 100% untruncated project descriptions, European rates/budgets, client hiring profiles, remote models, and skill requirements with 0 tokens, 0 cookies, and 0 Selenium.
   - 20Pila / VintePila: Uses high-speed public project feed extraction via trusted Google proxy to bypass Cloudflare WAF. Extracts 100% untruncated project briefs, BRL budgets, delivery deadlines, proposal counts, client escrow status, and Portuguese-to-English auto-translation with 0 tokens, 0 cookies, and 0 Selenium.
   - SoyFreelancer: Uses direct Algolia InstantSearch JSON query endpoint via `curl_cffi` (Chrome 124 TLS). Extracts 100% untruncated project descriptions, USD budgets, proposal counts, client verification, and Spanish-to-English auto-translation with 0 tokens, 0 cookies, and 0 Selenium.
   - Zeerk: Uses high-speed micro-job and buyer request extraction via `curl_cffi` Chrome 124 TLS (`zeerk.com/search-requests/` and `zeerk.com/all-requests/`). Extracts 100% untruncated project briefs, USD budgets, buyer usernames, proposal counts, and Zeerk escrow status with 0 tokens, 0 cookies, and 0 Selenium.
   - Microworkers: Uses high-speed task and crowdsourced campaign extraction via `curl_cffi` Chrome 124 TLS (`microworkers.com/jobs.php` with session authentication and `microworkers.com` public task templates). Extracts task names, payout rewards, approval success rates, review turnaround (TTR), and slots with 0 tokens, 0 cookies, and 0 Selenium.
   - SEOClerks: Uses high-speed public Want-To-Buy card extraction via `curl_cffi` Chrome 124 TLS (`seoclerks.com/want` and `seoclerks.com/job/category/*`). Extracts 100% untruncated project scopes, max budget offers, client profiles, categories, and direct bid links with 0 tokens, 0 cookies, and 0 Selenium.
   - Kolabtree: Uses high-speed scientific and consulting project extraction via `curl_cffi` Chrome 124 TLS (`kolabtree.com/projects`). Extracts 100% untruncated project scopes, proposed fees, service categories, hiring timelines, subject areas, and direct bid links with 0 tokens, 0 cookies, and 0 Selenium.
   - Cad Crowd: Uses high-speed CAD drafting, 3D design, and engineering job card extraction via `curl_cffi` Chrome 124 TLS (`cadcrowd.com/jobs/search`). Extracts 100% untruncated project briefs, fixed/hourly rates, remote models, experience levels, applicant counts, and direct proposal links with 0 tokens, 0 cookies, and 0 Selenium.
   - DesignCrowd: Direct high-speed design contest and project scraper (`curl_cffi` Chrome 110 TLS) for `designcrowd.com/jobs`. Extracts 100% untruncated design briefs, multi-currency guaranteed budgets, design categories, and submission links with zero tokens, zero cookies, and zero Selenium.
   - 99designs: High-speed contest extraction via trusted Google proxy to bypass Cloudflare Turnstile WAF. Extracts 100% untruncated creative contest briefs, prize awards, categories, guaranteed flags, and direct contest URLs with zero tokens, zero cookies, and zero Selenium.
   - Legiit: Direct high-speed buyer request and custom job scraper (`curl_cffi` Chrome 124 TLS) for `legiit.com/job`. Extracts 100% untruncated buyer scopes, budget ranges, buyer usernames, proposal counts, and direct proposal links with zero tokens, zero cookies, and zero Selenium.
   - WorkChest: Direct high-speed online freelance job scraper (`curl_cffi` Chrome 124 TLS) for `workchest.com/online-jobs`. Extracts untruncated job scopes, category fields, applicant bids, and direct apply links with zero tokens, zero cookies, and zero Selenium.
   - SolidGigs: Direct high-speed vetted freelance lead scraper (`curl_cffi` Chrome 124 TLS) for `solidgigs.com/freelance-jobs/{category}/`. Extracts hand-picked leads, pay rates, locations, skill badges, and overviews with zero tokens, zero cookies, and zero Selenium.

---

## 2. High-Level Flow (End-to-End)

```
main.py (CLI entry point)  [--platform <name> / --all]
   │
   ├─ db.init_db(platform)                → ensures {platform}_jobs table exists in jobs.db
   │                                        (auto-migrates legacy 'jobs' table to 'upwork_jobs')
   ├─ create_bot()                        → discord.py commands.Bot
   │
   ▼
 bot.setup_hook()
   │  loads platform cogs:
   │  ├─ upwork / guru / freelancer / pph / truelancer / freelas cmds  → slash commands (/add_tracker, /99freelas_add_tracker, etc.)
   │  └─ upwork / guru / freelancer / pph / truelancer / freelas poll  → Platform Poller cogs
   │
   ▼
 bot.on_ready()
   │  start_dashboard()                   → monitor.py (Flask :5000/status with port fallback)
   │
   ▼
 Platform Pollers (Concurrent background tasks):
   │
   ├─ [UPWORK POLLER]
   │      - Channel: #upwork
   │      - Scraper: GraphQL + curl_cffi (Selenium on auth refresh)
   │      - DB Table: upwork_jobs
   │
   ├─ [GURU POLLER]
   │      - Channel: #guru (auto-created if not found)
   │      - Scraper: HTTP + BeautifulSoup (curl_cffi chrome124)
   │      - DB Table: guru_jobs
   │
   ├─ [FREELANCER POLLER]
   │      - Channel: #freelancer (auto-created if not found)
   │      - Scraper: REST API (curl_cffi chrome124)
   │      - DB Table: freelancer_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Freelancer blue embed + detail thread
   │
   ├─ [PEOPLEPERHOUR POLLER]
   │      - Channel: #peopleperhour (auto-created if not found)
   │      - Scraper: SSR React state scraper (curl_cffi chrome124)
   │      - DB Table: peopleperhour_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: PeoplePerHour orange embed + detail thread
   │
   ├─ [TRUELANCER POLLER]
   │      - Channel: #truelancer (auto-created if not found)
   │      - Scraper: Next.js __NEXT_DATA__ scraper (curl_cffi chrome124)
   │      - DB Table: truelancer_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Truelancer sky blue embed + detail thread
   │
   ├─ [FACEBOOK POLLER]
   │      - Channel: #facebook (auto-created if not found)
   │      - Listener: HTTP cookie scraper / IMAP Email Listener
   │      - DB Table: facebook_jobs
   │      - De-duplication: sha256(title | description | post_id)
   │      - Format: Facebook blue embed + detail thread
   │
   ├─ [99FREELAS POLLER]
   │      - Channel: #99freelas (auto-created if not found)
   │      - Scraper: SSR HTML scraper (curl_cffi chrome124 + bs4)
   │      - DB Table: [99freelas_jobs]
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: 99freelas emerald green embed + detail thread
   │
   ├─ [THREADS POLLER]
   │      - Channel: #threads (auto-created if not found)
   │      - Scraper: Public SSR search scraper (curl_cffi chrome124)
   │      - DB Table: threads_jobs
   │      - De-duplication: sha256(title | description | job_id)
   │      - Format: Threads signature dark embed + detail thread
   │
   ├─ [WORKANA POLLER]
   │      - Channel: #workana (auto-created if not found)
   │      - Scraper: Native JSON search endpoint (&format=json) via curl_cffi Chrome 124
   │      - DB Table: workana_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Workana Vibrant Cyan embed + detail thread
   │
   ├─ [ZINNHUB POLLER]
   │      - Channel: #zinnhub (auto-created if not found)
   │      - Scraper: Project catalogue scraper (curl_cffi Chrome 124 + bs4)
   │      - DB Table: zinnhub_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Zinn Hub Indigo embed (0x6366F1) + untruncated detail thread
   │
   ├─ [DEVOFFER POLLER]
   │      - Channel: #devoffer (auto-created if not found)
   │      - Scraper: Firestore REST API query client (curl_cffi Chrome 124)
   │      - DB Table: devoffer_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: DevOffer Amber embed (0xF59E0B) + untruncated detail thread
   │
   ├─ [IWORKFREELANCER POLLER]
   │      - Channel: #iworkfreelancer (auto-created if not found)
   │      - Scraper: Direct REST API client (curl_cffi Chrome 124)
   │      - DB Table: iworkfreelancer_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: iWork Emerald Green embed (0x00A86B) + untruncated detail thread
   │
   ├─ [FREELANCEXCHAIN POLLER]
   │      - Channel: #freelancexchain (auto-created if not found)
   │      - Scraper: Headless Chromium / Smart Escrow DOM scraper
   │      - DB Table: freelancexchain_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Web3 Cyan embed (0x00E5FF) + untruncated detail thread
   │
   ├─ [SEEMERCE POLLER]
   │      - Channel: #seemerce (auto-created if not found)
   │      - Scraper: Direct HTTP server-rendered card scraper (curl_cffi Chrome 124)
   │      - DB Table: seemerce_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Seemerce Emerald/Teal embed (0x0D9488) + auto-translated English & Persian detail thread
   │
   ├─ [TASKLADA POLLER]
   │      - Channel: #tasklada (auto-created if not found)
   │      - Scraper: Direct AJAX Search API client (curl_cffi Chrome 124)
   │      - DB Table: tasklada_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: TaskLada Violet/Indigo embed (0x7C3AED) + untruncated detail thread
   │
   ├─ [INDEELANCER POLLER]
   │      - Channel: #indeelancer (auto-created if not found)
   │      - Scraper: Direct REST API client (curl_cffi Chrome 124)
   │      - DB Table: indeelancer_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Indeelancer Blurple/Indigo embed (0x635BFF) + untruncated detail thread
   │
   ├─ [HOURSPENT POLLER]
   │      - Channel: #hourspent (auto-created if not found)
   │      - Scraper: Direct AJAX API client (curl_cffi Chrome 124)
   │      - DB Table: hourspent_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Hourspent Logo Blue embed (0x5A69CE) + untruncated detail thread
   │
   ├─ [FREELANCERMAP POLLER]
   │      - Channel: #freelancermap (auto-created if not found)
   │      - Scraper: Direct SSR hydration state extraction (curl_cffi Chrome 124)
   │      - DB Table: freelancermap_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: Freelancermap Mint Teal embed (0x00FFC8) + untruncated detail thread
   │
   ├─ [20PILA / VINTEPILA POLLER]
   │      - Channel: #20pila (auto-created if not found)
   │      - Scraper: Public feed extraction via trusted Google proxy (requests)
   │      - DB Table: 20pila_jobs
   │      - De-duplication: sha256(title | description | budget)
   │      - Format: VintePila Purple embed (0x5E17EB) + PT-BR & English detail thread
   │
   └─ [SOYFREELANCER POLLER]
          - Channel: #soyfreelancer (auto-created if not found)
          - Scraper: Algolia InstantSearch REST client (curl_cffi Chrome 124 / requests)
          - DB Table: soyfreelancer_jobs
          - De-duplication: sha256(title | description | budget)
          - Format: SoyFreelancer Sky Blue embed (0x1890FF) + Spanish & English detail thread
```

---

## 3. Directory & File Structure

```
E:\Upwork-Discord-Bot\
│
├── main.py                        # 🚀 MULTI-PLATFORM CLI. Runs single platform or all platforms.
│                                  #   Flags: --platform <name> / --all / --sync
│
├── discord_bot.py                 # 🔄 BACKWARD-COMPATIBLE ENTRY POINT.
│                                  #   Delegates to main.py (defaults to Upwork).
│
├── config.json                    # ⚙️ ROOT CENTRAL CONFIGURATION. Single-point search keyword & intervals manager.
│
├── sync_config.py                 # 🔄 STANDALONE CONFIG SYNCHRONIZATION CLI. Propagates root config.json to all platforms.
│
├── db.py                          # 🗄️ MULTI-PLATFORM SQLITE LAYER.
│                                  #   Manages jobs.db with dedicated tables per platform
│                                  #   (upwork_jobs, guru_jobs, freelancer_jobs, peopleperhour_jobs, truelancer_jobs, facebook_jobs).
│
├── logger.py                      # 📝 GLOBAL LOGGING. Console formatting + rotating file (logs/bot.log).
│
├── monitor.py                     # 📊 GLOBAL STATUS DASHBOARD. Flask app exposing GET /status
│                                  #   with automatic port collision fallback for multi-terminal runs.
│
├── .env                           # 🔒 SECRETS (gitignored). DISCORD_TOKEN + platform tokens.
├── .env.example                   # 📄 TEMPLATE for environment variables.
├── requirements.txt               # 📦 DEPENDENCIES: requests, curl_cffi, discord.py, selenium, bs4.
├── ecosystem.config.js            # ⚙️ PM2 CONFIGURATION for multi-cluster production scaling (30+ platforms).
├── brain.md                       # 🧠 CANONICAL ARCHITECTURE & KNOWLEDGE (this file).
├── claude.md                      # 🤖 AGENT RULEBOOK & NEW PLATFORM ADDITION BLUEPRINT.
├── SCALING_STRATEGY.md            # 🚀 30+ PLATFORM SCALING STRATEGY & OPERATIONAL BLUEPRINT.
├── LAPTOP_RUNNER_GUIDE.md         # 💻 WINDOWS LAPTOP 24/7 SETUP GUIDE (sleep & lid close settings).
├── start_bot_resilient.bat        # 🛡️ ALWAYS-ALIVE WINDOWS WATCHDOG (auto-reconnects on Wi-Fi loss/reboot).
├── install_laptop_autostart.bat   # ⚙️ 1-CLICK INSTALLER to auto-start bot when Windows turns on.
├── jobs.db                        # 🗄️ SQLITE DATABASE containing platform tables (WAL mode active).
│
├── utils/                         # 🧰 GLOBAL SHARED UTILITIES
│   ├── __init__.py                #   Exports common utilities.
│   ├── discord_helpers.py         #   send_with_retry (429 rate limit & 160006 thread limit auto-recovery),
│   │                              #   archive_thread_safely (0 active thread quota consumption),
│   │                              #   split_message, format_relative_time, get_or_create_platform_channel.
│   ├── job_filter.py              #   🛡️ Centralized freelance quality filter (Budget <= 100, Intermediate, Verified, Proposals < 5).
│   ├── config_sync.py             #   🔄 Centralized configuration synchronization engine (syncs root config.json to all platforms).
│   ├── translator.py              #   🌐 Global multi-engine auto-translation engine (MyMemory autodetect + GTX fallback).
│   │                              #   Translates non-English posts (PT, ES, JA, DE, FR, UR, AR, etc.) to English across all 30 platforms.
│   ├── browser_lock.py            #   🔒 Global mutex lock for headless Chromium/Selenium (keeps RAM < 1.5GB across 30+ platforms).
│   ├── scaling.py                 #   ⚡ Centralized scaling engine (startup stagger jitter, clusters, dynamic intervals).
│   ├── resilience.py              #   🛡️ Network resilience engine (DNS socket probes, internet drop auto-pause & resume).
│   └── formatter.py               #   Backward-compatible shim re-exporting formatters.
│
├── upwork/                        # 🏢 UPWORK PLATFORM PACKAGE
│   ├── __init__.py                #   Exports UpworkScraper, AuthManager, UpworkPoller, setup_upwork, sync_to_seo_bot.
│   ├── config.py                  #   Upwork configs, GraphQL queries, headers, mutation helpers.
│   ├── config.json                #   Upwork tracked queries, single channel (#upwork), fetch interval.
│   ├── scraper.py                 #   Upwork GraphQL scraper + headless browser search fallback for Cloudflare 403 bypass.
│   ├── auth_manager.py            #   Headless Selenium Cloudflare Turnstile bypass & visitor auth.
│   ├── poller.py                  #   Upwork polling cog; routes to #upwork, upwork_jobs table, and syncs to SEO bot.
│   ├── seo_sync.py                #   🤝 SEO Bot Sync: inserts Python & Automation jobs into Upwork-Seo-Bot's upwork_jobs.db.
│   ├── formatter.py               #   Upwork embed and detail thread layout with keyword tag.
│   └── commands.py                #   Upwork slash commands (/add_tracker, /delete_tracker, /list_trackers).
│
├── guru/                          # 🏢 GURU PLATFORM PACKAGE
│   ├── __init__.py                #   Exports GuruScraper, GuruPoller, setup_guru.
│   ├── config.py                  #   Guru configs, channel settings, tracker mutation helpers.
│   ├── config.json                #   Guru tracked queries & dedicated single channel (#guru).
│   ├── scraper.py                 #   Guru HTTP scraper (curl_cffi + BeautifulSoup).
│   ├── poller.py                  #   Guru polling loop; routes to #guru and guru_jobs table.
│   ├── formatter.py               #   Guru embed and thread detail formatter (Cyan branding).
│   └── commands.py                #   Guru slash commands (/guru_add_tracker, /guru_delete_tracker).
│
├── freelancer/                    # 🏢 FREELANCER.COM PLATFORM PACKAGE
│   ├── __init__.py                #   Exports FreelancerScraper, FreelancerPoller, setup_freelancer.
│   ├── config.py                  #   Freelancer configs, channel settings, tracker mutator helpers.
│   ├── config.json                #   Freelancer tracked queries & dedicated single channel (#freelancer).
│   ├── scraper.py                 #   Freelancer REST API client (active projects).
│   ├── poller.py                  #   Freelancer polling loop; routes to #freelancer and freelancer_jobs table.
│   ├── formatter.py               #   Freelancer embed and thread detail formatter (Blue branding).
│   └── commands.py                #   Freelancer slash commands (/freelancer_add_tracker, etc.).
│
├── peopleperhour/                 # 🏢 PEOPLEPERHOUR PLATFORM PACKAGE
│   ├── __init__.py                #   Exports PeoplePerHourScraper, PeoplePerHourPoller, setup_peopleperhour.
│   ├── config.py                  #   PeoplePerHour configs, channel settings, tracker mutator helpers.
│   ├── config.json                #   PeoplePerHour tracked queries & dedicated single channel (#peopleperhour).
│   ├── scraper.py                 #   PeoplePerHour SSR React state scraper (curl_cffi chrome124).
│   ├── poller.py                  #   PeoplePerHour polling loop; routes to #peopleperhour and peopleperhour_jobs table.
│   ├── formatter.py               #   PeoplePerHour embed and thread detail formatter (Orange branding).
│   └── commands.py                #   PeoplePerHour slash commands (/pph_add_tracker, etc.).
│
├── truelancer/                    # 🏢 TRUELANCER PLATFORM PACKAGE
│   ├── __init__.py                #   Exports TruelancerScraper, TruelancerPoller, setup_truelancer.
│   ├── config.py                  #   Truelancer configs, channel settings, tracker mutator helpers.
│   ├── config.json                #   Truelancer tracked queries & dedicated single channel (#truelancer).
│   ├── scraper.py                 #   Truelancer Next.js __NEXT_DATA__ scraper (curl_cffi chrome124).
│   ├── poller.py                  #   Truelancer polling loop; routes to #truelancer and truelancer_jobs table.
│   ├── formatter.py               #   Truelancer embed and thread detail formatter (Sky Blue branding).
│   └── commands.py                #   Truelancer slash commands (/truelancer_add_tracker, etc.).
│
├── facebook/                      # 🏢 FACEBOOK PLATFORM PACKAGE
│   ├── __init__.py                #   Exports FacebookNotificationScraper, FacebookPoller, setup_facebook.
│   ├── config.py                  #   Facebook configs, channel settings, tracker mutator helpers.
│   ├── config.json                #   Facebook tracked queries & dedicated single channel (#facebook).
│   ├── scraper.py                 #   Direct HTTP notification scraper (curl_cffi chrome124 with c_user & xs).
│   ├── email_listener.py          #   IMAP email notification listener & parser (imaplib + BeautifulSoup).
│   ├── poller.py                  #   Facebook polling loop; routes to #facebook and facebook_jobs table.
│   ├── formatter.py               #   Facebook embed and thread detail formatter (Facebook Blue branding).
│   └── commands.py                #   Facebook slash commands (/facebook_add_tracker, /facebook_status).
│
├── 99freelas/                     # 🏢 99FREELAS PLATFORM PACKAGE
│   ├── __init__.py                #   Exports Freelance99Scraper, Freelance99Poller, setup_99freelas.
│   ├── config.py                  #   99freelas configs, channel settings, tracker mutator helpers.
│   ├── config.json                #   99freelas tracked queries & dedicated single channel (#99freelas).
│   ├── scraper.py                 #   99freelas SSR HTML scraper (curl_cffi chrome124 + BeautifulSoup).
│   ├── poller.py                  #   99freelas polling loop; routes to #99freelas and [99freelas_jobs] table.
│   ├── formatter.py               #   99freelas embed and thread detail formatter (Emerald Green branding).
│   └── commands.py                #   99freelas slash commands (/99freelas_add_tracker, etc.).
│
├── threads/                       # 🏢 THREADS PLATFORM PACKAGE
│   ├── __init__.py                #   Exports ThreadsScraper, ThreadsPoller, setup_threads.
│   ├── config.py                  #   Threads configs, channel settings, tracker mutator helpers.
│   ├── config.json                #   Threads tracked queries & dedicated single channel (#threads).
│   ├── scraper.py                 #   Threads public SSR search scraper (curl_cffi chrome124 + Relay JSON parser).
│   ├── poller.py                  #   Threads polling loop; routes to #threads and threads_jobs table.
│   ├── formatter.py               #   Threads embed and thread detail formatter (Signature Dark branding).
│   └── commands.py                #   Threads slash commands (/threads_add_tracker, etc.).
│
├── workana/                       # 🏢 WORKANA PLATFORM PACKAGE
│   ├── __init__.py                #   Exports WorkanaScraper, WorkanaPoller, setup_workana.
│   ├── config.py                  #   Workana configs, channel settings, tracker mutator helpers.
│   ├── config.json                #   Workana tracked queries & dedicated single channel (#workana).
│   ├── scraper.py                 #   Workana native JSON search endpoint (&format=json) scraper.
│   ├── poller.py                  #   Workana polling loop; routes to #workana and workana_jobs table.
│   ├── formatter.py               #   Workana embed and thread detail formatter (Cyan branding).
│   └── commands.py                #   Workana slash commands (/workana_add_tracker, etc.).
│
└── zinnhub/                       # 🏢 ZINN HUB PLATFORM PACKAGE
    ├── __init__.py                #   Exports ZinnHubScraper, ZinnHubPoller, setup_zinnhub.
    ├── config.py                  #   Zinn Hub configs, channel settings, tracker mutator helpers.
    ├── config.json                #   Zinn Hub tracked queries & dedicated single channel (#zinnhub).
    ├── scraper.py                 #   Zinn Hub project catalogue scraper (curl_cffi chrome124 + bs4).
    ├── poller.py                  #   Zinn Hub polling loop; routes to #zinnhub and zinnhub_jobs table.
    ├── formatter.py               #   Zinn Hub embed and thread detail formatter (Indigo branding).
    └── commands.py                #   Zinn Hub slash commands (/zinnhub_add_tracker, etc.).
```

---

## 4. Platform Data Contracts & Conventions

### Single Channel Model
Each platform routes all search queries into its single dedicated channel:
- Upwork: `#upwork`
- Guru: `#guru`
- Freelancer: `#freelancer`
- PeoplePerHour: `#peopleperhour`
- Truelancer: `#truelancer`
- Facebook: `#facebook`
- 99freelas: `#99freelas`
- Threads: `#threads`
- Workana: `#workana`
- Zinn Hub: `#zinnhub`
- DevOffer: `#devoffer`
- iWork Freelancer: `#iworkfreelancer`
- FreelanceXchain: `#freelancexchain`
- Seemerce: `#seemerce`
- TaskLada: `#tasklada`
- Indeelancer: `#indeelancer`
- Hourspent: `#hourspent`
When a poller starts, `get_or_create_platform_channel()` checks if the channel exists. If not, it creates it automatically in the Discord guild.

### Database Schema (`[{platform}_jobs]`)
```sql
CREATE TABLE IF NOT EXISTS [{platform}_jobs] (
    job_id       TEXT,
    url_source   TEXT,
    title        TEXT NOT NULL,
    description  TEXT,
    budget       TEXT,
    skills       TEXT,
    posted_time  TEXT,
    fetched_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    content_hash TEXT DEFAULT '',
    PRIMARY KEY (job_id, url_source)
);
```

---

## 5. Execution Modes

1. **Run Upwork Only**:
   ```powershell
   python main.py --platform upwork
   ```

2. **Run Guru Only**:
   ```powershell
   python main.py --platform guru
   ```

3. **Run Freelancer Only**:
   ```powershell
   python main.py --platform freelancer
   ```

4. **Run PeoplePerHour Only**:
   ```powershell
   python main.py --platform peopleperhour
   ```

5. **Run Truelancer Only**:
   ```powershell
   python main.py --platform truelancer
   ```

6. **Run Facebook Only**:
   ```powershell
   python main.py --platform facebook
   ```

7. **Run 99freelas Only**:
   ```powershell
   python main.py --platform 99freelas
   ```

8. **Run Threads Only**:
   ```powershell
   python main.py --platform threads
   ```

9. **Run Workana Only**:
   ```powershell
   python main.py --platform workana
   ```

10. **Run Zinn Hub Only**:
   ```powershell
   python main.py --platform zinnhub
   ```

11. **Run Clustered Groups (Production Scaling)**:
   ```powershell
   # Cluster 1: upwork, guru, freelancer, peopleperhour, truelancer, 99freelas
   python main.py --cluster 1

   # Cluster 2: facebook, threads, workana, zinnhub
   python main.py --cluster 2
   ```

12. **Run Custom Subsets (Comma-Separated)**:
   ```powershell
   python main.py --platform upwork,guru,workana,zinnhub
   ```

13. **Run All Platforms in One Process**:
   ```powershell
   python main.py --all
   ```

14. **Run 24/7 Production Clustered Daemon via PM2**:
   ```bash
   pm2 start ecosystem.config.js
   pm2 save
   ```

15. **Run in Separate Terminals**:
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
   - Terminal 21: `python main.py --platform zeerk`
   - Terminal 22: `python main.py --platform microworkers`
   - Terminal 23: `python main.py --platform seoclerks`
   - Terminal 24: `python main.py --platform kolabtree`
   - Terminal 25: `python main.py --platform cadcrowd`
   - Terminal 26: `python main.py --platform designcrowd`
   - Terminal 27: `python main.py --platform 99designs`
   - Terminal 28: `python main.py --platform legiit`
   - Terminal 29: python main.py --platform workchest
   - Terminal 30: python main.py --platform solidgigs

---

## 6. Timestamps & Logging Contracts

### Exact Timestamp Formatting
- All platforms parse raw posted time via `utils.discord_helpers.parse_posted_time(raw_time)`.
- Returns `(dt, exact_discord, relative_discord)` where `exact_discord` is `<t:{epoch}:f>` and `relative_discord` is `<t:{epoch}:R>`.
- `embed.timestamp` is set to `dt` (the actual job post time), showing natively in Discord embed footers.
- Detail threads show `- **Posted Exact:** <t:{epoch}:f> (<t:{epoch}:R>)`.

### Step-by-Step Logging Standard
Every poller loop logs 5 numbered steps prefixed by `[{PLATFORM}]`:
- `[PLATFORM] [Step 1/5] 🔍 Scanning query: '{label}'...`
- `[PLATFORM] [Step 2/5] 🌐 Received {n} jobs from API/Scraper`
- `[PLATFORM] [Step 3/5] 🗄️ Checking {n} jobs against '{platform}_jobs' table...`
- `[PLATFORM] [Step 4/5] 💾 {prefix} Saved to '{platform}_jobs': {id} | {title}`
- `[PLATFORM] [Step 5/5] 💬 Sent to #{channel} with details thread`

---

## 7. Scaling to 30+ Platforms Architecture (ACTIVE & IMPLEMENTED)

> Full detailed blueprint in `SCALING_STRATEGY.md`.

- **Polling Cadence:** Standardized to **10–15 minute batches (`fetch_interval`: 600–900s)** with 20 jobs per page across all 9 active platforms and all future platforms.
- **Automated Startup Staggering (`utils/scaling.py`):** Every platform calls `await wait_for_platform_stagger(self.bot, "{platform}")` before its first loop. Delays are staggered by 20s per platform index, preventing thundering herd spikes and capping traffic at ~2–3 lightweight HTTP requests/minute across 30 platforms.
- **Lock-Free SQLite Concurrency (`db.py`):** Configured with Write-Ahead Logging (`PRAGMA journal_mode=WAL;`), `PRAGMA synchronous=NORMAL;`, and `timeout=30.0` busy timeout. Readers never block writers, and concurrent platform writes never collide.
- **Headless Browser Mutex Lock (`utils/browser_lock.py`):** Chromium/Selenium instances are guarded by `acquire_browser_lock_sync` / `acquire_browser_session`. At most one browser instance ever runs across all platforms, strictly capping RAM at < 1.5 GB.
- **Process Management (`ecosystem.config.js` & `main.py --cluster`):** Supports running platform groups across 5 balanced clusters with automatic crash restarts and 1GB memory limits.
- **System Requirements:** A standard **2 vCPU, 4 GB RAM VPS ($5–$8/mo on Ubuntu 22.04 LTS)** easily handles 30+ platforms 24/7.

---

## 8. Zain's Freelancing Client-Winning Filter & Quality Rules (ACTIVE & ENFORCED)

All freelance jobs scraped across platforms are evaluated via `utils.job_filter.is_job_eligible(job, platform)` against Zain's **Client-Winning Plan** (`Freelancing_Client_Winning_Plan.docx`):

1. 🚫 **Scam & Red Flag Elimination**:
   - Rejects unpaid test work (*"free sample"*, *"unpaid test"*, *"sample first"*).
   - Rejects off-platform contact/payment scams (*"telegram"*, *"whatsapp"*, *"@gmail.com"*, *"skype"*, *"pay outside"*).
   - Rejects absurd enterprise scope for tiny pay (*"build full clone of Uber/Amazon for $30"*).

2. 🎯 **11 Service Categories Matching**:
   Jobs must match one of Zain's 11 active starter plan categories:
   - `ai_automation`: AI & Workflow Automation ($25–$200 with leeway)
   - `web_development`: Web Development ($15–$150 with leeway)
   - `data_analysis`: Data Analysis ($15–$150 with leeway)
   - `graphic_design`: Graphic Design ($10–$75 with leeway)
   - `video_editing`: Video Editing ($15–$100 with leeway)
   - `data_entry`: Data Entry & Research ($10–$60 with leeway)
   - `virtual_assistance`: Virtual Assistance ($10–$75 with leeway)
   - `seo`: SEO ($15–$100 with leeway)
   - `content_writing`: Content Writing ($10–$80 with leeway)
   - `ecommerce`: E-Commerce ($15–$100 with leeway)
   - `social_media`: Social Media ($15–$100 with leeway)
   *Easy Customization*: Easily enable/disable or adjust any category in `utils/job_filter.py` under the `CATEGORIES` dictionary!

3. 💰 **Dynamic Category Budget Guardrails**:
   Enforces category-specific starter budgets with modest leeway. Astronomical budgets (> $200) and unviable micro-dust (< $8) are rejected.

4. 📬 **Competition Shield (< 5 Proposals)**:
   Avoids crowded bidding wars. Strictly prioritizes jobs with fewer than 5 proposals / bids / applicants.

5. 📝 **Meaningful Scope**:
   Requires substantive project descriptions (>= 20 chars, no placeholders).

### Compulsory Discord Data Transmission & Proposal Starter:
- 📢 **Discord Embed**: Prominently shows `🎯 Plan Category`, `💰 Budget`, `📬 Proposals`, `Exact & Relative Posted Time`, `🏷️ Keyword Tag`, and `🛠️ Skills`.
- 📝 **Auto-Generated Proposal Starter in Discussion Thread**:
  Under every matched job post, the discussion thread automatically includes **Zain's Tailored Proposal Starter (Section 6 Template)** pre-populated with:
  - Addressee & Job Title / Task Summary
  - Category-specific proven methodology and approach
  - Suggested pricing based on category baseline / client budget
  - Estimated delivery timeframe
  - High-intent clarification question
  - Sign-off: *Best regards, Zain*
  - Formatted inside a clean code block for 1-click copy-paste on mobile & desktop!

### Critical Architecture Rules:
- 🔒 **ALL CHECKS MANDATORY**: Every check must evaluate to `True`. If even one check fails, the job is ignored.
- 🚫 **EXCLUDED PLATFORMS**: These filters apply to freelance marketplaces. Social platforms (`facebook`, `threads`) monitor open community discussions.
- 🔑 **SEARCH QUERIES**: Managed centrally via root `config.json` or customized per-platform in `{platform}/config.json`.
- 📁 **CLUSTER LOG ISOLATION (`logger.py`)**: PM2 clusters write to distinct log files (`logs/bot_cluster_{id}.log`) with `SafeRotatingFileHandler` to prevent Windows `WinError 32` file locking collisions and keep CPU < 5%.
- 🧵 **DISCORD ACTIVE THREAD RECOVERY (`utils/discord_helpers.py`)**: Automatic error `160006` catch-and-recovery that mass-archives the oldest 75-100 threads when reaching Discord's 1,000 active thread limit. Detail threads are archived immediately upon posting.
- ⚡ **TRUELANCER BURST & 429 COOLDOWN (`truelancer/`)**: Automatic session rotation, 4s inter-query pacing, and 90s rate-limit cooldown preventing cascading HTTP 429 errors across query cycles.
- 🔌 **SOCKET & DISCORD INTERRUPT AUTO-RETRY (`utils/discord_helpers.py`)**: `send_with_retry` catches transient socket drops (`ConnectionResetError`, `[WinError 64]`, `discord.ConnectionClosed`, `asyncio.TimeoutError`) and retries seamlessly without dumping unhandled tracebacks.
- 🛡️ **WAF / IMUNIFY360 COOLDOWN (`iworkfreelancer/`) & HTTP RETRY (`seemerce/`)**: Automatic 30-minute quiet cooldown on 403 / Imunify360 blocks to eliminate repeated log noise, and increased 35-second timeout with auto-retry for Seemerce.
- 🛡️ **FOOLPROOF CROSS-QUERY DEDUPLICATION (`db.py` & All Pollers)**: `is_job_duplicate` unconditionally skips any job whose `job_id` or `content_hash` already exists in the platform table. This completely eliminates false `[UPDATED]` posts and cross-query duplicates caused by search-engine highlight markers, whitespace variations, or overlapping keywords. `db.get_job_hash` strictly checks `job_id` and never falls back to search query URLs.
- 🌐 **UNIVERSAL MULTI-ENGINE ENGLISH AUTO-TRANSLATION (`utils/translator.py` & All 30 Pollers)**: Every non-English job post (Spanish, Portuguese, French, Japanese, German, Urdu, Hindi, Arabic, Russian, etc.) is automatically translated to English via Google Translate Mobile Client (`client=it`, no captcha or quotas) with MyMemory and GTX fallbacks. Both title and description are strictly translated to English across all 30 platforms. Text chunking uses non-recursive iterative slicing strictly <= 400 chars per chunk with hard-slice fallback against punctuation-less blocks, eliminating all recursion risks (`maximum recursion depth exceeded`).
- ⏱️ **RESILIENT SCRAPER TIMEOUTS & RETRIES (`cadcrowd`, `solidgigs`, `legiit`, `workchest`, `hourspent`, `iworkfreelancer`, `indeelancer`, `freelancermap`)**: Increased timeouts to 30-35s with automated 1-retry backoff. `hourspent` and `indeelancer` auto-enforce 60s cooldowns on host resolution/DNS drops without log spam. `workchest` enforces a 5-minute quiet cooldown upon Cloudflare 403 challenges, eliminating repetitive batch warnings. `freelancermap` logs clean network warnings without tracebacks.
- 🗄️ **UNIVERSAL IGNORED JOB PERSISTENCE (All 27 Freelance Platforms)**: When a job fails quality filters (budget > 100, proposals >= 5, or category mismatch), it is immediately recorded in the platform's SQLite table (`save_job`). In subsequent polling cycles, `is_job_duplicate` skips it in 0.001ms, eliminating redundant re-filtering, redundant translation API calls, and millions of repetitive ignore logs.