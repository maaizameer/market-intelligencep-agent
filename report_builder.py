import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from utils.change_detector import run_change_detection
from utils.ai_analyst import generate_market_insights

try:
    from config import CURRENCY
except ImportError:
    CURRENCY = "USD"


def format_price(price) -> str:
    if price is None:
        return "N/A"
    return f"{CURRENCY} {price:,.2f}"


def build_summary_row(changes: dict) -> str:
    s = changes["summary"]
    brand = changes["brand"]
    return f"""
        <tr>
            <td style="padding:10px 16px; font-weight:600; color:#1a1a1a;">{brand}</td>
            <td style="padding:10px 16px; text-align:center; color:#16a34a;">{s['new_count']}</td>
            <td style="padding:10px 16px; text-align:center; color:#16a34a;">{s['price_drop_count']}</td>
            <td style="padding:10px 16px; text-align:center; color:#dc2626;">{s['price_increase_count']}</td>
            <td style="padding:10px 16px; text-align:center; color:#dc2626;">{s['sold_out_count']}</td>
            <td style="padding:10px 16px; text-align:center; color:#2563eb;">{s['back_in_stock_count']}</td>
            <td style="padding:10px 16px; text-align:center; color:#6b7280;">{s['total_current']}</td>
        </tr>
    """


def build_product_table(items: list, columns: list, color: str) -> str:
    if not items:
        return f'<p style="color:#6b7280; font-style:italic; margin:8px 0;">No changes detected.</p>'

    headers = "".join(
        f'<th style="padding:10px 14px; text-align:left; background:#f9fafb; color:#374151; font-weight:600; border-bottom:2px solid #e5e7eb;">{col}</th>'
        for col in columns
    )

    rows = ""
    for item in items:
        cells = ""
        for col in columns:
            key = col.lower().replace(" ", "_")

            if col == "Product":
                url = item.get("url")
                name = item.get("name", "—")
                cells += f'<td style="padding:10px 14px; color:#1a1a1a;">'
                cells += f'<a href="{url}" style="color:{color}; text-decoration:none;">{name}</a>' if url else name
                cells += '</td>'

            elif col == "Price":
                cells += f'<td style="padding:10px 14px; color:#1a1a1a;">{format_price(item.get("price"))}</td>'

            elif col == "Old Price":
                cells += f'<td style="padding:10px 14px; color:#6b7280; text-decoration:line-through;">{format_price(item.get("old_price"))}</td>'

            elif col == "New Price":
                arrow = "▼" if item.get("change_pct", 0) < 0 else "▲"
                pct = item.get("change_pct", 0)
                pct_color = "#16a34a" if pct < 0 else "#dc2626"
                cells += f'<td style="padding:10px 14px; font-weight:600; color:{pct_color};">{format_price(item.get("new_price"))} <span style="font-size:12px;">{arrow} {abs(pct)}%</span></td>'

            else:
                cells += f'<td style="padding:10px 14px; color:#1a1a1a;">{item.get(key, "—")}</td>'

        rows += f'<tr style="border-bottom:1px solid #f3f4f6;">{cells}</tr>'

    return f"""
        <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse; border:1px solid #e5e7eb; border-radius:8px; overflow:hidden; margin-top:8px;">
            <thead><tr>{headers}</tr></thead>
            <tbody>{rows}</tbody>
        </table>
    """


def build_brand_section(changes: dict) -> str:
    brand = changes["brand"]
    s = changes["summary"]
    total_changes = s["new_count"] + s["price_drop_count"] + s["price_increase_count"] + s["sold_out_count"] + s["back_in_stock_count"]

    if total_changes == 0:
        return f"""
        <div style="margin-bottom:40px;">
            <h2 style="margin:0 0 4px; color:#1a1a1a; font-size:20px;">{brand}</h2>
            <p style="color:#6b7280; margin:0 0 16px; font-size:14px;">No changes detected this week.</p>
        </div>
        """

    sections = ""

    # New Products
    sections += f"""
        <h3 style="margin:24px 0 6px; color:#16a34a; font-size:15px;">🆕 New Arrivals ({s['new_count']})</h3>
        {build_product_table(changes['new_products'], ['Product', 'Price'], '#16a34a')}
    """

    # Price Drops
    sections += f"""
        <h3 style="margin:24px 0 6px; color:#16a34a; font-size:15px;">📉 Price Drops ({s['price_drop_count']})</h3>
        {build_product_table(changes['price_drops'], ['Product', 'Old Price', 'New Price'], '#16a34a')}
    """

    # Price Increases
    sections += f"""
        <h3 style="margin:24px 0 6px; color:#dc2626; font-size:15px;">📈 Price Increases ({s['price_increase_count']})</h3>
        {build_product_table(changes['price_increases'], ['Product', 'Old Price', 'New Price'], '#dc2626')}
    """

    # Sold Out
    sections += f"""
        <h3 style="margin:24px 0 6px; color:#dc2626; font-size:15px;">❌ Sold Out ({s['sold_out_count']})</h3>
        {build_product_table(changes['sold_out'], ['Product', 'Price'], '#dc2626')}
    """

    # Back in Stock
    sections += f"""
        <h3 style="margin:24px 0 6px; color:#2563eb; font-size:15px;">✅ Back in Stock ({s['back_in_stock_count']})</h3>
        {build_product_table(changes['back_in_stock'], ['Product', 'Price'], '#2563eb')}
    """

    return f"""
        <div style="margin-bottom:48px; padding-bottom:32px; border-bottom:2px solid #e5e7eb;">
            <h2 style="margin:0 0 4px; color:#1a1a1a; font-size:20px;">{brand}</h2>
            <p style="color:#6b7280; margin:0 0 4px; font-size:14px;">{total_changes} changes detected &nbsp;·&nbsp; {s['total_current']} products tracked</p>
            {sections}
        </div>
    """


def build_html_report(all_changes: list) -> str:
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%B %d, %Y")

    brand_names = [c["brand"] for c in all_changes if c.get("brand")]
    brand_names_str = " · ".join(brand_names) if brand_names else "Configured Brands"

    total_new = sum(c["summary"]["new_count"] for c in all_changes)
    total_drops = sum(c["summary"]["price_drop_count"] for c in all_changes)
    total_increases = sum(c["summary"]["price_increase_count"] for c in all_changes)
    total_sold_out = sum(c["summary"]["sold_out_count"] for c in all_changes)
    total_back = sum(c["summary"]["back_in_stock_count"] for c in all_changes)

    summary_rows = "".join(build_summary_row(c) for c in all_changes)
    brand_sections = "".join(build_brand_section(c) for c in all_changes)

    # Generate AI insights dynamically via Groq
    ai_insights = generate_market_insights(all_changes)
    ai_section = ""
    if ai_insights:
        ai_section = f"""
        <!-- AI Analyst Corner -->
        <tr>
          <td style="background:#f8fafc; border-bottom:1px solid #e2e8f0; padding:24px 40px;">
            <div style="background:#eff6ff; border-left:4px solid #2563eb; border-radius:4px; padding:16px;">
              <p style="margin:0 0 6px; color:#1e40af; font-size:13px; font-weight:700; letter-spacing:1px; text-transform:uppercase;">🤖 AI Market Analyst Briefing</p>
              <p style="margin:0; color:#1e293b; font-size:14px; font-style:italic; line-height:1.6;">"{ai_insights}"</p>
            </div>
          </td>
        </tr>
        """

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Market Intelligence Report — {date_str}</title>
</head>
<body style="margin:0; padding:0; background:#f3f4f6; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">

  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6; padding:32px 16px;">
    <tr><td align="center">
      <table width="640" cellpadding="0" cellspacing="0" style="max-width:640px; width:100%;">

        <!-- Header -->
        <tr>
          <td style="background:#1a1a1a; border-radius:12px 12px 0 0; padding:32px 40px;">
            <p style="margin:0 0 4px; color:#9ca3af; font-size:13px; letter-spacing:1px; text-transform:uppercase;">Weekly Report</p>
            <h1 style="margin:0 0 4px; color:#ffffff; font-size:26px; font-weight:700;">Market Intelligence</h1>
            <p style="margin:0; color:#6b7280; font-size:14px;">{date_str} &nbsp;·&nbsp; {brand_names_str}</p>
          </td>
        </tr>
{ai_section}
        <!-- Summary Cards -->
        <tr>
          <td style="background:#ffffff; padding:32px 40px;">
            <h2 style="margin:0 0 16px; color:#1a1a1a; font-size:16px; font-weight:600; text-transform:uppercase; letter-spacing:0.5px;">This Week at a Glance</h2>
            <table width="100%" cellpadding="0" cellspacing="8">
              <tr>
                <td style="background:#f0fdf4; border-radius:8px; padding:16px; text-align:center; width:20%;">
                  <div style="font-size:24px; font-weight:700; color:#16a34a;">{total_new}</div>
                  <div style="font-size:12px; color:#6b7280; margin-top:4px;">New Products</div>
                </td>
                <td style="background:#f0fdf4; border-radius:8px; padding:16px; text-align:center; width:20%;">
                  <div style="font-size:24px; font-weight:700; color:#16a34a;">{total_drops}</div>
                  <div style="font-size:12px; color:#6b7280; margin-top:4px;">Price Drops</div>
                </td>
                <td style="background:#fef2f2; border-radius:8px; padding:16px; text-align:center; width:20%;">
                  <div style="font-size:24px; font-weight:700; color:#dc2626;">{total_increases}</div>
                  <div style="font-size:12px; color:#6b7280; margin-top:4px;">Price Increases</div>
                </td>
                <td style="background:#fef2f2; border-radius:8px; padding:16px; text-align:center; width:20%;">
                  <div style="font-size:24px; font-weight:700; color:#dc2626;">{total_sold_out}</div>
                  <div style="font-size:12px; color:#6b7280; margin-top:4px;">Sold Out</div>
                </td>
                <td style="background:#eff6ff; border-radius:8px; padding:16px; text-align:center; width:20%;">
                  <div style="font-size:24px; font-weight:700; color:#2563eb;">{total_back}</div>
                  <div style="font-size:12px; color:#6b7280; margin-top:4px;">Back in Stock</div>
                </td>
              </tr>
            </table>

            <!-- Per-brand summary table -->
            <h2 style="margin:32px 0 12px; color:#1a1a1a; font-size:16px; font-weight:600; text-transform:uppercase; letter-spacing:0.5px;">Brand Breakdown</h2>
            <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse; border:1px solid #e5e7eb; border-radius:8px; overflow:hidden;">
              <thead>
                <tr style="background:#f9fafb;">
                  <th style="padding:10px 16px; text-align:left; color:#374151; font-weight:600; border-bottom:2px solid #e5e7eb;">Brand</th>
                  <th style="padding:10px 16px; text-align:center; color:#16a34a; font-weight:600; border-bottom:2px solid #e5e7eb;">New</th>
                  <th style="padding:10px 16px; text-align:center; color:#16a34a; font-weight:600; border-bottom:2px solid #e5e7eb;">↓ Price</th>
                  <th style="padding:10px 16px; text-align:center; color:#dc2626; font-weight:600; border-bottom:2px solid #e5e7eb;">↑ Price</th>
                  <th style="padding:10px 16px; text-align:center; color:#dc2626; font-weight:600; border-bottom:2px solid #e5e7eb;">Sold Out</th>
                  <th style="padding:10px 16px; text-align:center; color:#2563eb; font-weight:600; border-bottom:2px solid #e5e7eb;">Restocked</th>
                  <th style="padding:10px 16px; text-align:center; color:#6b7280; font-weight:600; border-bottom:2px solid #e5e7eb;">Total</th>
                </tr>
              </thead>
              <tbody>{summary_rows}</tbody>
            </table>
          </td>
        </tr>

        <!-- Divider -->
        <tr><td style="background:#ffffff; padding:0 40px;"><hr style="border:none; border-top:2px solid #e5e7eb; margin:0;"/></td></tr>

        <!-- Brand Sections -->
        <tr>
          <td style="background:#ffffff; padding:32px 40px; border-radius:0 0 12px 12px;">
            <h2 style="margin:0 0 24px; color:#1a1a1a; font-size:16px; font-weight:600; text-transform:uppercase; letter-spacing:0.5px;">Detailed Changes by Brand</h2>
            {brand_sections}
          </td>
        </tr>

        <!-- Footer -->
        <tr>
          <td style="padding:24px 40px; text-align:center;">
            <p style="margin:0; color:#9ca3af; font-size:12px;">
              This report was automatically generated on {date_str}.<br/>
              Tracking: {brand_names_str}
            </p>
          </td>
        </tr>

      </table>
    </td></tr>
  </table>

</body>
</html>
    """

    return html


def build_report() -> str:
    """Entry point — run change detection and return HTML report string"""
    all_changes = run_change_detection()
    return build_html_report(all_changes)


if __name__ == "__main__":
    html = build_report()
    # Save a preview file so you can open it in a browser
    with open("report_preview.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("Report saved to report_preview.html — open it in your browser to preview.")