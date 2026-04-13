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
from collections import Counter, defaultdict
from statistics import mean, stdev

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


class TrendIntensity(Enum):
    """Intensity level of detected trend."""
    EXTREME = "extreme"
    STRONG = "strong"
    MODERATE = "moderate"
    MILD = "mild"
    NORMAL = "normal"


class SentimentLabel(Enum):
    """Sentiment classification labels."""
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    MIXED = "mixed"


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
class KeywordFrequency:
    """Keyword frequency analysis result."""
    keyword: str
    category: str
    frequency: int
    percentage_of_total: float
    rank_in_category: int


@dataclass
class SentimentAnalysisResult:
    """Sentiment analysis result for a category."""
    category: str
    sentiment_label: SentimentLabel
    sentiment_score: float  # -1 to 1, where -1 = very negative, 0 = neutral, 1 = very positive
    confidence: float  # 0 to 1, confidence in the sentiment classification
    
    # Detailed breakdown
    positive_count: int
    neutral_count: int
    negative_count: int
    total_entries: int
    
    # Weighted metrics
    weighted_positive_score: float
    weighted_neutral_score: float
    weighted_negative_score: float
    
    # Keyword-based evidence
    top_positive_keywords: List[Tuple[str, int]]
    top_negative_keywords: List[Tuple[str, int]]
    
    # Time-based sentiment
    sentiment_trend: str  # "improving", "declining", "stable", "volatile"
    
    # Additional metrics
    average_sentiment_score: float
    sentiment_variance: float
    dominant_signal_type: str  # news, social, or finance


@dataclass
class AggregateSentimentReport:
    """Aggregate sentiment report across all categories."""
    timestamp: datetime.datetime
    total_categories_analyzed: int
    categories_with_sentiment: List[str]
    
    # Aggregated metrics
    overall_market_sentiment: SentimentLabel
    overall_sentiment_score: float
    sentiment_distribution: Dict[str, int]  # {positive: count, neutral: count, negative: count, mixed: count}
    
    # Category-specific results
    category_sentiments: Dict[str, SentimentAnalysisResult]
    
    # Top sentiments
    most_positive_categories: List[Tuple[str, float]]
    most_negative_categories: List[Tuple[str, float]]
    most_neutral_categories: List[Tuple[str, float]]
    
    # Signal type breakdown
    sentiment_by_signal_type: Dict[str, Dict[str, Any]]
    
    # Trend insights
    improving_sentiment_categories: List[str]
    declining_sentiment_categories: List[str]
    
    # Summary
    summary: str


@dataclass
class TrendDetectionResult:
    """Result of trend detection analysis."""
    timestamp: datetime.datetime
    keyword_frequencies: Dict[str, int]
    category_frequencies: Dict[str, int]
    
    # Spike detection
    keyword_spikes: Dict[str, Dict[str, Any]]
    category_spikes: Dict[str, Dict[str, Any]]
    
    # Trend intensity
    keyword_trend_intensity: Dict[str, str]
    category_trend_intensity: Dict[str, str]
    
    # Historical comparison
    keyword_historical_avg: Dict[str, float]
    keyword_historical_std: Dict[str, float]
    category_historical_avg: Dict[str, float]
    category_historical_std: Dict[str, float]
    
    # Summary
    top_trending_keywords: List[Tuple[str, int]]
    top_trending_categories: List[Tuple[str, int]]
    sudden_spikes_detected: List[Dict[str, Any]]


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
    
    # Trend detection features
    category_trend_strength: Optional[float]
    keyword_spike_count: Optional[int]
    top_category_frequency: Optional[int]
    
    # Sentiment features
    category_sentiment_score: Optional[float]
    sentiment_confidence: Optional[float]
    sentiment_variance: Optional[float]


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
    trend_detection: Dict[str, Any]
    sentiment_analysis: Dict[str, Any]  # Added sentiment analysis results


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
        
        cleaned = title.lower()
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = re.sub(r'[^\w\s\.\,\!\?\-\&\']', '', cleaned)
        cleaned = re.sub(r'\b\d+(?:\.\d+)?\b(?!%)', '', cleaned)
        
        # Fix common abbreviations
        replacements = {
            r'\bai\b': 'AI', r'\bml\b': 'machine learning', r'\bnlp\b': 'natural language processing',
            r'\bar\b': 'augmented reality', r'\bvr\b': 'virtual reality', r'\bev\b': 'electric vehicle',
            r'\bdefi\b': 'decentralized finance', r'\bnft\b': 'non-fungible token', r'\bweb3\b': 'web3',
        }
        
        for pattern, replacement in replacements.items():
            cleaned = re.sub(pattern, replacement, cleaned)
        
        cleaned = '. '.join(s.capitalize() for s in cleaned.split('. '))
        
        if len(cleaned) > 200:
            cleaned = cleaned[:197] + "..."
        
        return cleaned.strip()
    
    @staticmethod
    def normalize_content(content: str) -> str:
        """Clean and normalize content text."""
        if not content or not isinstance(content, str):
            return ""
        
        cleaned = content.lower()
        cleaned = re.sub(r'<[^>]+>', '', cleaned)
        cleaned = re.sub(r'https?://\S+|www\.\S+', '[URL]', cleaned)
        cleaned = re.sub(r'\S+@\S+', '[EMAIL]', cleaned)
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = re.sub(r'[^\w\s\.\,\!\?\-\'\"]', '', cleaned)
        cleaned = re.sub(r'\.{2,}', '.', cleaned)
        cleaned = re.sub(r'\!{2,}', '!', cleaned)
        cleaned = re.sub(r'\?{2,}', '?', cleaned)
        cleaned = re.sub(r'\b\d+\b(?!\.)', '', cleaned)
        
        term_mappings = {
            r'\bu\.s\.\b': 'US', r'\busa\b': 'US', r'\buk\b': 'UK',
            r'\bpercent\b': '%', r'\bdollar\b': '$', r'\bmillion\b': 'M',
            r'\bbillion\b': 'B', r'\btrillion\b': 'T',
        }
        
        for pattern, replacement in term_mappings.items():
            cleaned = re.sub(pattern, replacement, cleaned)
        
        words = cleaned.split()
        cleaned_words = []
        prev_word = None
        for word in words:
            if word != prev_word:
                cleaned_words.append(word)
                prev_word = word
        
        cleaned = ' '.join(cleaned_words)
        
        if len(cleaned) > 1000:
            cleaned = cleaned[:997] + "..."
        
        return cleaned.strip()
    
    @staticmethod
    def normalize_category(category: str) -> str:
        """Standardize category names."""
        if not category:
            return "Other"
        
        cleaned = category.strip().lower()
        
        category_map = {
            'ai': 'AI', 'artificial intelligence': 'AI', 'machine learning': 'Machine Learning',
            'ml': 'Machine Learning', 'genai': 'Generative AI', 'generative ai': 'Generative AI',
            'llm': 'LLM', 'crypto': 'Crypto', 'cryptocurrency': 'Crypto', 'bitcoin': 'Bitcoin',
            'ethereum': 'Ethereum', 'defi': 'DeFi', 'nft': 'NFT', 'web3': 'Web3',
            'energy': 'Energy', 'solar': 'Solar', 'wind': 'Wind', 'nuclear': 'Nuclear',
            'oil': 'Oil & Gas', 'gas': 'Oil & Gas', 'gaming': 'Gaming', 'esports': 'Esports',
            'ev': 'EV', 'electric vehicle': 'EV', 'semiconductor': 'Semiconductors',
            'healthcare': 'Healthcare', 'biotech': 'Biotech', 'fintech': 'Fintech',
            'cybersecurity': 'Cybersecurity', 'space': 'Space', 'metaverse': 'Metaverse',
        }
        
        for key, value in category_map.items():
            if key in cleaned:
                return value
        
        return ' '.join(word.capitalize() for word in cleaned.split())


class SentimentAnalyzer:
    """
    Performs sentiment analysis on trending data per category using keyword-based logic.
    Classifies as Positive, Neutral, or Negative with confidence scoring.
    """
    
    # Comprehensive positive keywords by category
    POSITIVE_KEYWORDS = {
        # General positive
        "default": [
            "surge", "surged", "surges", "rally", "rallies", "rallied", "boom", "booming",
            "growth", "growing", "increase", "increased", "rising", "rise", "up", "higher",
            "record", "all-time high", "ATH", "breakthrough", "breakthroughs",
            "launch", "launched", "launching", "unveil", "unveiled", "announce", "announced",
            "partnership", "partner", "acquisition", "acquire", "investment", "invest",
            "profit", "profitable", "revenue", "earnings", "beat", "exceed", "exceeded",
            "adoption", "adopted", "mainstream", "innovation", "innovative",
            "leader", "leading", "dominant", "win", "won", "success", "successful",
            "approval", "approved", "clearance", "authorized", "green light",
            "upgrade", "upgraded", "positive", "bullish", "optimistic", "confidence"
        ],
        
        # Category-specific positive keywords
        "AI": [
            "breakthrough ai", "state-of-the-art", "cutting-edge", "revolutionary",
            "human-level", "superhuman", "breakthrough", "milestone"
        ],
        "Crypto": [
            "moon", "lambo", "hodl", "diamond hands", "to the moon", "parabolic",
            "institutional inflow", "adoption surge", "new highs"
        ],
        "EV": [
            "range record", "charging speed", "price cut", "affordable", "mass adoption",
            "market share gain", "production milestone"
        ],
        "Semiconductors": [
            "yield improvement", "efficiency gain", "performance leap", "node advantage",
            "supply secured", "demand surge"
        ],
        "Healthcare": [
            "cure", "breakthrough treatment", "efficacy", "survival rate", "remission",
            "fda approval", "life-saving", "promising results"
        ],
        "Energy": [
            "record efficiency", "cost parity", "grid stability", "energy independence",
            "carbon reduction", "clean energy", "sustainable"
        ],
        "Gaming": [
            "hit game", "record sales", "critical acclaim", "player base growth",
            "esports champion", "streaming record"
        ],
        "Space": [
            "successful launch", "orbit achieved", "landing successful", "mission accomplished",
            "historic", "milestone", "breakthrough"
        ],
        "Fintech": [
            "valuation surge", "unicorn", "profitability", "user growth", "market expansion",
            "regulatory approval", "banking license"
        ],
        "Cybersecurity": [
            "breach prevented", "threat neutralized", "zero-day patched", "security victory",
            "protection enhanced", "compliance achieved"
        ]
    }
    
    # Comprehensive negative keywords by category
    NEGATIVE_KEYWORDS = {
        # General negative
        "default": [
            "drop", "dropped", "fall", "fell", "falling", "decline", "declined", "declining",
            "crash", "crashed", "plunge", "plunged", "plummet", "plummeted", "tumble", "tumbled",
            "loss", "losses", "losing", "down", "lower", "decrease", "decreased",
            "breach", "breached", "hack", "hacked", "cyberattack", "ransomware",
            "lawsuit", "sue", "sued", "litigation", "investigation", "investigated",
            "fine", "fined", "penalty", "sanction", "regulatory", "crackdown",
            "delay", "delayed", "setback", "setbacks", "failure", "failed",
            "warning", "downgrade", "downgraded", "negative", "bearish", "pessimistic",
            "concern", "concerns", "worry", "worries", "uncertainty", "volatility"
        ],
        
        # Category-specific negative keywords
        "AI": [
            "ai safety", "alignment problem", "bias", "hallucination", "job displacement",
            "ethical concerns", "regulation risk", "capability plateau"
        ],
        "Crypto": [
            "crash", "dump", "bear market", "exchange hack", "rug pull", "scam",
            "regulation", "ban", "delist", "liquidation", "bankruptcy"
        ],
        "EV": [
            "range anxiety", "charging desert", "price hike", "supply chain", "delay",
            "recall", "quality issue", "production halt", "demand slowdown"
        ],
        "Semiconductors": [
            "shortage", "supply constraint", "backlog", "lead time increase",
            "geopolitical risk", "export ban", "yield issue", "defect"
        ],
        "Healthcare": [
            "side effect", "trial failure", "fda rejection", "safety concern",
            "efficacy issue", "setback", "delay", "shortage"
        ],
        "Energy": [
            "price spike", "supply disruption", "grid failure", "blackout",
            "environmental", "spill", "disaster", "regulatory block"
        ],
        "Gaming": [
            "flop", "review bomb", "delay", "cancel", "layoff", "studio closure",
            "controversy", "boycott", "cheating scandal"
        ],
        "Space": [
            "explosion", "failure", "anomaly", "loss of vehicle", "mission abort",
            "delay", "budget cut", "technical issue"
        ],
        "Fintech": [
            "valuation cut", "down round", "layoff", "bankruptcy", "fraud",
            "regulatory fine", "licensing issue", "bank run"
        ],
        "Cybersecurity": [
            "breach", "data leak", "ransomware attack", "vulnerability", "exploit",
            "zero-day", "compromised", "infiltration", "data loss"
        ]
    }
    
    # Neutral indicators (reduces confidence in extreme sentiment)
    NEUTRAL_INDICATORS = [
        "announce", "report", "release", "update", "discuss", "analyze", "review",
        "according to", "based on", "as per", "in line with", "expected",
        "forecast", "project", "estimate", "guidance", "outlook"
    ]
    
    # Sentiment modifiers (amplify or reduce sentiment)
    INTENSIFIERS = {
        "very": 1.5, "extremely": 2.0, "highly": 1.8, "significantly": 1.6,
        "slightly": 0.7, "somewhat": 0.8, "moderately": 0.9
    }
    
    def __init__(self, confidence_threshold: float = 0.6):
        """
        Initialize sentiment analyzer.
        
        Args:
            confidence_threshold: Minimum confidence to assign non-neutral sentiment
        """
        self.confidence_threshold = confidence_threshold
        self._historical_sentiment: Dict[str, List[float]] = defaultdict(list)
    
    def analyze_entry_sentiment(self, entry: TrendingEntry) -> Tuple[float, float, Dict[str, Any]]:
        """
        Analyze sentiment for a single entry.
        
        Args:
            entry: Trending entry to analyze
            
        Returns:
            Tuple of (sentiment_score, confidence, details)
            sentiment_score: -1 to 1
            confidence: 0 to 1
            details: Additional analysis details
        """
        text = f"{entry.title} {entry.content}".lower()
        
        # Get category-specific keywords or use defaults
        pos_keywords = self.POSITIVE_KEYWORDS.get(entry.category, self.POSITIVE_KEYWORDS["default"])
        neg_keywords = self.NEGATIVE_KEYWORDS.get(entry.category, self.NEGATIVE_KEYWORDS["default"])
        
        # Count keyword occurrences with weighting
        pos_count = 0
        neg_count = 0
        neutral_count = 0
        
        # Track specific keywords found
        found_positive = []
        found_negative = []
        
        # Check for positive keywords
        for keyword in pos_keywords:
            if keyword in text:
                # Check for intensifiers before keyword
                intensifier = 1.0
                for intens, multiplier in self.INTENSIFIERS.items():
                    if f"{intens} {keyword}" in text or f"{intens} {keyword}" in text:
                        intensifier = multiplier
                        break
                
                count = text.count(keyword) * intensifier
                pos_count += count
                found_positive.append((keyword, count))
        
        # Check for negative keywords
        for keyword in neg_keywords:
            if keyword in text:
                intensifier = 1.0
                for intens, multiplier in self.INTENSIFIERS.items():
                    if f"{intens} {keyword}" in text or f"{intens} {keyword}" in text:
                        intensifier = multiplier
                        break
                
                count = text.count(keyword) * intensifier
                neg_count += count
                found_negative.append((keyword, count))
        
        # Check for neutral indicators
        for indicator in self.NEUTRAL_INDICATORS:
            if indicator in text:
                neutral_count += text.count(indicator)
        
        # Calculate raw sentiment score (-1 to 1)
        total_sentiment_weight = pos_count + neg_count
        if total_sentiment_weight > 0:
            raw_score = (pos_count - neg_count) / total_sentiment_weight
        else:
            raw_score = 0.0
        
        # Adjust for neutral content
        if neutral_count > total_sentiment_weight:
            raw_score *= 0.7  # Reduce sentiment strength for neutral content
        
        # Consider engagement metrics as signal strength
        engagement_score = min(1.0, entry.engagement_metrics.get('trending_score', 0.5))
        
        # Calculate confidence based on keyword density and engagement
        word_count = len(text.split())
        if word_count > 0:
            keyword_density = total_sentiment_weight / word_count
            confidence = min(0.95, 0.3 + (keyword_density * 2) + (engagement_score * 0.3))
        else:
            confidence = 0.3
        
        # Adjust for signal type
        if entry.signal_type == "finance":
            confidence *= 0.9  # Financial news tends to be more measured
        elif entry.signal_type == "social":
            confidence *= 1.1  # Social signals can be more extreme but less reliable
            confidence = min(0.95, confidence)
        
        # Round to 3 decimal places
        sentiment_score = round(raw_score, 3)
        confidence = round(confidence, 3)
        
        details = {
            "positive_keywords": found_positive[:5],  # Top 5
            "negative_keywords": found_negative[:5],
            "neutral_indicators_count": neutral_count,
            "keyword_density": round(keyword_density, 4) if word_count > 0 else 0,
            "engagement_boost": engagement_score
        }
        
        return sentiment_score, confidence, details
    
    def analyze_category_sentiment(self, category: str, entries: List[TrendingEntry]) -> SentimentAnalysisResult:
        """
        Aggregate sentiment analysis for a specific category.
        
        Args:
            category: Category name
            entries: List of entries belonging to this category
            
        Returns:
            SentimentAnalysisResult for the category
        """
        if not entries:
            return self._create_empty_result(category)
        
        # Analyze each entry
        sentiments = []
        confidences = []
        positive_count = 0
        neutral_count = 0
        negative_count = 0
        
        weighted_positive_sum = 0.0
        weighted_neutral_sum = 0.0
        weighted_negative_sum = 0.0
        
        all_positive_keywords = []
        all_negative_keywords = []
        
        signal_type_counts = defaultdict(int)
        
        for entry in entries:
            score, confidence, details = self.analyze_entry_sentiment(entry)
            sentiments.append(score)
            confidences.append(confidence)
            
            # Classify based on score
            if score > 0.2:
                positive_count += 1
                weighted_positive_sum += score * confidence
            elif score < -0.2:
                negative_count += 1
                weighted_negative_sum += abs(score) * confidence
            else:
                neutral_count += 1
                weighted_neutral_sum += confidence
            
            # Track keywords
            for kw, count in details.get("positive_keywords", []):
                all_positive_keywords.extend([kw] * int(count))
            for kw, count in details.get("negative_keywords", []):
                all_negative_keywords.extend([kw] * int(count))
            
            signal_type_counts[entry.signal_type] += 1
        
        # Calculate weighted sentiment score
        total_weight = sum(confidences)
        if total_weight > 0:
            weighted_score = sum(s * c for s, c in zip(sentiments, confidences)) / total_weight
        else:
            weighted_score = 0.0
        
        # Determine sentiment label
        if weighted_score > 0.3:
            sentiment_label = SentimentLabel.POSITIVE
        elif weighted_score < -0.3:
            sentiment_label = SentimentLabel.NEGATIVE
        elif -0.1 <= weighted_score <= 0.1 and (positive_count == 0 and negative_count == 0):
            sentiment_label = SentimentLabel.NEUTRAL
        else:
            sentiment_label = SentimentLabel.MIXED
        
        # Calculate confidence in this aggregated result
        if len(entries) > 10:
            confidence_base = 0.8
        elif len(entries) > 5:
            confidence_base = 0.7
        elif len(entries) > 2:
            confidence_base = 0.6
        else:
            confidence_base = 0.4
        
        sentiment_variance = np.var(sentiments) if len(sentiments) > 1 else 0
        confidence = min(0.95, confidence_base * (1 - sentiment_variance))
        
        # Determine sentiment trend (comparing with historical)
        hist_scores = self._historical_sentiment.get(category, [])
        if len(hist_scores) >= 3:
            recent_avg = mean(hist_scores[-3:])
            if weighted_score > recent_avg + 0.2:
                sentiment_trend = "improving"
            elif weighted_score < recent_avg - 0.2:
                sentiment_trend = "declining"
            elif sentiment_variance > 0.3:
                sentiment_trend = "volatile"
            else:
                sentiment_trend = "stable"
        else:
            sentiment_trend = "stable"
        
        # Update historical data
        self._historical_sentiment[category].append(weighted_score)
        if len(self._historical_sentiment[category]) > 30:
            self._historical_sentiment[category].pop(0)
        
        # Determine dominant signal type
        dominant_signal = max(signal_type_counts.items(), key=lambda x: x[1])[0] if signal_type_counts else "news"
        
        # Top keywords
        top_positive = Counter(all_positive_keywords).most_common(5)
        top_negative = Counter(all_negative_keywords).most_common(5)
        
        return SentimentAnalysisResult(
            category=category,
            sentiment_label=sentiment_label,
            sentiment_score=round(weighted_score, 3),
            confidence=round(confidence, 3),
            positive_count=positive_count,
            neutral_count=neutral_count,
            negative_count=negative_count,
            total_entries=len(entries),
            weighted_positive_score=round(weighted_positive_sum, 3),
            weighted_neutral_score=round(weighted_neutral_sum, 3),
            weighted_negative_score=round(weighted_negative_sum, 3),
            top_positive_keywords=top_positive,
            top_negative_keywords=top_negative,
            sentiment_trend=sentiment_trend,
            average_sentiment_score=round(mean(sentiments), 3),
            sentiment_variance=round(sentiment_variance, 3),
            dominant_signal_type=dominant_signal
        )
    
    def _create_empty_result(self, category: str) -> SentimentAnalysisResult:
        """Create an empty sentiment result for categories with no data."""
        return SentimentAnalysisResult(
            category=category,
            sentiment_label=SentimentLabel.NEUTRAL,
            sentiment_score=0.0,
            confidence=0.0,
            positive_count=0,
            neutral_count=0,
            negative_count=0,
            total_entries=0,
            weighted_positive_score=0.0,
            weighted_neutral_score=0.0,
            weighted_negative_score=0.0,
            top_positive_keywords=[],
            top_negative_keywords=[],
            sentiment_trend="stable",
            average_sentiment_score=0.0,
            sentiment_variance=0.0,
            dominant_signal_type="none"
        )
    
    def generate_sentiment_report(self, dataset: CleanedTrendingDataset) -> AggregateSentimentReport:
        """
        Generate comprehensive sentiment report across all categories.
        
        Args:
            dataset: Cleaned trending dataset
            
        Returns:
            AggregateSentimentReport with sentiment analysis for all categories
        """
        logger.info(f"Generating sentiment report for {len(dataset.entries)} entries")
        
        # Group entries by category
        entries_by_category = defaultdict(list)
        for entry in dataset.entries:
            entries_by_category[entry.category].append(entry)
        
        # Analyze each category
        category_results = {}
        sentiment_distribution = defaultdict(int)
        
        for category, entries in entries_by_category.items():
            result = self.analyze_category_sentiment(category, entries)
            category_results[category] = result
            sentiment_distribution[result.sentiment_label.value] += 1
        
        # Calculate overall market sentiment
        all_scores = [r.sentiment_score for r in category_results.values()]
        overall_score = mean(all_scores) if all_scores else 0.0
        
        if overall_score > 0.2:
            overall_label = SentimentLabel.POSITIVE
        elif overall_score < -0.2:
            overall_label = SentimentLabel.NEGATIVE
        else:
            overall_label = SentimentLabel.NEUTRAL
        
        # Find top sentiments
        positive_cats = [(c, r.sentiment_score) for c, r in category_results.items() if r.sentiment_score > 0]
        negative_cats = [(c, r.sentiment_score) for c, r in category_results.items() if r.sentiment_score < 0]
        neutral_cats = [(c, abs(r.sentiment_score)) for c, r in category_results.items() if -0.1 <= r.sentiment_score <= 0.1]
        
        positive_cats.sort(key=lambda x: x[1], reverse=True)
        negative_cats.sort(key=lambda x: x[1])
        neutral_cats.sort(key=lambda x: x[1])
        
        # Sentiment by signal type
        sentiment_by_type = defaultdict(lambda: {"total": 0, "positive": 0, "neutral": 0, "negative": 0, "avg_score": 0.0})
        scores_by_type = defaultdict(list)
        
        for entry in dataset.entries:
            sentiment_type = sentiment_by_type[entry.signal_type]
            sentiment_type["total"] += 1
            
            # Use entry's sentiment score (already computed)
            if entry.sentiment_score > 0.2:
                sentiment_type["positive"] += 1
            elif entry.sentiment_score < -0.2:
                sentiment_type["negative"] += 1
            else:
                sentiment_type["neutral"] += 1
            
            scores_by_type[entry.signal_type].append(entry.sentiment_score)
        
        for sig_type in scores_by_type:
            sentiment_by_type[sig_type]["avg_score"] = round(mean(scores_by_type[sig_type]), 3)
        
        # Identify improving/declining categories
        improving = [c for c, r in category_results.items() if r.sentiment_trend == "improving"]
        declining = [c for c, r in category_results.items() if r.sentiment_trend == "declining"]
        
        # Generate summary
        summary = f"Market sentiment is {overall_label.value} with score {overall_score:.2f}. "
        summary += f"Most positive: {positive_cats[0][0] if positive_cats else 'none'} ({positive_cats[0][1]:.2f}), "
        summary += f"Most negative: {negative_cats[0][0] if negative_cats else 'none'} ({negative_cats[0][1]:.2f}). "
        summary += f"{len(improving)} categories showing improving sentiment, {len(declining)} declining."
        
        report = AggregateSentimentReport(
            timestamp=datetime.datetime.now(),
            total_categories_analyzed=len(category_results),
            categories_with_sentiment=list(category_results.keys()),
            overall_market_sentiment=overall_label,
            overall_sentiment_score=round(overall_score, 3),
            sentiment_distribution=dict(sentiment_distribution),
            category_sentiments=category_results,
            most_positive_categories=positive_cats[:5],
            most_negative_categories=negative_cats[:5],
            most_neutral_categories=neutral_cats[:5],
            sentiment_by_signal_type=dict(sentiment_by_type),
            improving_sentiment_categories=improving,
            declining_sentiment_categories=declining,
            summary=summary
        )
        
        logger.info(f"Sentiment report complete: {report.summary}")
        return report


class DataQualityFilter:
    """Filter for assessing and filtering data quality."""
    
    MIN_TITLE_LENGTH = 10
    MAX_TITLE_LENGTH = 200
    MIN_CONTENT_LENGTH = 50
    MAX_CONTENT_LENGTH = 5000
    
    SPAM_PATTERNS = [
        r'click here', r'subscribe now', r'buy now', r'limited time',
        r'act now', r'don\'t miss', r'guaranteed', r'no risk',
        r'free.*money', r'make money fast', r'get rich',
    ]
    
    @classmethod
    def calculate_quality_score(cls, entry: TrendingEntry) -> float:
        """Calculate comprehensive quality score (0-1)."""
        scores = []
        
        title_score = cls._assess_title_quality(entry.title)
        scores.append(("title", title_score, 0.30))
        
        content_score = cls._assess_content_quality(entry.content)
        scores.append(("content", content_score, 0.40))
        
        engagement_score = cls._assess_engagement_quality(entry.engagement_metrics)
        scores.append(("engagement", engagement_score, 0.20))
        
        signal_score