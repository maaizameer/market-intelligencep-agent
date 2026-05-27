import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import json
import requests
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
from config import supabase, CURRENCY
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse


def extract_price(text: str) -> float | None:
    """Clean and extract a float price from any string, supporting multiple currencies"""
    if not text:
        return None
    cleaned = text.replace(",", "")
    # Remove common currency prefixes/symbols to avoid stray characters (especially periods)
    for prefix in ["Rs.", "Rs", "PKR", "USD", "EUR", "GBP", "$", "£", "€"]:
        cleaned = cleaned.replace(prefix, "")
    
    try:
        import re
        # Find the first sequence of digits potentially followed by a decimal point and more digits
        match = re.search(r'\d+(?:\.\d+)?', cleaned)
        if match:
            price = float(match.group())
            return price if price > 0 else None
        return None
    except:
        return None


def extract_product_data(card) -> dict:
    """
    Dynamically extract product name, price, url, stock from any card element.
    Tries multiple strategies in order of reliability.
    """
    name = None
    price = None
    url = None
    in_stock = True

    # ── Strategy 1: Structured data attributes ──
    for attr in ["data-gtmdata", "data-product", "data-item", "data-layer"]:
        raw = card.get(attr)
        if raw:
            try:
                gtm = json.loads(raw)
                name = name or gtm.get("name") or gtm.get("product_name") or gtm.get("title")
                price = price or extract_price(str(gtm.get("price", "") or gtm.get("sale_price", "")))
            except:
                pass

    # ── Strategy 1b: data-price attributes (Shopify stores) ──
    for attr in ["data-price", "data-sale-price", "data-regular-price", "data-product-price"]:
        val = card.get(attr)
        if val:
            try:
                p = float(val)
                if p > 10000:  # Shopify stores in cents
                    price = price or round(p / 100, 2)
                else:
                    price = price or p
            except:
                pass

    # ── Strategy 2: JSON-LD structured data inside the card ──
    json_ld = card.select_one('script[type="application/ld+json"]')
    if json_ld:
        try:
            data = json.loads(json_ld.string)
            name = name or data.get("name")
            price = price or extract_price(str(data.get("price", "") or data.get("offers", {}).get("price", "")))
        except:
            pass

    # ── Strategy 3: Meta tags inside card ──
    meta_name = card.select_one('meta[itemprop="name"]')
    meta_price = card.select_one('meta[itemprop="price"]')
    if meta_name:
        name = name or meta_name.get("content")
    if meta_price:
        price = price or extract_price(meta_price.get("content", ""))

    # ── Strategy 4: Common HTML selectors ──
    if not name:
        for selector in [".pdp-link a", "h2", "h3", "h4", ".product-title", ".card__heading",
                         ".product-name", ".title", ".name", "[class*='title']", "[class*='name']"]:
            el = card.select_one(selector)
            if el and el.get_text(strip=True):
                name = el.get_text(strip=True)
                break

    if not price:
        for selector in [".value.cc-price", ".price--sale", ".price__sale", ".price-item--sale",
                         ".sale-price", ".special-price", "[class*='sale']", ".price__regular",
                         ".price-item--regular", ".price", "span.money", ".amount", "[class*='price']"]:
            el = card.select_one(selector)
            if el:
                children = el.select("span, ins, strong")
                target = children[-1] if children else el
                p = extract_price(target.get_text(strip=True))
                if p:
                    price = p
                    break

    # ── Extract URL ──
    link = card.select_one("a[href]")
    if link:
        href = link["href"]
        url = href if href.startswith("http") else None
        if not url and href.startswith("/"):
            url = href

    # ── Check stock ──
    card_text = card.get_text().lower()
    if any(phrase in card_text for phrase in ["sold out", "out of stock", "unavailable"]):
        in_stock = False

    return {"name": name, "price": price, "url": url, "in_stock": in_stock}


async def scrape_shopify_store(brand: dict) -> list:
    """Use Shopify's built-in JSON API for stores that support it"""
    base_url = f"{urlparse(brand['website_url']).scheme}://{urlparse(brand['website_url']).netloc}"
    api_url = f"{base_url}/collections/new-in/products.json?limit=20"

    print(f"  Trying Shopify API: {api_url}")

    try:
        response = requests.get(api_url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }, timeout=15)

        if response.status_code != 200:
            print(f"  Shopify API returned {response.status_code}")
            return []

        data = response.json()
        products_raw = data.get("products", [])
        print(f"  Shopify API returned {len(products_raw)} products")

        products = []
        for p in products_raw:
            variants = p.get("variants", [])
            price = float(variants[0]["price"]) if variants else None
            in_stock = any(v.get("available", True) for v in variants)

            products.append({
                "brand_id": brand["id"],
                "product_name": p.get("title"),
                "price": price,
                "currency": CURRENCY,
                "url": f"{base_url}/products/{p.get('handle')}",
                "in_stock": in_stock,
                "scraped_at": datetime.now(timezone.utc).isoformat()
            })

        return products

    except Exception as e:
        print(f"  Shopify API error: {e}")
        return []


async def scrape_brand_products(brand: dict) -> list:
    """Scrape products from a brand's new arrivals page"""
    products = []
    base_url = f"{urlparse(brand['website_url']).scheme}://{urlparse(brand['website_url']).netloc}"

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })

        print(f"  Visiting {brand['name']} at {brand['website_url']}")

        try:
            # ── Try Shopify API first ──
            shopify_products = await scrape_shopify_store(brand)
            if shopify_products:
                return shopify_products

            # ── Fall back to Playwright scraping ──
            await page.goto(brand['website_url'], timeout=60000, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)

            try:
                await page.wait_for_selector("[class*='price'], .price, span.money", timeout=8000)
            except:
                pass

            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")

            card_selectors = [
                ".product-card", ".product-item", ".product_card",
                ".product-tile", ".card-wrapper", ".product",
                "li.grid__item", "article", "[class*='product-card']",
                "[class*='product-item']", "[class*='ProductCard']"
            ]

            product_cards = []
            for selector in card_selectors:
                found = soup.select(selector)
                if len(found) >= 3:
                    product_cards = found
                    print(f"  Matched selector: '{selector}' -> {len(found)} cards")
                    break

            if not product_cards:
                print(f"  No product cards found for {brand['name']}")
                return []

            for card in product_cards[:20]:
                data = extract_product_data(card)

                if data["url"] and not data["url"].startswith("http"):
                    data["url"] = base_url + data["url"]

                if data["name"]:
                    products.append({
                        "brand_id": brand["id"],
                        "product_name": data["name"],
                        "price": data["price"],
                        "currency": CURRENCY,
                        "url": data["url"],
                        "in_stock": data["in_stock"],
                        "scraped_at": datetime.now(timezone.utc).isoformat()
                    })

        except Exception as e:
            print(f"  ERROR scraping {brand['name']}: {e}")

        finally:
            await browser.close()

    return products


def save_products(products: list, brand_id: str):
    """Save scraped products — skip duplicates by product name"""
    if not products:
        print("  No products to save.")
        return

    one_week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()

    existing = supabase.table("product_snapshots")\
        .select("product_name")\
        .eq("brand_id", brand_id)\
        .gte("scraped_at", one_week_ago)\
        .execute().data

    existing_names = {r["product_name"] for r in existing}

    seen = set()
    unique_products = []
    for p in products:
        name = p["product_name"]
        if name and name not in seen and name not in existing_names:
            seen.add(name)
            unique_products.append(p)

    if not unique_products:
        print("  No new products to save.")
        return

    result = supabase.table("product_snapshots").insert(unique_products).execute()
    print(f"  Saved {len(result.data)} unique products to DB")


async def run_product_scraper():
    print("=== Product Scraper Starting ===")
    brands = supabase.table("brands").select("*").execute().data

    for brand in brands:
        print(f"\nScraping: {brand['name']}")
        products = await scrape_brand_products(brand)
        save_products(products, brand["id"])
        print(f"  Done - {len(products)} products collected")

    print("\n=== Product Scraper Complete ===")


if __name__ == "__main__":
    asyncio.run(run_product_scraper())