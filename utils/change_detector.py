import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import supabase
from datetime import datetime, timezone, timedelta


def get_latest_two_snapshots(brand_id: str) -> tuple[list, list]:
    """
    Get this week's and last week's product snapshots for a brand.
    Returns (current_week, last_week)
    """
    now = datetime.now(timezone.utc)
    one_week_ago = (now - timedelta(days=7)).isoformat()
    two_weeks_ago = (now - timedelta(days=14)).isoformat()

    # Current week snapshot
    current = supabase.table("product_snapshots")\
        .select("*")\
        .eq("brand_id", brand_id)\
        .gte("scraped_at", one_week_ago)\
        .order("scraped_at", desc=True)\
        .execute().data

    # Last week snapshot
    previous = supabase.table("product_snapshots")\
        .select("*")\
        .eq("brand_id", brand_id)\
        .gte("scraped_at", two_weeks_ago)\
        .lt("scraped_at", one_week_ago)\
        .order("scraped_at", desc=True)\
        .execute().data

    return current, previous


def detect_changes(brand: dict) -> dict:
    """
    Compare this week vs last week for a brand.
    Returns a dict of all detected changes.
    """
    current, previous = get_latest_two_snapshots(brand["id"])

    changes = {
        "brand": brand["name"],
        "new_products": [],
        "price_drops": [],
        "price_increases": [],
        "sold_out": [],
        "back_in_stock": [],
        "summary": {}
    }

    # If no previous data, everything is new
    if not previous:
        changes["new_products"] = [
            {
                "name": p["product_name"],
                "price": p["price"],
                "url": p["url"]
            }
            for p in current if p["product_name"]
        ]
        changes["summary"] = {
            "total_current": len(current),
            "total_previous": 0,
            "new_count": len(changes["new_products"]),
            "price_drop_count": 0,
            "price_increase_count": 0,
            "sold_out_count": 0,
            "back_in_stock_count": 0
        }
        return changes

    # Build lookup dicts by product name
    current_by_name = {}
    for p in current:
        name = p["product_name"]
        if name and name not in current_by_name:
            current_by_name[name] = p

    previous_by_name = {}
    for p in previous:
        name = p["product_name"]
        if name and name not in previous_by_name:
            previous_by_name[name] = p

    # ── Detect new products ──
    for name, product in current_by_name.items():
        if name not in previous_by_name:
            changes["new_products"].append({
                "name": name,
                "price": product["price"],
                "url": product["url"]
            })

    # ── Detect price changes and stock changes ──
    for name, current_product in current_by_name.items():
        if name not in previous_by_name:
            continue

        prev_product = previous_by_name[name]

        # Price changes
        curr_price = current_product.get("price")
        prev_price = prev_product.get("price")

        if curr_price and prev_price and curr_price != prev_price:
            change_pct = round(((curr_price - prev_price) / prev_price) * 100, 1)
            entry = {
                "name": name,
                "old_price": prev_price,
                "new_price": curr_price,
                "change_pct": change_pct,
                "url": current_product["url"]
            }
            if curr_price < prev_price:
                changes["price_drops"].append(entry)
            else:
                changes["price_increases"].append(entry)

        # Stock changes
        curr_stock = current_product.get("in_stock")
        prev_stock = prev_product.get("in_stock")

        if prev_stock and not curr_stock:
            changes["sold_out"].append({
                "name": name,
                "price": curr_price,
                "url": current_product["url"]
            })
        elif not prev_stock and curr_stock:
            changes["back_in_stock"].append({
                "name": name,
                "price": curr_price,
                "url": current_product["url"]
            })

    changes["summary"] = {
        "total_current": len(current_by_name),
        "total_previous": len(previous_by_name),
        "new_count": len(changes["new_products"]),
        "price_drop_count": len(changes["price_drops"]),
        "price_increase_count": len(changes["price_increases"]),
        "sold_out_count": len(changes["sold_out"]),
        "back_in_stock_count": len(changes["back_in_stock"])
    }

    return changes


def run_change_detection() -> list:
    """Run change detection for all brands and return results"""
    print("=== Change Detection Starting ===")
    brands = supabase.table("brands").select("*").execute().data

    all_changes = []
    for brand in brands:
        print(f"\nAnalyzing: {brand['name']}")
        changes = detect_changes(brand)
        all_changes.append(changes)

        s = changes["summary"]
        print(f"  New products:      {s['new_count']}")
        print(f"  Price drops:       {s['price_drop_count']}")
        print(f"  Price increases:   {s['price_increase_count']}")
        print(f"  Sold out:          {s['sold_out_count']}")
        print(f"  Back in stock:     {s['back_in_stock_count']}")

    print("\n=== Change Detection Complete ===")
    return all_changes


if __name__ == "__main__":
    results = run_change_detection()

    # Print full results for first brand as sample
    import json
    print("\n=== SAMPLE OUTPUT (first brand) ===")
    print(json.dumps(results[0], indent=2))