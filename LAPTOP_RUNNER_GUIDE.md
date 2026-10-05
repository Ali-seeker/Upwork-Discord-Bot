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

## 🚀 How to Run the Bot on Your Laptop

### Method 1: Run All Platforms (Recommended)
Open **PowerShell** or **Command Prompt** in the project directory:
```powershell
cd E:\Upwork-Discord-Bot
python main.py --all
```

### Method 2: Run in Clusters (Separate Windows)
- **Window 1 (Freelance Marketplaces):**
  ```powershell
  python main.py --cluster 1
  ```
- **Window 2 (Social & Latin America):**
  ```powershell
  python main.py --cluster 2
  ```

---

## 🔄 Optional: Automatically Start Bot on Windows Boot

If you want the bot to automatically start running whenever you turn on or restart your laptop:

1. Press `Win + R`, type:
   ```text
   shell:startup
   ```
   and press **Enter**. This opens your Windows Startup folder.
2. Inside that folder, right-click ➔ **New** ➔ **Shortcut**.
3. For the target, enter:
   ```text
   cmd.exe /c "cd /d E:\Upwork-Discord-Bot && python main.py --all"
   ```
4. Name the shortcut `Start Discord Bot` and click **Finish**.

Now whenever your laptop turns on, the bot will launch automatically.

---

## 🌐 Comparison: Laptop vs. Cloud VPS ($4/mo)

If you eventually prefer not to keep your personal laptop running 24/7:

| Feature | Your Laptop | Cloud VPS (Hetzner / DO) |
| :--- | :--- | :--- |
| **Cost** | Free ($0) | ~$4 – $5 / month |
| **Can you shut down your PC?** | No (laptop must stay on) | **Yes (server runs independently)** |
| **Internet Dependency** | Home Wi-Fi | 100% uptime data center |
| **Hardware Wear** | Uses laptop battery/fan | Zero wear on your PC |
