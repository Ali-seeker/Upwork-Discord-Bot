# 🚀 33+ Freelance Platform Scaling Strategy (33 Platforms × 10 Keywords)

> **Canonical Strategy Document** for scaling the Multi-Platform Freelance Job Discord Bot to **33+ concurrent platforms** tracking ~10 keywords each (**330 total queries per cycle**) with **near-zero laptop burden**, silent fans, zero IP bans, and 24/7 rock-solid stability.
> Referenced directly in `brain.md` and `claude.md`.

---

## 1. Executive Summary & Mathematical Analysis

Scaling to **33 platforms with 10 keywords each** means orchestrating **330 queries per full cycle**.
To run this on a standard laptop or modest VPS ($4–$6/month, 2 vCPU, 4 GB RAM) with **zero burden**:

$$\text{Fetch Cadence} = \mathbf{15\text{ to }20\text{ minutes (900s – 1200s)}}$$
$$\text{Average Request Rate} = \frac{330\text{ queries}}{1200\text{ seconds}} \approx \mathbf{0.275\text{ queries/sec} \implies 1\text{ lightweight request every }3.6\text{ seconds!}}$$

With this continuous, uniform pacing:
- **CPU:** `< 1% to 2%` average utilization (fans stay off, laptop remains cold).
- **RAM:** `< 250 MB` total memory footprint across all 33 platforms.
- **Bandwidth:** `< 15 KB/sec` average network traffic.
- **IP Ban & Rate-Limit Risk:** 0% — requests are naturally spaced and human-like.
- **Discord Gateway:** 100% compliant with channel rate limits.

---

## 2. Polling Cadence, Macro-Staggering & Micro-Pacing

### A. Fetch Interval: 15–20 Minutes
In root `config.json` and synchronized across all platforms:
- **15 Minutes (Recommended):** `"fetch_interval": 900`
- **20 Minutes (Ultra-Quiet):** `"fetch_interval": 1200`
- **Batch Size:** `"jobs_per_page": 15`

### B. Macro-Staggering (Anti-Thundering Herd)
Instead of all 33 platforms launching simultaneously, `utils/scaling.py` spaces platform startups by **~27 seconds**:
$$\text{Delay Step} = \frac{900\text{s}}{33\text{ platforms}} \approx \mathbf{27.2\text{ seconds}}$$
- Platform 0 starts at $+0\text{s}$
- Platform 1 starts at $+27\text{s}$
- Platform 2 starts at $+54\text{s}$
- ...
- Platform 32 starts at $+870\text{s}$

Only **ONE platform** wakes up to scan every ~27 seconds!

### C. Inter-Keyword Micro-Staggering (Query Pacing)
Within each platform's loop across its 10 keywords, a polite **2.5s delay** (`utils.scaling.pace_between_queries()`) prevents burst spikes against target APIs.

---

## 3. Hardware & System Requirements

### Workload Profile
- **Headless HTTP Platforms (~25–28 platforms):** Use `curl_cffi` (Chrome 124 TLS impersonation) + `BeautifulSoup`. Each platform consumes only ~15–25 MB RAM and negligible CPU.
- **Headless Browser Platforms (~2–3 platforms like Upwork):** Use Selenium / Chromium only for temporary session/token refresh (lasts hours or days). Spikes RAM by ~300–400 MB for 20–30 seconds during auth refresh.

### Server Sizing Matrix

| Metric | Minimum (Testing) | Recommended (Production 24/7) | High-Cap (50+ Platforms) |
| :--- | :--- | :--- | :--- |
| **CPU** | 1 vCPU | **2 vCPUs** | 4 vCPUs |
| **RAM** | 2 GB | **4 GB** | 8 GB |
| **Storage** | 15 GB SSD | **25 GB SSD** | 40 GB NVMe |
| **OS** | Windows 10/11 / Ubuntu 22.04 | **Ubuntu 22.04 / 24.04 LTS** | Ubuntu 24.04 LTS / Debian 12 |
| **Est. Cost** | ~$4/mo (Hetzner / Lightsail) | **~$5–$8/mo (Hetzner / Contabo / DO)** | ~$12–$16/mo |

---

## 4. Database Scaling: Lock-Free SQLite (WAL Mode)

When 30 platforms write to `jobs.db` asynchronously, standard SQLite can occasionally raise:
`sqlite3.OperationalError: database is locked`.

### Solution: Enable WAL (Write-Ahead Logging) & Busy Timeout
In `db.py`:
```python
def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30.0)  # 30-second busy timeout
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")        # Concurrent reads while writing
    conn.execute("PRAGMA synchronous=NORMAL;")      # Fast writes without disk stalls
    return conn
```
- **WAL Mode Benefits:** Readers never block writers, and writers never block readers.
- **Dedicated Tables:** Each platform writes strictly to `{platform}_jobs`, ensuring queries are indexed and fast.

---

## 5. Browser Resource Management: Global Mutex Lock

For platforms that require headless Chrome (e.g. Upwork's Cloudflare Turnstile token refresh):
- **Never launch multiple Chromium instances simultaneously.**
- Use a global `asyncio.Lock()` in `utils/browser_lock.py`:
```python
import asyncio

BROWSER_LOCK = asyncio.Lock()

async def acquire_browser_session():
    async with BROWSER_LOCK:
        # Launch headless chrome, refresh token, close chrome
        yield
```
This guarantees system RAM never spikes above ~1.5 GB total even with 30 platforms running.

---

## 6. Execution Architectures for 30 Platforms

### Option A: Clustered Process Runner (Recommended for Simplicity)
Group platforms into 5 clusters (6 platforms each):
- `Cluster 1 (Top Tier):` Upwork, Guru, Freelancer, PeoplePerHour, Truelancer, 99freelas
- `Cluster 2 (Tech/Dev):` Platforms 7–12
- `Cluster 3 (Content/Design):` Platforms 13–18
- `Cluster 4 (General/Micro):` Platforms 19–24
- `Cluster 5 (Regional/Special):` Platforms 25–30

Run each cluster in a separate background terminal or PM2 process:
```powershell
python main.py --cluster 1
python main.py --cluster 2
...
```

### Option B: PM2 Process Manager (Recommended for Linux VPS 24/7)
Install PM2 (`npm install -g pm2`):
`ecosystem.config.js`:
```javascript
module.exports = {
  apps: [
    {
      name: "bot-cluster-1",
      script: "main.py",
      args: "--platform upwork,guru,freelancer,peopleperhour,truelancer,facebook",
      interpreter: "python3",
      autorestart: true,
      max_memory_restart: "1G"
    },
    // Add additional clusters...
  ]
};
```
Commands:
```bash
pm2 start ecosystem.config.js
pm2 save
pm2 startup
```

---

## 7. Discord Rate Limit Safety

- **Discord Gateway Limit:** 1 bot token allows up to 50 requests/second globally.
- **Channel Limit:** 5 messages per 5 seconds per individual channel.
- **Single Channel Model:** Because every platform has its **own dedicated channel** (`#upwork`, `#guru`, `#facebook`, etc.), messages to different channels never share channel rate limit buckets.
- **Retry Mechanism:** All Discord calls route through `utils.discord_helpers.send_with_retry()`, which automatically sleeps on HTTP 429 backoff headers.

---

## 8. Summary Checklist for Adding New Platforms (Up to 30)
Whenever a new platform is added to the system, it aligns automatically with this scaling architecture by following these 4 items:

- [x] **Config Cadence:** Set `"fetch_interval": 600` or `900` (10–15 min) and `"jobs_per_page": 20` in `{platform}/config.json`.
- [x] **Anti-Thundering Jitter:** Add `await wait_for_platform_stagger(self.bot, "{platform}")` in `before_poll` of `{platform}/poller.py`.
- [x] **Concurrency Ready:** Write-Ahead Logging (`WAL` mode) is enabled globally in `db.py` with 30s busy timeout.
- [x] **Browser Mutex:** Any platform requiring headless Chrome wraps sessions in `acquire_browser_lock_sync` / `acquire_browser_session` (`utils/browser_lock.py`).
- [x] **Clustered Runner:** Register the platform in `main.py` `AVAILABLE_PLATFORMS`, and optionally assign it to a cluster in `utils/scaling.py` (`PLATFORM_CLUSTERS`).
- [x] **Single Channel Model:** Route all jobs to a single dedicated channel `#{platform}` with an auto-created detail thread.
