import asyncio
import sys
import os

# Ensure project root is in the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.product_scraper import run_product_scraper
from email_sender import send_report


async def main():
    print("==================================================")
    print("[START] STARTING WEEKLY MARKET INTELLIGENCE AGENT")
    print("==================================================")

    # 1. Run Scraper
    try:
        print("\n--- STEP 1: Running Brand Product Scraper ---")
        await run_product_scraper()
        print("[SUCCESS] Scraper completed successfully.")
    except Exception as e:
        print(f"[ERROR] Scraper failed with error: {e}", file=sys.stderr)
        # We don't want to stop execution if scraper failed for one brand,
        # but if the whole scraper crashes we should probably still try to send whatever reports we have.
        # Alternatively, we can fail early. Let's fail early since without the snapshot the report is incomplete.
        print("[WARNING] Pipeline aborted due to scraper failure.", file=sys.stderr)
        sys.exit(1)

    # 2. Run Change Detection & Email Report
    try:
        print("\n--- STEP 2: Running Change Detector & Sending Email Report ---")
        send_report()
        print("[SUCCESS] Email Report sent successfully.")
    except Exception as e:
        print(f"[ERROR] Report generation or email sending failed with error: {e}", file=sys.stderr)
        sys.exit(1)

    print("\n==================================================")
    print("[SUCCESS] MARKET INTELLIGENCE PIPELINE COMPLETED SUCCESSFULLY")
    print("==================================================")


if __name__ == "__main__":
    asyncio.run(main())
