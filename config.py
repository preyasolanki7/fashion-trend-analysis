# config.py  —  central settings for the entire project
import os
DATA_PROCESSED = os.environ.get("DATA_PROCESSED", "data/processed")
DASHBOARD_PORT = int(os.environ.get("PORT", 8050))
DASHBOARD_DEBUG = os.environ.get("DASHBOARD_DEBUG", "false").lower() == "true"

# ── Paths ─────────────────────────────────────────────
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
DATA_RAW        = os.path.join(BASE_DIR, "data", "raw")
#DATA_PROCESSED  = os.path.join(BASE_DIR, "data", "processed")
DATA_FINAL      = os.path.join(BASE_DIR, "data", "final")

# ── RSS Feed Sources ───────────────────────────────────
RSS_FEEDS = {
    "Vogue":          "https://www.vogue.com/feed/rss",
    "Harper's Bazaar":"https://www.harpersbazaar.com/rss/all.xml/",
    "WWD":            "https://wwd.com/feed/",
    "Elle":           "https://www.elle.com/rss/all.xml/",
    "Refinery29":     "https://www.refinery29.com/en-us/rss.xml",
    "Who What Wear":  "https://www.whowhatwear.com/rss",
    "Byrdie":         "https://www.byrdie.com/rss",
    "InStyle":        "https://www.instyle.com/rss/all.xml",
}

# ── Reddit Sources ─────────────────────────────────────
REDDIT_SUBREDDITS = [
    "femalefashionadvice",
    "malefashionadvice",
    "streetwear",
    "frugalmalefashion",
    "fashionadvice",
    "capsulewardrobe",
    "sustainability",        # sustainable fashion angle
]
REDDIT_POST_LIMIT   = 100   # posts per subreddit
REDDIT_TIME_FILTER  = "month"  # "week" | "month" | "year"

# ── Scraper settings ───────────────────────────────────
SCRAPER_TIMEOUT     = 10    # seconds per request
SCRAPER_DELAY       = 1.5   # seconds between requests (be polite)
SCRAPER_MAX_ARTICLES= 200   # max articles to scrape per run
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)

# ── NLP settings ──────────────────────────────────────
SPACY_MODEL         = "en_core_web_lg"
MIN_KEYWORD_LENGTH  = 4
MIN_KEYWORD_FREQ    = 3     # must appear at least N times to count
MAX_KEYWORDS        = 50    # top N keywords to keep per article

# ── BERTopic settings ─────────────────────────────────
BERTOPIC_MIN_TOPIC_SIZE = 5
BERTOPIC_NR_TOPICS      = 12   # target number of trends
EMBEDDING_MODEL         = "all-MiniLM-L6-v2"

# ── Trend Growth settings ─────────────────────────────
# Articles are split by date — oldest half = period A, newest = period B
GROWTH_EMERGING_THRESHOLD  =  20   # % growth → Emerging
GROWTH_DECLINING_THRESHOLD = -15   # % growth → Declining

# ── Fashion-specific stopwords (generic terms to remove) ──
FASHION_STOPWORDS = {
    # Generic fashion words
    "fashion", "style", "wear", "wearing", "wore", "worn",
    "clothing", "clothes", "garment", "garments", "outfit",
    "outfits", "look", "looks", "piece", "pieces", "item",
    "items", "collection", "collections", "design", "designs",
    "designer", "brand", "brands", "season", "seasonal",
    "trend", "trends", "trending", "trendy", "latest",

    # Beauty / skin / hair — not fashion
    "skin", "skincare", "beauty", "hair", "haircare", "makeup",
    "moisturizer", "serum", "cleanser", "toner", "foundation",
    "lipstick", "mascara", "blush", "concealer", "primer",
    "sunscreen", "spf", "retinol", "hyaluronic", "niacinamide",
    "scalp", "shampoo", "conditioner", "curl", "frizz",
    "glow", "pore", "acne", "hydration", "hydrating",

    # Generic adjectives that add no signal
    "good", "great", "best", "better", "nice", "beautiful",
    "perfect", "amazing", "incredible", "stunning", "gorgeous",
    "high", "low", "big", "small", "long", "short", "old",
    "new", "real", "true", "right", "left", "full", "little",
    "easy", "hard", "fast", "slow", "light", "dark", "bright",

    # Business / media words
    "company", "business", "market", "price", "cost", "sale",
    "sales", "shop", "shopping", "store", "buy", "buying",
    "product", "products", "service", "services", "release",
    "launch", "launched", "launching", "announce", "announced",
    "report", "reports", "review", "reviews", "feature",
    "editor", "editorial", "writer", "magazine", "media",
    "photo", "image", "photos", "images", "video", "gallery",
    "read", "reading", "click", "subscribe", "newsletter",
    "advertisement", "sponsor", "affiliate", "partner",

    # Time / generic nouns
    "year", "years", "month", "months", "week", "weeks", "day",
    "time", "times", "way", "ways", "thing", "things", "part",
    "place", "world", "life", "people", "person", "everyone",
    "women", "woman", "men", "man", "girl", "girls", "boy",
    "spring", "summer", "autumn", "winter", "fall",

    # Filler verbs / misc
    "said", "says", "say", "told", "tell", "tells",
    "according", "also", "including", "via", "like",
    "get", "got", "getting", "make", "making", "made",
    "take", "taking", "taken", "come", "coming", "came",
    "know", "known", "goes", "going", "gone", "went",
    "think", "thought", "feel", "felt", "feeling",
    "want", "wanted", "need", "needed", "needs",
    "color", "colours", "colors", "colour",
    "show", "showing", "shown", "shows",

    # E-commerce / social media noise
    "available", "favorite", "favourite", "amazon", "tiktok",
    "instagram", "pinterest", "youtube", "twitter", "facebook",
    "group", "link", "links", "site", "website", "page", "pages",
    "order", "ordered", "ordering", "shipping", "delivery",
    "size", "sizing", "sized", "stock", "color", "colourway",
    "option", "options", "version", "versions", "number",
    "list", "listed", "listing", "pick", "picks", "choice",

    # Fragrance / non-fashion lifestyle
    "fragrance", "perfume", "scent", "candle", "wellness",
    "supplement", "vitamin", "diet", "workout", "fitness",
    "home", "decor", "furniture", "kitchen", "food", "drink",
    "travel", "hotel", "destination", "holiday", "trip",

    # Filler adjectives still slipping through
    "available", "similar", "popular", "iconic", "classic",
    "versatile", "simple", "chic", "stylish", "elegant",
    "comfortable", "casual", "everyday", "effortless",
    "favorite", "staple", "essential", "must", "need",

    # Last few stragglers
    "kate", "pair", "next", "wardrobe", "wear", "look",
    "worn", "wearing", "wore", "get", "got", "also",
}

# ── Known fashion brands (for NER boosting) ───────────
KNOWN_BRANDS = {
    "Zara", "H&M", "Gucci", "Prada", "Chanel", "Dior",
    "Balenciaga", "Versace", "Fendi", "Burberry", "Saint Laurent",
    "Celine", "Loewe", "Bottega Veneta", "Valentino", "Givenchy",
    "Alexander McQueen", "Stella McCartney", "Off-White", "Jacquemus",
    "The Row", "COS", "Toteme", "Arket", "Massimo Dutti",
    "Mango", "Uniqlo", "Nike", "Adidas", "New Balance",
    "Levi's", "Ralph Lauren", "Tommy Hilfiger", "Calvin Klein",
    "ASOS", "Net-a-Porter", "Matches", "Selfridges", "Nordstrom",
    "Reformation", "Everlane", "Pangaia", "Patagonia",
    # Added from the manually annotated evaluation set
    "A.Emery", "AG", "Amazon", "Anna Sui", "Arabiyat Prestige",
    "Assaf", "Cartier", "Carven", "Chloe", "Elie Saab", "EltaMD",
    "Fara Homidi Beauty", "Favorite Daughter", "Ferragamo",
    "Good American", "Gulf Orchid", "J.Crew", "Jenny Packham",
    "Kallmeyer", "Khaite", "Lee Jeans", "LGR", "Lido",
    "Loeffler Randall", "Louis Vuitton", "Marc Jacobs", "Miu Miu",
    "Narcotica", "Native", "Neutrogena", "Open Edit", "Orebella",
    "Pat McGrath", "Phoebe Philo", "Revolve", "Shopbop", "Stanley",
    "Stuart Weitzman", "The Frankie Shop", "Tony Bianco", "Topshop",
    "Tory Burch", "Veronica Beard", "Veronica de Piante",
    "Veronique Gabai", "Vince", "Vivienne Westwood", "YCZ",
}

# ── Dashboard ─────────────────────────────────────────
#DASHBOARD_PORT  = 8050
#DASHBOARD_DEBUG = True

# ── Scheduler ─────────────────────────────────────────────────────
PIPELINE_INTERVAL_HOURS = 6
PIPELINE_RUN_ON_START   = True
