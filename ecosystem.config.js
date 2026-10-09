/**
 * ecosystem.config.js — PM2 Process Configuration for 30+ Freelance Platforms.
 *
 * Usage:
 *   pm2 start ecosystem.config.js
 *   pm2 save
 *   pm2 startup
 *
 * Provides isolated memory limits, automatic crash recovery, and multi-process
 * clustering to comfortably scale across 30+ platforms on a modest 2-4GB VPS.
 */

module.exports = {
  apps: [
    {
      name: "freelance-bot-cluster-1",
      script: "main.py",
      args: "--cluster 1",
      interpreter: "python",
      autorestart: true,
      max_memory_restart: "1G",
      restart_delay: 10000,
      env: {
        PYTHONUNBUFFERED: "1",
        PYTHONIOENCODING: "utf-8",
        BOT_CLUSTER: "1",
      },
    },
    {
      name: "freelance-bot-cluster-2",
      script: "main.py",
      args: "--cluster 2",
      interpreter: "python",
      autorestart: true,
      env: {
        PYTHONUNBUFFERED: "1",
        PYTHONIOENCODING: "utf-8",
        BOT_CLUSTER: "2",
      },
    },
    {
      name: "freelance-bot-cluster-3",
      script: "main.py",
      args: "--cluster 3",
      interpreter: "python",
      autorestart: true,
      max_memory_restart: "800M",
      restart_delay: 10000,
      env: {
        PYTHONUNBUFFERED: "1",
        PYTHONIOENCODING: "utf-8",
        BOT_CLUSTER: "3",
      },
    },
    {
      name: "freelance-bot-cluster-4",
      script: "main.py",
      args: "--cluster 4",
      interpreter: "python",
      autorestart: true,
      max_memory_restart: "400M",
      restart_delay: 10000,
      env: {
        PYTHONUNBUFFERED: "1",
        PYTHONIOENCODING: "utf-8",
        BOT_CLUSTER: "4",
      },
    },
    {
      name: "freelance-bot-cluster-5",
      script: "main.py",
      args: "--cluster 5",
      interpreter: "python",
      autorestart: true,
      max_memory_restart: "400M",
      restart_delay: 10000,
      env: {
        PYTHONUNBUFFERED: "1",
        PYTHONIOENCODING: "utf-8",
        BOT_CLUSTER: "5",
      },
    },
  ],
};
