import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def serialize_changes(all_changes: list) -> str:
    """Convert raw change dictionary metrics into a readable structure for the LLM"""
    summary_lines = []
    for brand_data in all_changes:
        brand_name = brand_data.get("brand", "Unknown Brand")
        s = brand_data.get("summary", {})
        summary_lines.append(
            f"Brand: {brand_name}\n"
            f"- Total Products Tracked: {s.get('total_current', 0)}\n"
            f"- New Arrivals: {s.get('new_count', 0)}\n"
            f"- Price Drops: {s.get('price_drop_count', 0)}\n"
            f"- Price Increases: {s.get('price_increase_count', 0)}\n"
            f"- Sold Out Items: {s.get('sold_out_count', 0)}\n"
            f"- Restocked Items: {s.get('back_in_stock_count', 0)}\n"
        )
    return "\n".join(summary_lines)


def generate_market_insights(all_changes: list) -> str:
    """
    Generate professional market analyst insights based on week-over-week brand performance data.
    Gracefully returns an empty string if the Groq API key is missing or calls fail.
    """
    try:
        from config import GROQ_API_KEY
    except ImportError:
        print("[INFO] config.py import failed. Bypassing AI insights.")
        return ""

    if not GROQ_API_KEY:
        print("[INFO] GROQ_API_KEY not configured. Bypassing AI insights.")
        return ""

    print("Generating AI Market Analyst Insights via Groq...")

    serialized_data = serialize_changes(all_changes)

    try:
        from groq import Groq

        client = Groq(api_key=GROQ_API_KEY)

        system_prompt = (
            "You are an elite e-commerce market analyst and retail strategist. "
            "Your task is to analyze the provided week-over-week brand performance changes for top clothing brands "
            "and generate a highly analytical, professional executive briefing. "
            "Rules:\n"
            "1. Output exactly 2-3 concise, high-value sentences.\n"
            "2. Highlight key trends, such as volume of new arrivals, inventory stockouts, or aggressive pricing strategies.\n"
            "3. Do not use generic filler or introductory phrases (like 'Based on the data...'). Start directly with the analysis.\n"
            "4. Keep the tone sharp, premium, and corporate.\n"
            "5. Do not include markdown headers or list formatting in your output."
        )

        user_prompt = f"Here is this week's data:\n\n{serialized_data}"

        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model="llama-3.3-70b-versatile",
            max_tokens=250,
            temperature=0.7,
        )

        insights = response.choices[0].message.content.strip()
        print("[SUCCESS] Successfully generated AI market insights.")
        return insights

    except Exception as e:
        print(f"[WARNING] Failed to generate AI insights via Groq: {e}")
        return ""
