# 💻 Laptop 24/7 Setup Guide for Discord Bot

This guide explains how to configure your **Windows laptop** so the bot can run continuously in the background—even when you close the laptop lid or step away—without going to sleep or disconnecting from Discord.

---

## ⚠️ Fundamental Rule: Laptop On vs. Shut Down

| State | Explanation | Will Bot Run? |
| :--- | :--- | :--- |
| **Laptop ON (Lid Open)** | Normal usage. Python process is active. | **YES ✅** |
| **Lid Closed (Plugged In)** | Screen is off, but CPU and Wi-Fi stay active (*requires settings below*). | **YES ✅** |
| **Sleep / Hibernate** | Windows pauses CPU and disconnects network to save battery. | **NO ❌** |
| **Shut Down / Powered Off** | Zero electricity, CPU stopped. | **NO ❌** |

> **Important:** If you completely shut down your laptop, the bot will stop. To keep the bot running while you are away or sleeping, keep your laptop **plugged into power** with the **lid closed** using the settings below.

---

## 🛠️ Step-by-Step Windows Configuration

### Step 1: Prevent Sleep When Plugged In
1. Press `Win + I` to open **Windows Settings**.
2. Click **System** ➔ **Power & battery** (or **Power & sleep**).
3. Under **Screen and sleep**:
   - **"When plugged in, turn off my screen after:"** ➔ Set to **5 minutes** or **10 minutes** (saves battery/screen life).
   - **"When plugged in, put my device to sleep after:"** ➔ Set to **Never**.

---

### Step 2: Set "Lid Close Action" to "Do Nothing"
By default, Windows puts your laptop to sleep whenever you close the lid. Change this so you can close the lid while the bot keeps running:

1. Press `Win + R` on your keyboard, type:
   ```text
   control
   ```
   and press **Enter** to open the classic Control Panel.
2. In the top-right search box of Control Panel, type **Power Options** and click it.
3. In the left sidebar, click **"Choose what closing the lid does"**.
4. Look for the column **"When plugged in"**:
   - Set **"When I close the lid"** ➔ **Do nothing**.
5. Click **Save changes** at the bottom.

*(You can leave "On battery" set to "Sleep" to protect battery life when unplugged).*

---

### Step 3: Prevent Wi-Fi from Disconnecting During Inactivity
To ensure your laptop doesn't drop the internet connection when the screen is off:

1. Right-click the **Start menu button** (Windows icon) and select **Device Manager**.
2. Expand **Network adapters**.
3. Right-click your Wi-Fi adapter (e.g. *Intel Wi-Fi*, *Realtek Wi-Fi*, etc.) and select **Properties**.
4. Go to the **Power Management** tab (if available).
5. **Uncheck**: *"Allow the computer to turn off this device to save power"*.
6. Click **OK**.

---

## 🛡️ Crash-Proof & Always-Alive Protection

The bot is equipped with a **Crash-Proof Supervisor** (`utils/resilience.py` and `start_bot_resilient.bat`) that handles all real-world edge cases:

### Case 1: Wi-Fi Disconnects (Even for Hours)
- If your home Wi-Fi drops or your router turns off for 5 minutes or 5 hours:
  1. The bot detects network loss via socket DNS probes (`1.1.1.1` & `8.8.8.8`).
  2. It logs: `[RESILIENCE] 📡 Internet connection dropped. Pausing bot operations...`
  3. The bot **does not crash or exit**. It quietly pauses in the background without consuming CPU.
  4. As soon as Wi-Fi reconnects, it logs `🟢 Internet restored!` and automatically resumes all platform polling loops and Discord alerts seamlessly.

### Case 2: Laptop Turned Off / Abrupt Shutdown / Battery Dies
- If your laptop turns off suddenly:
  1. **Zero Data Corruption:** SQLite operates in Write-Ahead Logging (`WAL`) mode with automatic integrity checking (`verify_database_integrity()`) on boot. Any pending writes are safely recovered.
  2. **Auto-Recovery on Turn-On:** Using `install_laptop_autostart.bat`, the watchdog automatically launches the moment Windows boots up, waits for Wi-Fi to establish, and starts the bot without you needing to do anything.

### Case 3: System Sleep & Wake-Up
- When your laptop wakes from sleep, Windows takes 5–10 seconds to re-acquire DHCP and connect to Wi-Fi. The bot gracefully handles the temporary socket delay and resumes polling.

---

## 🚀 How to Run the Bot on Your Laptop

### Method 1: Double-Click the Always-Alive Watchdog (Recommended)
Simply double-click **`start_bot_resilient.bat`** in the project folder.
- It verifies internet connectivity.
- Launches all platforms.
- If anything ever stops or disconnects, it waits 10 seconds and automatically restarts!

### Method 2: One-Click Auto-Start on Laptop Boot
Double-click **`install_laptop_autostart.bat`**.
- This automatically registers the watchdog in your Windows Startup folder.
- Every time you turn on or restart your laptop, the bot will launch in the background automatically!
*(To remove it later, simply double-click `uninstall_laptop_autostart.bat`).*

### Method 3: Command Line (PowerShell)
```powershell
cd E:\Upwork-Discord-Bot
python main.py --all
```

---

## 🌐 Comparison: Laptop vs. Cloud VPS ($4/mo)

If you eventually prefer not to keep your personal laptop running 24/7:

| Feature | Your Laptop | Cloud VPS (Hetzner / DO) |
| :--- | :--- | :--- |
| **Cost** | Free ($0) | ~$4 – $5 / month |
| **Can you shut down your PC?** | No (laptop must stay on) | **Yes (server runs independently)** |
| **Internet Dependency** | Home Wi-Fi | 100% uptime data center |
| **Hardware Wear** | Uses laptop battery/fan | Zero wear on your PC |
