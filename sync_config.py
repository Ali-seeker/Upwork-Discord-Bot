"""
sync_config.py — Standalone CLI utility to synchronize root config.json to all platform configs.

Usage:
    python sync_config.py
    python sync_config.py --keyword "python developer"
    python sync_config.py --keyword "react" --label "React Frontend"
"""

import sys
import argparse

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from utils.config_sync import (
    load_root_config,
    save_root_config,
    sync_all_platform_configs,
    SUPPORTED_PLATFORMS,
)


def main():
    parser = argparse.ArgumentParser(
        description="Sync root config.json search keyword to all platform config.json files."
    )
    parser.add_argument(
        "--keyword",
        "-k",
        type=str,
        help="Update the search keyword in root config.json and sync immediately",
    )
    parser.add_argument(
        "--label",
        "-l",
        type=str,
        help="Optional friendly display label for the search keyword",
    )
    parser.add_argument(
        "--force",
        "-f",
        action="store_true",
        help="Force overwrite all platform configs even if unchanged",
    )

    args = parser.parse_args()

    root_data = load_root_config()

    if args.keyword:
        kw = args.keyword.strip()
        lbl = args.label.strip() if args.label else kw.title()
        root_data["search_keyword"] = kw
        root_data["search_label"] = lbl
        root_data["tracked_queries"] = [{"query": kw, "label": lbl}]
        save_root_config(root_data)
        print(f"✅ Updated root config.json with keyword: '{kw}' ({lbl})")

    res = sync_all_platform_configs(force=True)
    updated = res.get("updated_platforms", [])

    print("\n" + "=" * 60)
    print(f"🔄 Platform Config Sync Complete! ({len(updated)}/{len(SUPPORTED_PLATFORMS)} platforms updated)")
    print("=" * 60)
    for p in updated:
        print(f"  • {p}/config.json -> Synced successfully")
    print(f"\nActive Searching Keyword: '{root_data.get('search_keyword')}'")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
