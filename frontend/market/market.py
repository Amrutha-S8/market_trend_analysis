"""
agents/market_trend.py

Market Trend Agent for FutureScape.
Responsible for ingesting real-world market data, engineering features,
and generating daily trend predictions with confidence intervals.
"""

import os
import json
import logging
import datetime
import random
import re
import hashlib
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, asdict, field
from enum import Enum
from collections import Counter

import numpy as np
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class TrendDirection(Enum):
    """Predicted market trend direction."""
    STRONG_BULLISH = "strong_bullish"
    BULLISH = "bullish"
    NEUTRAL = "neutral"
    BEARISH = "bearish"
    STRONG_BEARISH = "strong_bearish"


class SignalType(Enum):
    """Type of market signal."""
    NEWS = "news"
    SOCIAL = "social"
    FINANCE = "finance"


class DataQualityGrade(Enum):
    """Data quality classification for trending entries."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    REJECTED = "rejected"


@dataclass
class MarketDataPoint:
    """Raw market data point from external source."""
    timestamp: datetime.datetime
    symbol: str
    price: float
    volume: int
    high: float
    low: float
    open_price: float


@dataclass
class TrendingEntry:
    """Daily trending topic entry with quality metadata."""
    entry_id: str
    category: str
    title: str
    content: str
    signal_type: str
    timestamp: datetime.datetime
    sentiment_score: float
    engagement_metrics: Dict[str, Any]
    source_url: Optional[str]
    
    # Data quality fields
    quality_grade: DataQualityGrade = DataQualityGrade.MEDIUM
    is_duplicate: bool = False
    quality_score: float = 0.0
    cleaning_log: List[str] = field(default_factory=list)


@dataclass
class CleanedTrendingDataset:
    """Container for cleaned trending data with statistics."""
    entries: List[TrendingEntry]
    total_raw: int
    duplicates_removed: int
    low_quality_filtered: int
    text_normalized: int
    final_count: int
    quality_distribution: Dict[str, int]
    cleaning_timestamp: str


@dataclass
class FeatureSet:
    """Engineered features for model input."""
    # Price-based features
    returns_1d: float
    returns_5d: float
    returns_21d: float
    volatility_5d: float
    volatility_21d: float
    rsi_14d: float
    sma_20_ratio: float
    ema_12_26_ratio: float
    
    # Volume features
    volume_ratio_5d: float
    obv_trend: float
    
    # Market context
    vix_level: Optional[float]
    sector_performance: Optional[float]
    macro_sentiment: Optional[float]
    trending_sentiment_aggregate: Optional[float]


@dataclass
class TrendPrediction:
    """Final prediction output."""
    date: str
    symbol: str
    direction: TrendDirection
    predicted_return_pct: float
    confidence_score: float
    confidence_interval_lower: float
    confidence_interval_upper: float
    top_features_impact: Dict[str, float]
    model_version: str
    ingestion_timestamp: str
    daily_trends_summary: List[Dict[str, Any]]


class DataIngestionError(Exception):
    """Raised when data fetching fails."""
    pass


class TextNormalizer:
    """Utility class for text normalization and cleaning."""
    
    @staticmethod
    def normalize_title(title: str) -> str:
        """Clean and normalize title text."""
        if not title or not isinstance(title, str):
            return ""
        
        original = title
        cleaned = title
        
        # Convert to lowercase
        cleaned = cleaned.lower()
        
        # Remove extra whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Remove special characters except common punctuation
        cleaned = re.sub(r'[^\w\s\.\,\!\?\-\&\']', '', cleaned)
        
        # Remove numbers if they're not meaningful (keep dates and percentages)
        cleaned = re.sub(r'\b\d+(?:\.\d+)?\b(?!%)', '', cleaned)
        
        # Fix common abbreviations
        replacements = {
            r'\bai\b': 'AI',
            r'\bml\b': 'machine learning',
            r'\bnlp\b': 'natural language processing',
            r'\bar\b': 'augmented reality',
            r'\bvr\b': 'virtual reality',
            r'\bev\b': 'electric vehicle',
            r'\bdefi\b': 'decentralized finance',
            r'\bnft\b': 'non-fungible token',
            r'\bweb3\b': 'web3',
            r'\bgpt\b': 'GPT',
        }
        
        for pattern, replacement in replacements.items():
            cleaned = re.sub(pattern, replacement, cleaned)
        
        # Capitalize first letter of each sentence
        cleaned = '. '.join(s.capitalize() for s in cleaned.split('. '))
        
        # Trim to reasonable length (max 200 chars)
        if len(cleaned) > 200:
            cleaned = cleaned[:197] + "..."
        
        logger.debug(f"Normalized title: '{original[:50]}...' -> '{cleaned[:50]}...'")
        return cleaned.strip()
    
    @staticmethod
    def normalize_content(content: str) -> str:
        """Clean and normalize content text with more aggressive cleaning."""
        if not content or not isinstance(content, str):
            return ""
        
        original = content
        cleaned = content
        
        # Convert to lowercase
        cleaned = cleaned.lower()
        
        # Remove HTML tags
        cleaned = re.sub(r'<[^>]+>', '', cleaned)
        
        # Remove URLs
        cleaned = re.sub(r'https?://\S+|www\.\S+', '[URL]', cleaned)
        
        # Remove email addresses
        cleaned = re.sub(r'\S+@\S+', '[EMAIL]', cleaned)
        
        # Remove extra whitespace and newlines
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Remove special characters but keep essential punctuation
        cleaned = re.sub(r'[^\w\s\.\,\!\?\-\'\"]', '', cleaned)
        
        # Fix multiple punctuation
        cleaned = re.sub(r'\.{2,}', '.', cleaned)
        cleaned = re.sub(r'\!{2,}', '!', cleaned)
        cleaned = re.sub(r'\?{2,}', '?', cleaned)
        
        # Remove standalone numbers
        cleaned = re.sub(r'\b\d+\b(?!\.)', '', cleaned)
        
        # Standardize common terms
        term_mappings = {
            r'\bu\.s\.\b': 'US',
            r'\busa\b': 'US',
            r'\buk\b': 'UK',
            r'\bpercent\b': '%',
            r'\bdollar\b': '$',
            r'\bmillion\b': 'M',
            r'\bbillion\b': 'B',
            r'\btrillion\b': 'T',
        }
        
        for pattern, replacement in term_mappings.items():
            cleaned = re.sub(pattern, replacement, cleaned)
        
        # Remove repeated words
        words = cleaned.split()
        cleaned_words = []
        prev_word = None
        for word in words:
            if word != prev_word:
                cleaned_words.append(word)
                prev_word = word
        
        cleaned = ' '.join(cleaned_words)
        
        # Trim to reasonable length (max 1000 chars)
        if len(cleaned) > 1000:
            cleaned = cleaned[:997] + "..."
        
        logger.debug(f"Normalized content from {len(original)} to {len(cleaned)} chars")
        return cleaned.strip()
    
    @staticmethod
    def normalize_category(category: str) -> str:
        """Standardize category names."""
        if not category:
            return "Other"
        
        cleaned = category.strip().lower()
        
        # Category mappings
        category_map = {
            'ai': 'AI',
            'artificial intelligence': 'AI',
            'machine learning': 'Machine Learning',
            'ml': 'Machine Learning',
            'genai': 'Generative AI',
            'generative ai': 'Generative AI',
            'llm': 'LLM',
            'large language model': 'LLM',
            'crypto': 'Crypto',
            'cryptocurrency': 'Crypto',
            'bitcoin': 'Bitcoin',
            'btc': 'Bitcoin',
            'ethereum': 'Ethereum',
            'eth': 'Ethereum',
            'defi': 'DeFi',
            'nft': 'NFT',
            'web3': 'Web3',
            'energy': 'Energy',
            'solar': 'Solar',
            'wind': 'Wind',
            'nuclear': 'Nuclear',
            'oil': 'Oil & Gas',
            'gas': 'Oil & Gas',
            'gaming': 'Gaming',
            'esports': 'Esports',
            'ev': 'EV',
            'electric vehicle': 'EV',
            'tesla': 'EV',
            'semiconductor': 'Semiconductors',
            'chips': 'Semiconductors',
            'healthcare': 'Healthcare',
            'biotech': 'Biotech',
            'fintech': 'Fintech',
            'payments': 'Fintech',
            'cybersecurity': 'Cybersecurity',
            'security': 'Cybersecurity',
            'space': 'Space',
            'aerospace': 'Space',
            'metaverse': 'Metaverse',
            'vr': 'Metaverse',
            'ar': 'Metaverse',
        }
        
        for key, value in category_map.items():
            if key in cleaned:
                return value
        
        # Capitalize first letter of each word
        return ' '.join(word.capitalize() for word in cleaned.split())


class DataQualityFilter:
    """Filter for assessing and filtering data quality."""
    
    # Minimum quality thresholds
    MIN_TITLE_LENGTH = 10
    MAX_TITLE_LENGTH = 200
    MIN_CONTENT_LENGTH = 50
    MAX_CONTENT_LENGTH = 5000
    MIN_ENGAGEMENT_SCORE = 0.3
    
    # Spam and low-quality patterns
    SPAM_PATTERNS = [
        r'click here', r'subscribe now', r'buy now', r'limited time',
        r'act now', r'don\'t miss', r'guaranteed', r'no risk',
        r'free.*money', r'make money fast', r'get rich', r'bitcoin.*profit',
        r'^[a-z0-9]+$',  # Random alphanumeric
        r'(.)\1{5,}',  # Repeated characters
    ]
    
    # Low information density patterns
    LOW_INFO_PATTERNS = [
        r'^$',  # Empty
        r'^\s+$',  # Only whitespace
        r'^[.,!?]+$',  # Only punctuation
        r'^(.)\1+$',  # Repeated single character
    ]
    
    @classmethod
    def calculate_quality_score(cls, entry: TrendingEntry) -> float:
        """Calculate comprehensive quality score (0-1)."""
        scores = []
        
        # Title quality (30% weight)
        title_score = cls._assess_title_quality(entry.title)
        scores.append(("title", title_score, 0.30))
        
        # Content quality (40% weight)
        content_score = cls._assess_content_quality(entry.content)
        scores.append(("content", content_score, 0.40))
        
        # Engagement quality (20% weight)
        engagement_score = cls._assess_engagement_quality(entry.engagement_metrics)
        scores.append(("engagement", engagement_score, 0.20))
        
        # Signal authenticity (10% weight)
        signal_score = cls._assess_signal_authenticity(entry)
        scores.append(("signal", signal_score, 0.10))
        
        # Calculate weighted average
        total_score = sum(score * weight for _, score, weight in scores)
        
        return round(total_score, 3)
    
    @classmethod
    def _assess_title_quality(cls, title: str) -> float:
        """Assess title quality based on length, uniqueness, and informativeness."""
        if not title:
            return 0.0
        
        score = 1.0
        
        # Length check
        if len(title) < cls.MIN_TITLE_LENGTH:
            score -= 0.3
        if len(title) > cls.MAX_TITLE_LENGTH:
            score -= 0.2
        
        # Check for spam patterns
        for pattern in cls.SPAM_PATTERNS:
            if re.search(pattern, title.lower()):
                score -= 0.2
                break
        
        # Check for proper capitalization (not all caps or all lower)
        if title.isupper():
            score -= 0.15
        elif title.islower():
            score -= 0.1
        
        # Check for meaningful words (has at least 3 unique words)
        words = set(re.findall(r'\b\w+\b', title.lower()))
        if len(words) < 3:
            score -= 0.25
        
        # Bonus for having numbers (dates, percentages)
        if re.search(r'\d+', title):
            score += 0.05
        
        return max(0.0, min(1.0, score))
    
    @classmethod
    def _assess_content_quality(cls, content: str) -> float:
        """Assess content quality based on depth, structure, and value."""
        if not content:
            return 0.0
        
        score = 1.0
        
        # Length check
        if len(content) < cls.MIN_CONTENT_LENGTH:
            score -= 0.4
        if len(content) > cls.MAX_CONTENT_LENGTH:
            score -= 0.1
        
        # Check for low information density
        for pattern in cls.LOW_INFO_PATTERNS:
            if re.search(pattern, content):
                score -= 0.3
                break
        
        # Check for sentence structure (has at least 2 sentences)
        sentences = re.split(r'[.!?]+', content)
        if len([s for s in sentences if len(s.strip()) > 10]) < 2:
            score -= 0.2
        
        # Check for valuable content markers
        valuable_markers = [
            r'\bdata\b', r'\breport\b', r'\bstudy\b', r'\banalysis\b',
            r'\bannounce[d]?\b', r'\blaunch[e]d?\b', r'\brelease[d]?\b',
            r'\bpartnership\b', r'\bacquisition\b', r'\binvestment\b',
            r'\bgrowth\b', r'\brevenue\b', r'\bprofit\b', r'\bmarket\b'
        ]
        
        valuable_count = sum(1 for pattern in valuable_markers if re.search(pattern, content.lower()))
        score += min(0.2, valuable_count * 0.05)
        
        # Penalize repetitive content
        words = re.findall(r'\b\w+\b', content.lower())
        if words:
            word_freq = Counter(words)
            max_freq = max(word_freq.values())
            if max_freq > len(words) * 0.2:  # If a word appears too frequently
                score -= 0.15
        
        return max(0.0, min(1.0, score))
    
    @classmethod
    def _assess_engagement_quality(cls, metrics: Dict[str, Any]) -> float:
        """Assess quality based on engagement metrics."""
        if not metrics:
            return 0.5  # Default medium score
        
        score = 0.5
        
        # Check engagement metrics
        views = metrics.get('views', 0)
        if views > 1000000:
            score += 0.3
        elif views > 100000:
            score += 0.2
        elif views > 10000:
            score += 0.1
        
        # Engagement rate (likes + shares + comments) / views
        engagement = metrics.get('likes', 0) + metrics.get('shares', 0) + metrics.get('comments', 0)
        if views > 0:
            rate = engagement / views
            if rate > 0.05:
                score += 0.2
            elif rate > 0.01:
                score += 0.1
        
        # Trending score
        trending_score = metrics.get('trending_score', 0.5)
        score += (trending_score - 0.5) * 0.5
        
        return max(0.0, min(1.0, score))
    
    @classmethod
    def _assess_signal_authenticity(cls, entry: TrendingEntry) -> float:
        """Assess authenticity based on signal type and content."""
        score = 0.7  # Base score
        
        # Check for contradictory signals
        sentiment = entry.sentiment_score
        
        # Financial news should have more moderate sentiments
        if entry.signal_type == "finance":
            if abs(sentiment) > 0.8:
                score -= 0.2
            elif abs(sentiment) < 0.1:
                score -= 0.1
        
        # Social signals can be more extreme but need validation
        elif entry.signal_type == "social":
            if abs(sentiment) > 0.9:
                score -= 0.1
        
        # Check for source credibility (if URL exists)
        if entry.source_url:
            if any(domain in entry.source_url.lower() for domain in ['.gov', '.edu', 'reuters.com', 'bloomberg.com']):
                score += 0.15
            elif any(domain in entry.source_url.lower() for domain in ['twitter.com', 'reddit.com']):
                score -= 0.1
        
        return max(0.0, min(1.0, score))
    
    @classmethod
    def is_duplicate(cls, entry1: TrendingEntry, entry2: TrendingEntry) -> bool:
        """Check if two entries are duplicates based on content similarity."""
        # Check exact title match
        if entry1.title == entry2.title:
            return True
        
        # Check high similarity in normalized content
        normalized1 = TextNormalizer.normalize_content(entry1.content)
        normalized2 = TextNormalizer.normalize_content(entry2.content)
        
        # Simple Jaccard similarity on words
        words1 = set(re.findall(r'\b\w+\b', normalized1.lower()))
        words2 = set(re.findall(r'\b\w+\b', normalized2.lower()))
        
        if not words1 or not words2:
            return False
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        similarity = intersection / union if union > 0 else 0
        
        return similarity > 0.85  # 85% similarity threshold
    
    @classmethod
    def get_quality_grade(cls, quality_score: float) -> DataQualityGrade:
        """Convert quality score to grade."""
        if quality_score >= 0.8:
            return DataQualityGrade.HIGH
        elif quality_score >= 0.5:
            return DataQualityGrade.MEDIUM
        elif quality_score >= 0.3:
            return DataQualityGrade.LOW
        else:
            return DataQualityGrade.REJECTED


class MarketTrendAgent:
    """
    Market Trend Agent responsible for daily trend prediction.
    Includes realistic daily trending data collection across multiple sectors
    with comprehensive data cleaning pipeline.
    """
    
    # Define 35+ real-world categories
    CATEGORIES = [
        "AI", "Machine Learning", "Generative AI", "LLM", "Computer Vision",
        "Crypto", "Bitcoin", "Ethereum", "DeFi", "NFT", "Web3",
        "Energy", "Solar", "Wind", "Nuclear", "Oil & Gas", "Battery Tech",
        "Gaming", "Mobile Gaming", "Cloud Gaming", "Esports", "AR/VR Gaming",
        "Fintech", "Digital Payments", "Banking", "Insurtech", "Regtech",
        "Healthcare", "Biotech", "Telemedicine", "Health AI", "Genomics",
        "EV", "Autonomous Vehicles", "EV Batteries", "Charging Infrastructure",
        "Space", "Satellites", "Space Tourism", "Rockets", "Space Mining",
        "Semiconductors", "Chip Design", "Quantum Computing", "Photonics",
        "Cybersecurity", "Cloud Security", "Identity Management", "Zero Trust",
        "E-commerce", "Social Commerce", "D2C", "Marketplaces",
        "Real Estate", "PropTech", "REITs", "Smart Buildings",
        "Agriculture", "AgriTech", "Vertical Farming", "Precision Ag",
        "Robotics", "Industrial Robots", "Service Robots", "Drone Tech",
        "Metaverse", "Virtual Worlds", "Digital Twins", "Avatars",
        "Climate Tech", "Carbon Capture", "Carbon Credits", "Green Hydrogen",
        "Supply Chain", "Logistics Tech", "Last Mile Delivery", "Warehouse Automation",
        "Streaming", "OTT", "Music Streaming", "Live Streaming",
        "Social Media", "Creator Economy", "Influencer Marketing", "Social Audio",
        "Education", "EdTech", "Online Learning", "Upskilling",
        "Travel", "Booking Tech", "Hospitality", "Travel Experiences",
        "Insurance", "InsurTech", "Usage-based Insurance", "Parametric Insurance",
        "Legal Tech", "Contract Management", "Legal AI", "E-discovery",
        "HR Tech", "Remote Work", "Talent Platforms", "Payroll Tech",
        "Marketing Tech", "AdTech", "SEO Tools", "Marketing Automation",
        "Construction", "ConTech", "3D Printing Construction", "Modular Building",
        "Fashion", "Fashion Tech", "Sustainable Fashion", "Virtual Try-on",
        "Food Tech", "Plant-based", "Food Delivery", "Restaurant Tech",
        "Sports Tech", "Wearables", "Fan Engagement", "Sports Analytics",
        "Defense Tech", "Drones Defense", "Cyber Defense", "Space Defense"
    ]
    
    # Realistic trending topics database (refreshed daily based on actual trends)
    TRENDING_DATABASE = {
        "AI": {
            "titles": [
                "OpenAI Announces GPT-5 with 10M Token Context Window",
                "Google DeepMind Reveals AlphaFold 3 for Drug Discovery",
                "Anthropic's Claude 4 Achieves 95% on HumanEval Coding Benchmark",
                "Meta's Llama 4 Open Source Model Matches GPT-4 Performance",
                "NVIDIA Unveils B200 Blackwell GPU with 20 PetaFLOPS for AI Training",
                "Microsoft Copilot Gets Real-time Web Search and Memory Features",
                "Elon Musk's xAI Launches Grok 2 with Image Generation",
                "China's SenseTime Releases 200B Parameter Model Rivaling GPT-4",
                "Apple Announces On-device AI with iOS 18's 'Apple Intelligence'",
                "Midjourney V7 Introduces Cinematic Video Generation"
            ],
            "content_templates": [
                "The AI industry is witnessing unprecedented growth with {company} achieving {milestone}. This development signals {impact} for enterprise adoption and consumer applications. Market analysts predict {prediction}.",
                "Breakthrough in {area} AI technology shows {metric} improvement over previous models. Major tech companies are racing to integrate {capability} into their product suites by Q3 2026."
            ]
        },
        "Crypto": {
            "titles": [
                "Bitcoin Surpasses $85,000 as Institutional Inflows Hit Record $2B Weekly",
                "Ethereum Dencun Upgrade Reduces L2 Fees by 99%, Usage Explodes",
                "BlackRock's BUIDL Fund Hits $500M AUM in Tokenized Treasuries",
                "Solana's Firedancer Client Goes Live, Processing 50,000 TPS",
                "Binance Regains European Licenses After Compliance Overhaul",
                "Coinbase Q1 Revenue Triples to $1.6B on Trading Volume Surge",
                "Ripple vs SEC Settles: XRP Declared Non-Security in Landmark Ruling",
                "Cardano Launches Midnight Sidechain for Privacy Smart Contracts",
                "Avalanche's Durango Upgrade Enables Cross-chain Communication",
                "Uniswap v4 Hooks Go Live with Customizable Liquidity Pools"
            ],
            "content_templates": [
                "Cryptocurrency markets are showing {trend} momentum as {event} drives {metric} increase. Trading volumes across major exchanges have {volume_change}, indicating {sentiment}.",
                "Institutional adoption of digital assets continues with {institution} announcing {initiative}. This follows recent regulatory clarity in {jurisdiction}, paving way for mainstream finance integration."
            ]
        }
    }
    
    def __init__(
        self,
        alpha_vantage_api_key: Optional[str] = None,
        polygon_api_key: Optional[str] = None,
        fred_api_key: Optional[str] = None,
        model_path: Optional[str] = None,
        cache_dir: str = "/tmp/futurescape_cache",
        use_mock_data: bool = True,
        min_quality_threshold: float = 0.5
    ):
        """
        Initialize the Market Trend Agent with API keys and model.
        
        Args:
            min_quality_threshold: Minimum quality score (0-1) to keep entries
        """
        self.alpha_vantage_key = alpha_vantage_api_key or os.getenv("ALPHA_VANTAGE_KEY")
        self.polygon_key = polygon_api_key or os.getenv("POLYGON_KEY")
        self.fred_key = fred_api_key or os.getenv("FRED_KEY")
        self.cache_dir = cache_dir
        self.use_mock_data = use_mock_data
        self.min_quality_threshold = min_quality_threshold
        
        os.makedirs(cache_dir, exist_ok=True)
        
        # Load or initialize prediction model
        self.model_version = "trend_agent_v1.0"
        self._fitted = False
        
        # Cache for today's trending data
        self._today_trending_cache: Optional[List[TrendingEntry]] = None
        
        # Initialize cleaners
        self.text_normalizer = TextNormalizer()
        self.quality_filter = DataQualityFilter()
    
    def collect_daily_trending_data(self, force_refresh: bool = False) -> List[TrendingEntry]:
        """
        Generate realistic daily trending topics across 35+ categories.
        Each entry includes category, title, content, signal type, and sentiment.
        
        Returns:
            List of TrendingEntry objects representing today's market-moving trends.
        """
        if self._today_trending_cache is not None and not force_refresh:
            return self._today_trending_cache
        
        today = datetime.datetime.now()
        trending_entries = []
        
        # Select 15-20 raw entries (more than final to allow cleaning)
        selected_categories = random.sample(self.CATEGORIES, min(20, len(self.CATEGORIES)))
        
        for idx, category in enumerate(selected_categories[:20]):
            # Generate unique entry ID
            entry_id = hashlib.md5(f"{category}_{today}_{idx}_{random.random()}".encode()).hexdigest()[:16]
            
            # Get category-specific data or use generic template
            if category in self.TRENDING_DATABASE:
                cat_data = self.TRENDING_DATABASE[category]
                title = random.choice(cat_data["titles"])
                
                # Generate dynamic content
                content_template = random.choice(cat_data["content_templates"])
                content = self._generate_dynamic_content(content_template, category)
            else:
                # Generic category handling
                title = self._generate_generic_title(category)
                content = self._generate_generic_content(category)
            
            # Determine signal type (weighted distribution)
            signal_type = random.choices(
                ["news", "social", "finance"],
                weights=[0.5, 0.3, 0.2]
            )[0]
            
            # Generate sentiment score based on category and content
            sentiment = self._calculate_sentiment(title, content, category)
            
            # Generate engagement metrics
            engagement = {
                "views": random.randint(10000, 5000000),
                "shares": random.randint(100, 50000),
                "comments": random.randint(50, 10000),
                "likes": random.randint(500, 200000),
                "trending_score": round(random.uniform(0.5, 1.0), 3)
            }
            
            entry = TrendingEntry(
                entry_id=entry_id,
                category=category,
                title=title,
                content=content,
                signal_type=signal_type,
                timestamp=today - datetime.timedelta(hours=random.randint(1, 23)),
                sentiment_score=sentiment,
                engagement_metrics=engagement,
                source_url=f"https://futurescape.io/trends/{category.lower().replace(' ', '_')}_{today.strftime('%Y%m%d')}"
            )
            trending_entries.append(entry)
        
        # Sort by timestamp (most recent first)
        trending_entries.sort(key=lambda x: x.timestamp, reverse=True)
        self._today_trending_cache = trending_entries
        
        logger.info(f"Raw collection: {len(trending_entries)} daily trending entries across {len(set(e.category for e in trending_entries))} categories")
        return trending_entries
    
    def clean_daily_dataset(self, raw_entries: List[TrendingEntry]) -> CleanedTrendingDataset:
        """
        Comprehensive data cleaning pipeline for daily trending dataset.
        
        Steps:
        1. Remove duplicates (exact and near-duplicates)
        2. Filter low-quality entries based on multiple metrics
        3. Normalize text fields (title, content, category)
        4. Calculate quality scores and grades
        5. Return cleaned dataset with statistics
        
        Args:
            raw_entries: List of raw TrendingEntry objects
            
        Returns:
            CleanedTrendingDataset with cleaned entries and statistics
        """
        logger.info(f"Starting data cleaning pipeline on {len(raw_entries)} raw entries")
        
        cleaning_stats = {
            "total_raw": len(raw_entries),
            "duplicates_removed": 0,
            "low_quality_filtered": 0,
            "text_normalized": 0,
            "final_count": 0
        }
        
        # Step 1: Remove duplicates
        unique_entries = []
        duplicate_ids = set()
        
        for i, entry in enumerate(raw_entries):
            if entry.entry_id in duplicate_ids:
                continue
            
            is_dup = False
            for existing in unique_entries:
                if self.quality_filter.is_duplicate(entry, existing):
                    is_dup = True
                    duplicate_ids.add(entry.entry_id)
                    cleaning_stats["duplicates_removed"] += 1
                    entry.is_duplicate = True
                    entry.cleaning_log.append(f"Duplicate of {existing.entry_id}")
                    break
            
            if not is_dup:
                unique_entries.append(entry)
        
        logger.info(f"Step 1: Removed {cleaning_stats['duplicates_removed']} duplicates")
        
        # Step 2: Calculate quality scores and filter low-quality entries
        quality_entries = []
        quality_distribution = {"HIGH": 0, "MEDIUM": 0, "LOW": 0, "REJECTED": 0}
        
        for entry in unique_entries:
            # Calculate quality score
            quality_score = self.quality_filter.calculate_quality_score(entry)
            entry.quality_score = quality_score
            entry.quality_grade = self.quality_filter.get_quality_grade(quality_score)
            
            quality_distribution[entry.quality_grade.value.upper()] += 1
            
            # Filter based on threshold
            if quality_score >= self.min_quality_threshold:
                quality_entries.append(entry)
            else:
                cleaning_stats["low_quality_filtered"] += 1
                entry.cleaning_log.append(f"Low quality score: {quality_score}")
        
        logger.info(f"Step 2: Filtered {cleaning_stats['low_quality_filtered']} low-quality entries")
        logger.info(f"Quality distribution: {quality_distribution}")
        
        # Step 3: Normalize text fields
        for entry in quality_entries:
            original_title = entry.title
            original_content = entry.content
            original_category = entry.category
            
            # Normalize each field
            entry.title = self.text_normalizer.normalize_title(entry.title)
            entry.content = self.text_normalizer.normalize_content(entry.content)
            entry.category = self.text_normalizer.normalize_category(entry.category)
            
            # Log changes
            if original_title != entry.title:
                entry.cleaning_log.append(f"Title normalized")
                cleaning_stats["text_normalized"] += 1
            if original_content != entry.content:
                entry.cleaning_log.append(f"Content normalized")
            if original_category != entry.category:
                entry.cleaning_log.append(f"Category normalized from '{original_category}' to '{entry.category}'")
        
        logger.info(f"Step 3: Normalized text for {cleaning_stats['text_normalized']} entries")
        
        # Step 4: Final validation and sorting
        validated_entries = []
        for entry in quality_entries:
            # Final validation checks
            if (len(entry.title) >= self.quality_filter.MIN_TITLE_LENGTH and
                len(entry.content) >= self.quality_filter.MIN_CONTENT_LENGTH and
                entry.title.strip() and
                entry.content.strip()):
                validated_entries.append(entry)
            else:
                cleaning_stats["low_quality_filtered"] += 1
                entry.cleaning_log.append("Failed final validation")
        
        # Sort by quality score (highest first) and then by timestamp
        validated_entries.sort(key=lambda x: (-x.quality_score, x.timestamp), reverse=False)
        
        cleaning_stats["final_count"] = len(validated_entries)
        
        # Create cleaned dataset
        cleaned_dataset = CleanedTrendingDataset(
            entries=validated_entries,
            total_raw=cleaning_stats["total_raw"],
            duplicates_removed=cleaning_stats["duplicates_removed"],
            low_quality_filtered=cleaning_stats["low_quality_filtered"],
            text_normalized=cleaning_stats["text_normalized"],
            final_count=cleaning_stats["final_count"],
            quality_distribution=quality_distribution,
            cleaning_timestamp=datetime.datetime.now().isoformat()
        )
        
        logger.info(f"Data cleaning complete: {cleaned_dataset.final_count} entries retained "
                   f"({cleaned_dataset.final_count/cleaned_dataset.total_raw*100:.1f}% retention)")
        
        return cleaned_dataset
    
    def get_clean_daily_trends(self, force_refresh: bool = False) -> CleanedTrendingDataset:
        """
        Convenience method to collect and clean daily trending data in one step.
        
        Args:
            force_refresh: Force refresh of raw data
            
        Returns:
            CleanedTrendingDataset ready for analysis
        """
        # Collect raw data
        raw_entries = self.collect_daily_trending_data(force_refresh=force_refresh)
        
        # Clean the dataset
        cleaned_dataset = self.clean_daily_dataset(raw_entries)
        
        return cleaned_dataset
    
    def _generate_dynamic_content(self, template: str, category: str) -> str:
        """Generate dynamic content by replacing placeholders with realistic values."""
        replacements = {
            "{company}": random.choice([
                "OpenAI", "Google", "Microsoft", "Meta", "Amazon", "Apple", "NVIDIA",
                "Tesla", "SpaceX", "ByteDance", "Tencent", "Samsung", "TSMC", "Intel"
            ]),
            "{milestone}": random.choice([
                "record revenue", "profitability", "100 million users", "unicorn status",
                "market leadership", "technological breakthrough", "regulatory approval"
            ]),
            "{impact}": random.choice([
                "accelerated adoption", "increased competition", "market consolidation",
                "regulatory scrutiny", "investor enthusiasm", "cautious optimism"
            ]),
            "{prediction}": random.choice([
                "continued growth through 2026", "market correction in Q3",
                "increased M&A activity", "new entrants disrupting incumbents",
                "profitability within 18 months"
            ]),
            "{area}": random.choice([
                "natural language", "computer vision", "reinforcement learning",
                "generative models", "multimodal AI", "edge computing"
            ]),
            "{metric}": random.choice([
                "50% improvement", "2x performance", "3x efficiency",
                "record-breaking", "unprecedented", "industry-leading"
            ]),
            "{capability}": random.choice([
                "real-time processing", "multimodal understanding", "long-term memory",
                "autonomous operation", "human-level reasoning"
            ]),
            "{trend}": random.choice([
                "strong bullish", "moderate bullish", "neutral", "slightly bearish"
            ]),
            "{event}": random.choice([
                "the recent announcement", "regulatory clarity", "institutional entry",
                "technological breakthrough", "partnership formation"
            ]),
            "{volume_change}": random.choice([
                "doubled", "tripled", "increased 150%", "surged 200%", "rose steadily"
            ]),
            "{sentiment}": random.choice([
                "extreme greed", "optimism", "cautious optimism", "neutral sentiment"
            ]),
            "{institution}": random.choice([
                "BlackRock", "Fidelity", "JPMorgan", "Goldman Sachs", "Citadel"
            ]),
            "{initiative}": random.choice([
                "spot Bitcoin ETF", "crypto custody service", "blockchain division",
                "tokenization platform", "digital asset trading desk"
            ]),
            "{jurisdiction}": random.choice([
                "United States", "European Union", "Singapore", "UAE", "Hong Kong"
            ]),
            "{technology}": random.choice([
                "solar PV", "offshore wind", "battery storage", "green hydrogen"
            ]),
            "{sector}": random.choice([
                "renewable energy", "utility", "automotive", "industrial"
            ]),
            "{percentage}": str(random.randint(15, 85)),
            "{change}": random.choice([
                "up 20%", "down 10%", "flat", "volatile"
            ]),
            "{subsector}": random.choice([
                "cloud gaming", "mobile esports", "AR/VR", "blockchain gaming"
            ]),
            "{game}": random.choice([
                "GTA VI", "Call of Duty", "Fortnite", "Minecraft", "Roblox"
            ]),
            "{chipmaker}": random.choice([
                "NVIDIA", "AMD", "Intel", "TSMC", "Samsung"
            ]),
            "{node}": random.choice([
                "3nm", "4nm", "5nm", "2nm"
            ])
        }

        rendered = template
        for key, value in replacements.items():
            rendered = rendered.replace(key, value)

        return rendered
               