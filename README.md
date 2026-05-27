# 🚀 AI-Powered Market Intelligence Agent
> An automated, zero-maintenance e-commerce scraper, change detector, and weekly email reporting pipeline running 100% on autopilot.

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/playwright-v1.60-green.svg)](https://playwright.dev/)
[![Database](https://img.shields.io/badge/database-Supabase-emerald.svg)](https://supabase.com/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

This agent acts as an autonomous market analyst for e-commerce stores. Every week, it scrapes your custom target brands, stores historical product snapshots, detects visual and database-level changes, formats a beautiful responsive HTML digest, and emails it directly to the user.

---

## 📌 Architecture & Workflow

Here is how the agent works under the hood:

```mermaid
graph TD
    A[GitHub Actions / Local Scheduler] -->|Trigger weekly| B[main.py Orchestrator]
    B -->|Step 1: Scrape| C[product_scraper.py]
    C -->|Shopify JSON API / Playwright fallback| D[Extract Products]
    D -->|Insert Snapshots| E[(Supabase DB)]
    
    B -->|Step 2: Detect Changes| F[change_detector.py]
    E -->|Fetch Latest 2 Snapshots| F
    F -->|Analyze pricing, stock, & new arrivals| G[report_builder.py]
    G -->|Compile HTML Digest| H[email_sender.py]
    H -->|SMTP SSL| I[Send Weekly Report Email]
```

---

## ⚡ Key Features

* **Dual-Scraping Strategy**: Tries fast Shopify JSON APIs first, falling back to fully-rendered Playwright Chromium browser scraping for standard storefronts.
* **Intelligent Product Extraction**: Dynamically parses JSON-LD, metadata tags, and common HTML classes (robust against website layout updates).
* **Weekly Change Tracking**: Compares the absolute latest week-over-week snapshots, detecting:
  * 🆕 New Arrivals
  * 📉 Price Drops (including discount percentage)
  * 📈 Price Increases
  * ❌ Sold Out items
  * ✅ Back-in-Stock items
* **Dynamic HTML Reporter**: Generates a mobile-responsive, CSS-styled email digest including brand-by-brand breakdowns and summary metrics cards.
* **100% Autopilot**: Configured to run on GitHub Actions completely free with zero maintenance or hardware requirements.

---

## ⚙️ Customization: Tracking Any Brand in the World

The agent is designed to be completely brand-agnostic and work seamlessly with any e-commerce storefront. It uses a **two-tier universal scraper** to dynamically extract product details without needing custom selectors written for every website:

1. **Shopify JSON API Tier**: The agent automatically detects if the target website runs on Shopify. If it does, it queries Shopify's public `/collections/new-in/products.json` endpoint to fetch name, price, variants, availability, and URL directly. This is extremely fast and robust against layout changes.
2. **Universal HTML Parser Tier**: If the website is a custom or non-Shopify platform, the agent falls back to a headless Playwright browser. It waits for prices to load and scans the DOM using a heuristic list of common product card selectors (`.product-card`, `.product-item`, `.card-wrapper`, etc.) and microdata/schema tags (`application/ld+json`, `itemprop="price"`, `itemprop="name"`).

### How to add your target brands:
1. Open your **Supabase Dashboard**.
2. Go to the **Table Editor** and select the `brands` table.
3. Add a new row:
   - `name`: The brand name (e.g., `Nike`, `Zara`, or `Zara Home`).
   - `website_url`: The URL to their new arrivals or collections landing page.
4. Run `python main.py` or trigger the GitHub Action.

*The universal parser will automatically parse the products, save snapshots, and dynamically include the new brand in your weekly email breakdown!*

---

## 🛠️ Technology Stack

* **Core Language**: Python (3.11+)
* **Scraping Engine**: Playwright (Async), BeautifulSoup4, Requests
* **Database**: Supabase (PostgreSQL Client)
* **Email Protocols**: `smtplib` (SSL over port 465)
* **Automation**: GitHub Actions (YAML Workflows)

---

## 🚀 Getting Started

### 1. Local Setup
Clone this repository and create a virtual environment:
```bash
git clone https://github.com/your-username/market-intelligence-agent.git
cd market-intelligence-agent

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
playwright install chromium --with-deps
```

### 2. Database Schema Setup
To set up your database tables instantly in Supabase:
1. Go to your **Supabase Dashboard** > **SQL Editor** > **New Query**.
2. Copy, paste, and run the following SQL script to create the necessary tables and populate them with the default brands:

```sql
-- 1. Create Brands Table
CREATE TABLE brands (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    website_url TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 2. Create Product Snapshots Table
CREATE TABLE product_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_id UUID REFERENCES brands(id) ON DELETE CASCADE NOT NULL,
    product_name TEXT NOT NULL,
    price NUMERIC,
    currency TEXT DEFAULT 'USD' NOT NULL, -- Set this to match your configured currency
    url TEXT,
    in_stock BOOLEAN DEFAULT true NOT NULL,
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 3. Populate Target Brands (Example)
INSERT INTO brands (name, website_url) VALUES 
('Shopify Store Example', 'https://your-shopify-brand.com/collections/new-in'),
('Custom Store Example', 'https://your-custom-brand.com/new-arrivals')
ON CONFLICT (website_url) DO NOTHING;
```

### 3. Configuration
Copy the `.env.example` file to create your own configuration file:
```bash
cp .env.example .env
```
Open `.env` and fill in your keys:
```env
SUPABASE_URL=your-supabase-url
SUPABASE_KEY=your-supabase-service-key
GROQ_API_KEY=your-groq-api-key             # Optional: Leave empty to bypass AI analyst corner
GMAIL_SENDER=your-sender-email@gmail.com
GMAIL_APP_PASSWORD=your-gmail-16-char-app-password
RECIPIENT_EMAIL=your-recipient@gmail.com
CURRENCY=USD                               # Optional: Currency prefix in reports (e.g. USD, EUR, GBP)
```

### 3. Run Locally
Execute the unified orchestrator script:
```bash
python main.py
```
This will:
1. Run the scraper.
2. Store brand snapshots in your database.
3. Compute changes.
4. Send the HTML report directly to your inbox.

---

## ☁️ Setting Up Cloud Autopilot (GitHub Actions)

Since this project has a built-in schedule, you can let GitHub run it for you completely free.

1. Create a **Private** or **Public** GitHub repository and push your code (ensure `.env` and `venv` are listed in your `.gitignore`).
2. Go to your repository settings: **Settings > Secrets and variables > Actions**.
3. Click **New repository secret** and add your environment variables:
   * `SUPABASE_URL`
   * `SUPABASE_KEY`
   * `GMAIL_SENDER`
   * `GMAIL_APP_PASSWORD`
   * `RECIPIENT_EMAIL`
   * `GROQ_API_KEY` (Optional)
   * `CURRENCY` (Optional)
4. The workflow in `.github/workflows/weekly_market_intelligence.yml` will now run automatically **every Monday at 9:00 AM UTC**!
5. To test it immediately, navigate to the **Actions** tab on GitHub, select the **Weekly Market Intelligence Agent** workflow, and click **Run workflow**.

---

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
