# 🚀 AI-Powered Market Intelligence Agent
> An automated, zero-maintenance e-commerce scraper, change detector, and weekly email reporting pipeline running 100% on autopilot.

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/playwright-v1.60-green.svg)](https://playwright.dev/)
[![Database](https://img.shields.io/badge/database-Supabase-emerald.svg)](https://supabase.com/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

This agent acts as a autonomous market analyst for e-commerce stores. Every week, it scrapes target brands (like Khaadi, Sapphire, Alkaram Studio), stores historical product snapshots, detects visual and database-level changes, formats a beautiful responsive HTML digest, and emails it directly to the user.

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

### 2. Configuration
Create a `.env` file in the root directory and add your keys (never commit this file to GitHub!):
```env
SUPABASE_URL=your-supabase-url
SUPABASE_KEY=your-supabase-service-key
GMAIL_SENDER=your-sender-email@gmail.com
GMAIL_APP_PASSWORD=your-gmail-16-char-app-password
RECIPIENT_EMAIL=your-recipient@gmail.com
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
4. The workflow in `.github/workflows/weekly_market_intelligence.yml` will now run automatically **every Monday at 9:00 AM UTC**!
5. To test it immediately, navigate to the **Actions** tab on GitHub, select the **Weekly Market Intelligence Agent** workflow, and click **Run workflow**.

---

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
