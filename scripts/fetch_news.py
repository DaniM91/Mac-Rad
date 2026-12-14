import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

RSS_FEEDS = {
    "CNBC Economy": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258",
    "CNBC Commodities": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000115",
    "Google News Macro": "https://news.google.com/rss/search?q=oil+OR+gold+OR+inflation+OR+Federal+Reserve+when:2d&hl=en-US&gl=US&ceid=US:en",
}

def fetch_rss(source_name, url, limit=6):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        xml_data = response.read()

    root = ET.fromstring(xml_data)
    items = []
    for item in root.findall(".//item")[:limit]:
        title = item.findtext("title", default="").strip()
        pub_date = item.findtext("pubDate", default="").strip()
        if title:
            items.append({
                "source": source_name,
                "title": title,
                "published": pub_date,
            })
    return items

def main():
    all_news = []
    for source_name, url in RSS_FEEDS.items():
        try:
            feed_items = fetch_rss(source_name, url)
            all_news.extend(feed_items)
            print(f"Scaricate {len(feed_items)} notizie da {source_name}")
        except Exception as e:
            print(f"Errore su {source_name}: {e}")

    output = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "count": len(all_news),
        "headlines": all_news,
    }

    os.makedirs("data/raw", exist_ok=True)
    with open("data/raw/latest_news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Salvate {len(all_news)} notizie in data/raw/latest_news.json")

if __name__ == "__main__":
    main()
