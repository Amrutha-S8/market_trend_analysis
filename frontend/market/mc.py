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


class MarketTrend(Enum):
    """Market trend prediction for categories."""
    RISING = "RISING"
    STABLE = "STABLE"
    DECLINING = "DECLINING"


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
    sentiment_score: float
    confidence: float
    positive_count: int
    neutral_count: int
    negative_count: int
    total_entries: int
    weighted_positive_score: float
    weighted_neutral_score: float
    weighted_negative_score: float
    top_positive_keywords: List[Tuple[str, int]]
    top_negative_keywords: List[Tuple[str, int]]
    sentiment_trend: str
    average_sentiment_score: float
    sentiment_variance: float
    dominant_signal_type: str


@dataclass
class AggregateSentimentReport:
    """Aggregate sentiment report across all categories."""
    timestamp: datetime.datetime
    total_categories_analyzed: int
    categories_with_sentiment: List[str]
    overall_market_sentiment: SentimentLabel
    overall_sentiment_score: float
    sentiment_distribution: Dict[str, int]
    category_sentiments: Dict[str, SentimentAnalysisResult]
    most_positive_categories: List[Tuple[str, float]]
    most_negative_categories: List[Tuple[str, float]]
    most_neutral_categories: List[Tuple[str, float]]
    sentiment_by_signal_type: Dict[str, Dict[str, Any]]
    improving_sentiment_categories: List[str]
    declining_sentiment_categories: List[str]
    summary: str


@dataclass
class TrendDetectionResult:
    """Result of trend detection analysis."""
    timestamp: datetime.datetime
    keyword_frequencies: Dict[str, int]
    category_frequencies: Dict[str, int]
    keyword_spikes: Dict[str, Dict[str, Any]]
    category_spikes: Dict[str, Dict[str, Any]]
    keyword_trend_intensity: Dict[str, str]
    category_trend_intensity: Dict[str, str]
    keyword_historical_avg: Dict[str, float]
    keyword_historical_std: Dict[str, float]
    category_historical_avg: Dict[str, float]
    category_historical_std: Dict[str, float]
    top_trending_keywords: List[Tuple[str, int]]
    top_trending_categories: List[Tuple[str, int]]
    sudden_spikes_detected: List[Dict[str, Any]]


@dataclass
class CategoryTrendPrediction:
    """Trend prediction for a single category."""
    category: str
    trend: MarketTrend  # RISING, STABLE, or DECLINING
    confidence: float  # 0-1 confidence score
    frequency_score: float  # 0-1 normalized frequency score
    sentiment_score: float  # -1 to 1 sentiment score
    sentiment_label: SentimentLabel
    frequency_rank: int  # Rank among all categories
    reasoning: str  # Explanation of prediction
    supporting_factors: Dict[str, Any]  # Additional metrics


@dataclass
class TrendPredictionReport:
    """Complete trend prediction report combining all analyses."""
    timestamp: datetime.datetime
    predictions: List[CategoryTrendPrediction]
    summary: str
    market_outlook: str  # Overall market outlook
    top_rising_categories: List[CategoryTrendPrediction]
    top_declining_categories: List[CategoryTrendPrediction]
    stable_categories: List[CategoryTrendPrediction]
    recommendation: str  # Actionable recommendation


@dataclass
class FeatureSet:
    """Engineered features for model input."""
    returns_1d: float
    returns_5d: float
    returns_21d: float
    volatility_5d: float
    volatility_21d: float
    rsi_14d: float
    sma_20_ratio: float
    ema_12_26_ratio: float
    volume_ratio_5d: float
    obv_trend: float
    vix_level: Optional[float]
    sector_performance: Optional[float]
    macro_sentiment: Optional[float]
    trending_sentiment_aggregate: Optional[float]
    category_trend_strength: Optional[float]
    keyword_spike_count: Optional[int]
    top_category_frequency: Optional[int]
    category_sentiment_score: Optional[float]
    sentiment_confidence: Optional[float]
    sentiment_variance: Optional[float]


@dataclass
class FinalTrendPrediction:
    """Final prediction output for the market trend agent."""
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
    sentiment_analysis: Dict[str, Any]
    category_predictions: List[Dict[str, Any]]  # Added category-level predictions


class DataIngestionError(Exception):
    """Raised when data fetching fails."""
    pass


class TrendPredictor:
    """
    Combines frequency and sentiment analysis to predict category trends.
    Rules:
    - High frequency + positive sentiment → RISING
    - Medium frequency or mixed sentiment → STABLE
    - Low frequency or negative sentiment → DECLINING
    """
    
    # Thresholds for frequency scoring (normalized 0-1)
    FREQUENCY_THRESHOLDS = {
        "very_low": 0.1,
        "low": 0.25,
        "medium": 0.5,
        "high": 0.75,
        "very_high": 0.9
    }
    
    # Sentiment thresholds (-1 to 1)
    SENTIMENT_THRESHOLDS = {
        "very_negative": -0.6,
        "negative": -0.3,
        "neutral": 0.1,
        "positive": 0.3,
        "very_positive": 0.6
    }
    
    # Weight factors for different signal types
    SIGNAL_TYPE_WEIGHTS = {
        "finance": 1.2,  # Financial news has higher impact
        "news": 1.0,     # Regular news medium impact
        "social": 0.8    # Social media lower impact
    }
    
    def __init__(self, frequency_weight: float = 0.4, sentiment_weight: float = 0.6):
        """
        Initialize trend predictor.
        
        Args:
            frequency_weight: Weight given to frequency score (0-1)
            sentiment_weight: Weight given to sentiment score (0-1)
        """
        self.frequency_weight = frequency_weight
        self.sentiment_weight = sentiment_weight
        self._historical_predictions: Dict[str, List[MarketTrend]] = defaultdict(list)
    
    def normalize_frequency(self, frequency: int, max_frequency: int, min_frequency: int = 0) -> float:
        """
        Normalize frequency score to 0-1 scale.
        
        Args:
            frequency: Current frequency count
            max_frequency: Maximum frequency across all categories
            min_frequency: Minimum frequency across all categories
            
        Returns:
            Normalized frequency score (0-1)
        """
        if max_frequency == min_frequency:
            return 0.5
        
        normalized = (frequency - min_frequency) / (max_frequency - min_frequency)
        return round(normalized, 3)
    
    def calculate_frequency_score(self, frequency: int, rank: int, total_categories: int) -> float:
        """
        Calculate frequency score considering both absolute and relative frequency.
        
        Args:
            frequency: Raw frequency count
            rank: Rank among categories (1 = highest)
            total_categories: Total number of categories
            
        Returns:
            Frequency score (0-1)
        """
        # Rank-based score (higher rank = higher score)
        rank_score = 1.0 - ((rank - 1) / total_categories) if total_categories > 0 else 0.5
        
        # Absolute frequency score (cap at 100 mentions)
        abs_score = min(1.0, frequency / 100)
        
        # Combine scores
        combined_score = (rank_score * 0.6) + (abs_score * 0.4)
        
        return round(combined_score, 3)
    
    def calculate_sentiment_impact(self, sentiment_result: SentimentAnalysisResult) -> float:
        """
        Calculate sentiment impact score considering both score and confidence.
        
        Args:
            sentiment_result: Sentiment analysis result
            
        Returns:
            Sentiment impact score (-1 to 1)
        """
        # Base sentiment score
        sentiment_score = sentiment_result.sentiment_score
        
        # Adjust by confidence
        confidence_adjusted = sentiment_score * sentiment_result.confidence
        
        # Adjust by signal type weight
        signal_weight = self.SIGNAL_TYPE_WEIGHTS.get(sentiment_result.dominant_signal_type, 1.0)
        
        # Adjust by sentiment trend
        trend_adjustment = 0.0
        if sentiment_result.sentiment_trend == "improving":
            trend_adjustment = 0.1
        elif sentiment_result.sentiment_trend == "declining":
            trend_adjustment = -0.1
        
        final_score = confidence_adjusted * signal_weight + trend_adjustment
        
        # Clamp to -1 to 1
        return round(max(-1.0, min(1.0, final_score)), 3)
    
    def determine_trend(self, frequency_score: float, sentiment_impact: float) -> MarketTrend:
        """
        Determine trend direction based on frequency and sentiment.
        
        Rules:
        - High frequency (>=0.6) + Positive sentiment (>0.2) → RISING
        - High frequency + Neutral sentiment → STABLE
        - Medium frequency (0.3-0.6) + Any sentiment → STABLE
        - Low frequency (<0.3) + Negative sentiment (<-0.2) → DECLINING
        - Low frequency + Neutral/Positive → STABLE
        - Very negative sentiment (<-0.5) regardless of frequency → DECLINING
        - Very positive sentiment (>0.6) + Medium+ frequency → RISING
        
        Args:
            frequency_score: Normalized frequency score (0-1)
            sentiment_impact: Sentiment impact score (-1 to 1)
            
        Returns:
            MarketTrend prediction
        """
        # Very negative sentiment overrides
        if sentiment_impact <= -0.5:
            return MarketTrend.DECLINING
        
        # Very positive sentiment with decent frequency
        if sentiment_impact >= 0.6 and frequency_score >= 0.4:
            return MarketTrend.RISING
        
        # High frequency with positive sentiment
        if frequency_score >= 0.6 and sentiment_impact > 0.2:
            return MarketTrend.RISING
        
        # Low frequency with negative sentiment
        if frequency_score < 0.3 and sentiment_impact < -0.2:
            return MarketTrend.DECLINING
        
        # High frequency with neutral sentiment
        if frequency_score >= 0.6 and -0.2 <= sentiment_impact <= 0.2:
            return MarketTrend.STABLE
        
        # Medium frequency
        if 0.3 <= frequency_score < 0.6:
            return MarketTrend.STABLE
        
        # Default
        return MarketTrend.STABLE
    
    def calculate_confidence(self, frequency_score: float, sentiment_impact: float, 
                            sentiment_confidence: float, entry_count: int,
                            has_spike: bool = False) -> float:
        """
        Calculate confidence score for the trend prediction.
        
        Args:
            frequency_score: Normalized frequency score
            sentiment_impact: Sentiment impact score
            sentiment_confidence: Confidence from sentiment analysis
            entry_count: Number of entries analyzed for this category
            has_spike: Whether a sudden spike was detected
            
        Returns:
            Confidence score (0-1)
        """
        confidence = 0.5  # Base confidence
        
        # Frequency confidence
        if frequency_score >= 0.7:
            confidence += 0.2
        elif frequency_score >= 0.4:
            confidence += 0.1
        elif frequency_score <= 0.2:
            confidence += 0.05  # Low frequency is also confident (absence of trend)
        
        # Sentiment confidence
        confidence += sentiment_confidence * 0.2
        
        # Entry count confidence
        if entry_count >= 10:
            confidence += 0.15
        elif entry_count >= 5:
            confidence += 0.1
        elif entry_count >= 2:
            confidence += 0.05
        
        # Spike boost
        if has_spike:
            confidence += 0.1
        
        # Agreement between frequency and sentiment
        trend = self.determine_trend(frequency_score, sentiment_impact)
        if trend == MarketTrend.RISING and sentiment_impact > 0.3 and frequency_score > 0.5:
            confidence += 0.1
        elif trend == MarketTrend.DECLINING and sentiment_impact < -0.3 and frequency_score < 0.4:
            confidence += 0.1
        elif trend == MarketTrend.STABLE and -0.2 <= sentiment_impact <= 0.2:
            confidence += 0.05
        
        # Cap at 0.95
        return round(min(0.95, confidence), 3)
    
    def generate_reasoning(self, category: str, frequency_score: float, sentiment_impact: float,
                          sentiment_label: SentimentLabel, has_spike: bool) -> str:
        """
        Generate human-readable reasoning for the prediction.
        
        Args:
            category: Category name
            frequency_score: Frequency score (0-1)
            sentiment_impact: Sentiment impact (-1 to 1)
            sentiment_label: Sentiment classification
            has_spike: Whether spike was detected
            
        Returns:
            Explanation string
        """
        # Frequency description
        if frequency_score >= 0.7:
            freq_desc = "very high frequency of mentions"
        elif frequency_score >= 0.5:
            freq_desc = "high frequency of mentions"
        elif frequency_score >= 0.3:
            freq_desc = "moderate frequency of mentions"
        elif frequency_score >= 0.1:
            freq_desc = "low frequency of mentions"
        else:
            freq_desc = "very low frequency of mentions"
        
        # Sentiment description
        if sentiment_impact >= 0.5:
            sent_desc = f"strongly {sentiment_label.value} sentiment"
        elif sentiment_impact >= 0.2:
            sent_desc = f"{sentiment_label.value} sentiment"
        elif sentiment_impact <= -0.5:
            sent_desc = f"strongly {sentiment_label.value} sentiment"
        elif sentiment_impact <= -0.2:
            sent_desc = f"{sentiment_label.value} sentiment"
        else:
            sent_desc = "neutral sentiment"
        
        # Combine
        reasoning = f"{category} shows {freq_desc} with {sent_desc}"
        
        if has_spike:
            reasoning += " and a sudden spike in activity"
        
        # Add trend conclusion
        trend = self.determine_trend(frequency_score, sentiment_impact)
        if trend == MarketTrend.RISING:
            reasoning += ", indicating upward momentum"
        elif trend == MarketTrend.DECLINING:
            reasoning += ", suggesting waning interest"
        else:
            reasoning += ", showing stable market interest"
        
        return reasoning
    
    def predict_category_trends(self, trend_detection: TrendDetectionResult,
                                sentiment_report: AggregateSentimentReport) -> TrendPredictionReport:
        """
        Generate trend predictions for all categories by combining frequency and sentiment.
        
        Args:
            trend_detection: Results from trend detection
            sentiment_report: Results from sentiment analysis
            
        Returns:
            TrendPredictionReport with predictions for all categories
        """
        logger.info("Generating category trend predictions by combining frequency and sentiment")
        
        predictions = []
        
        # Get max frequency for normalization
        all_frequencies = list(trend_detection.category_frequencies.values())
        max_frequency = max(all_frequencies) if all_frequencies else 1
        min_frequency = min(all_frequencies) if all_frequencies else 0
        
        # Sort categories by frequency for ranking
        sorted_categories = sorted(trend_detection.category_frequencies.items(), 
                                  key=lambda x: x[1], reverse=True)
        
        for rank, (category, frequency) in enumerate(sorted_categories, 1):
            # Get sentiment for this category
            sentiment_result = sentiment_report.category_sentiments.get(category)
            if not sentiment_result:
                # Skip categories without sentiment data
                continue
            
            # Calculate scores
            frequency_score = self.calculate_frequency_score(frequency, rank, len(sorted_categories))
            sentiment_impact = self.calculate_sentiment_impact(sentiment_result)
            
            # Check for spike
            has_spike = category in trend_detection.category_spikes
            
            # Determine trend
            trend = self.determine_trend(frequency_score, sentiment_impact)
            
            # Calculate confidence
            confidence = self.calculate_confidence(
                frequency_score, sentiment_impact, 
                sentiment_result.confidence, sentiment_result.total_entries,
                has_spike
            )
            
            # Generate reasoning
            reasoning = self.generate_reasoning(
                category, frequency_score, sentiment_impact,
                sentiment_result.sentiment_label, has_spike
            )
            
            # Prepare supporting factors
            supporting_factors = {
                "raw_frequency": frequency,
                "frequency_score": frequency_score,
                "sentiment_score": sentiment_impact,
                "sentiment_label": sentiment_result.sentiment_label.value,
                "sentiment_confidence": sentiment_result.confidence,
                "has_spike": has_spike,
                "entry_count": sentiment_result.total_entries,
                "dominant_signal": sentiment_result.dominant_signal_type,
                "sentiment_trend": sentiment_result.sentiment_trend
            }
            
            # Create prediction
            prediction = CategoryTrendPrediction(
                category=category,
                trend=trend,
                confidence=confidence,
                frequency_score=frequency_score,
                sentiment_score=sentiment_impact,
                sentiment_label=sentiment_result.sentiment_label,
                frequency_rank=rank,
                reasoning=reasoning,
                supporting_factors=supporting_factors
            )
            
            predictions.append(prediction)
        
        # Sort predictions: RISING first (by confidence), then STABLE, then DECLINING
        trend_order = {MarketTrend.RISING: 0, MarketTrend.STABLE: 1, MarketTrend.DECLINING: 2}
        predictions.sort(key=lambda x: (trend_order[x.trend], -x.confidence))
        
        # Categorize predictions
        rising = [p for p in predictions if p.trend == MarketTrend.RISING]
        stable = [p for p in predictions if p.trend == MarketTrend.STABLE]
        declining = [p for p in predictions if p.trend == MarketTrend.DECLINING]
        
        # Generate summary
        total_categories = len(predictions)
        summary = f"Trend analysis complete: {len(rising)} RISING, {len(stable)} STABLE, {len(declining)} DECLINING out of {total_categories} categories"
        
        # Market outlook
        if len(rising) > len(declining) * 1.5:
            market_outlook = "Bullish - More categories showing upward momentum"
        elif len(declining) > len(rising) * 1.5:
            market_outlook = "Bearish - More categories showing declining interest"
        else:
            market_outlook = "Neutral - Mixed signals across categories"
        
        # Recommendation
        if rising:
            top_rising = rising[0].category
            recommendation = f"Consider focusing on {top_rising} which shows strongest upward momentum"
        else:
            recommendation = "Monitor market conditions for emerging trends"
        
        return TrendPredictionReport(
            timestamp=datetime.datetime.now(),
            predictions=predictions,
            summary=summary,
            market_outlook=market_outlook,
            top_rising_categories=rising[:5],
            top_declining_categories=declining[:5],
            stable_categories=stable[:5],
            recommendation=recommendation
        )
    
    def get_simple_prediction_list(self, prediction_report: TrendPredictionReport) -> List[Dict[str, Any]]:
        """
        Convert prediction report to simple list format.
        
        Returns:
            List of dicts with category, trend, and confidence
        """
        return [
            {
                "category": p.category,
                "trend": p.trend.value,
                "confidence": p.confidence,
                "frequency_score": p.frequency_score,
                "sentiment_score": p.sentiment_score,
                "reasoning": p.reasoning
            }
            for p in prediction_report.predictions
        ]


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
        
        replacements = {
            r'\bai\b': 'AI', r'\bml\b': 'machine learning',
            r'\bev\b': 'electric vehicle', r'\bdefi\b': 'decentralized finance',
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
            'crypto': 'Crypto', 'cryptocurrency': 'Crypto', 'bitcoin': 'Bitcoin',
            'ethereum': 'Ethereum', 'defi': 'DeFi', 'nft': 'NFT', 'web3': 'Web3',
            'energy': 'Energy', 'solar': 'Solar', 'wind': 'Wind', 'gaming': 'Gaming',
            'ev': 'EV', 'electric vehicle': 'EV', 'semiconductor': 'Semiconductors',
            'healthcare': 'Healthcare', 'fintech': 'Fintech', 'cybersecurity': 'Cybersecurity',
            'space': 'Space', 'metaverse': 'Metaverse'
        }
        
        for key, value in category_map.items():
            if key in cleaned:
                return value
        
        return ' '.join(word.capitalize() for word in cleaned.split())


class SentimentAnalyzer:
    """Performs sentiment analysis on trending data per category."""
    
    POSITIVE_KEYWORDS = {
        "default": [
            "surge", "rally", "boom", "growth", "increase", "rising", "record",
            "breakthrough", "launch", "announce", "partnership", "acquisition",
            "profit", "revenue", "beat", "exceed", "adoption", "innovation",
            "leader", "success", "approval", "upgrade", "bullish", "optimistic"
        ],
        "AI": ["breakthrough", "state-of-the-art", "revolutionary", "milestone"],
        "Crypto": ["moon", "institutional inflow", "adoption surge", "new highs"],
        "EV": ["range record", "charging speed", "mass adoption", "milestone"],
        "Semiconductors": ["yield improvement", "efficiency gain", "demand surge"],
        "Healthcare": ["breakthrough", "efficacy", "approval", "life-saving"],
    }
    
    NEGATIVE_KEYWORDS = {
        "default": [
            "drop", "fall", "decline", "crash", "plunge", "loss", "breach",
            "hack", "lawsuit", "investigation", "fine", "penalty", "delay",
            "setback", "failure", "warning", "downgrade", "bearish", "concern"
        ],
        "Crypto": ["crash", "dump", "bear market", "hack", "scam", "regulation"],
        "EV": ["recall", "quality issue", "delay", "demand slowdown"],
        "Semiconductors": ["shortage", "supply constraint", "backlog", "yield issue"],
    }
    
    NEUTRAL_INDICATORS = [
        "announce", "report", "release", "update", "discuss", "analyze",
        "according to", "based on", "expected", "forecast", "guidance"
    ]
    
    def __init__(self, confidence_threshold: float = 0.6):
        self.confidence_threshold = confidence_threshold
        self._historical_sentiment: Dict[str, List[float]] = defaultdict(list)
    
    def analyze_entry_sentiment(self, entry: TrendingEntry) -> Tuple[float, float, Dict[str, Any]]:
        """Analyze sentiment for a single entry."""
        text = f"{entry.title} {entry.content}".lower()
        
        pos_keywords = self.POSITIVE_KEYWORDS.get(entry.category, self.POSITIVE_KEYWORDS["default"])
        neg_keywords = self.NEGATIVE_KEYWORDS.get(entry.category, self.NEGATIVE_KEYWORDS["default"])
        
        pos_count = sum(text.count(kw) for kw in pos_keywords)
        neg_count = sum(text.count(kw) for kw in neg_keywords)
        neutral_count = sum(text.count(ind) for ind in self.NEUTRAL_INDICATORS)
        
        total = pos_count + neg_count
        if total > 0:
            raw_score = (pos_count - neg_count) / total
        else:
            raw_score = 0.0
        
        if neutral_count > total:
            raw_score *= 0.7
        
        word_count = len(text.split())
        keyword_density = total / word_count if word_count > 0 else 0
        confidence = min(0.95, 0.3 + (keyword_density * 2))
        
        return round(raw_score, 3), round(confidence, 3), {}
    
    def analyze_category_sentiment(self, category: str, entries: List[TrendingEntry]) -> SentimentAnalysisResult:
        """Aggregate sentiment analysis for a category."""
        if not entries:
            return self._create_empty_result(category)
        
        sentiments = []
        confidences = []
        pos_count = neg_count = neutral_count = 0
        
        for entry in entries:
            score, confidence, _ = self.analyze_entry_sentiment(entry)
            sentiments.append(score)
            confidences.append(confidence)
            
            if score > 0.2:
                pos_count += 1
            elif score < -0.2:
                neg_count += 1
            else:
                neutral_count += 1
        
        total_weight = sum(confidences)
        weighted_score = sum(s * c for s, c in zip(sentiments, confidences)) / total_weight if total_weight > 0 else 0
        
        if weighted_score > 0.3:
            sentiment_label = SentimentLabel.POSITIVE
        elif weighted_score < -0.3:
            sentiment_label = SentimentLabel.NEGATIVE
        else:
            sentiment_label = SentimentLabel.NEUTRAL
        
        confidence = min(0.95, 0.7 * (1 - np.var(sentiments) if len(sentiments) > 1 else 0))
        
        return SentimentAnalysisResult(
            category=category,
            sentiment_label=sentiment_label,
            sentiment_score=round(weighted_score, 3),
            confidence=round(confidence, 3),
            positive_count=pos_count,
            neutral_count=neutral_count,
            negative_count=neg_count,
            total_entries=len(entries),
            weighted_positive_score=0.0,
            weighted_neutral_score=0.0,
            weighted_negative_score=0.0,
            top_positive_keywords=[],
            top_negative_keywords=[],
            sentiment_trend="stable",
            average_sentiment_score=round(np.mean(sentiments), 3) if sentiments else 0,
            sentiment_variance=round(np.var(sentiments), 3) if len(sentiments) > 1 else 0,
            dominant_signal_type="news"
        )
    
    def _create_empty_result(self, category: str) -> SentimentAnalysisResult:
        return SentimentAnalysisResult(
            category=category, sentiment_label=SentimentLabel.NEUTRAL, sentiment_score=0.0,
            confidence=0.0, positive_count=0, neutral_count=0, negative_count=0,
            total_entries=0, weighted_positive_score=0.0, weighted_neutral_score=0.0,
            weighted_negative_score=0.0, top_positive_keywords=[], top_negative_keywords=[],
            sentiment_trend="stable", average_sentiment_score=0.0, sentiment_variance=0.0,
            dominant_signal_type="none"
        )
    
    def generate_sentiment_report(self, dataset: CleanedTrendingDataset) -> AggregateSentimentReport:
        """Generate sentiment report across categories."""
        entries_by_category = defaultdict(list)
        for entry in dataset.entries:
            entries_by_category[entry.category].append(entry)
        
        category_results = {}
        sentiment_distribution = defaultdict(int)
        
        for category, entries in entries_by_category.items():
            result = self.analyze_category_sentiment(category, entries)
            category_results[category] = result
            sentiment_distribution[result.sentiment_label.value] += 1
        
        all_scores = [r.sentiment_score for r in category_results.values()]
        overall_score = mean(all_scores) if all_scores else 0.0
        
        if overall_score > 0.2:
            overall_label = SentimentLabel.POSITIVE
        elif overall_score < -0.2:
            overall_label = SentimentLabel.NEGATIVE
        else:
            overall_label = SentimentLabel.NEUTRAL
        
        return AggregateSentimentReport(
            timestamp=datetime.datetime.now(),
            total_categories_analyzed=len(category_results),
            categories_with_sentiment=list(category_results.keys()),
            overall_market_sentiment=overall_label,
            overall_sentiment_score=round(overall_score, 3),
            sentiment_distribution=dict(sentiment_distribution),
            category_sentiments=category_results,
            most_positive_categories=[],
            most_negative_categories=[],
            most_neutral_categories=[],
            sentiment_by_signal_type={},
            improving_sentiment_categories=[],
            declining_sentiment_categories=[],
            summary=f"Sentiment analysis complete for {len(category_results)} categories"
        )


class TrendDetector:
    """Detects market trends by analyzing keyword frequencies."""
    
    INDUSTRY_KEYWORDS = {
        "AI": ["ai", "artificial intelligence", "machine learning", "llm", "gpt", "copilot"],
        "Crypto": ["bitcoin", "ethereum", "crypto", "blockchain", "defi", "nft", "web3"],
        "Energy": ["solar", "wind", "nuclear", "renewable", "hydrogen", "battery"],
        "Gaming": ["game", "gaming", "esports", "console", "mobile game", "cloud gaming"],
        "EV": ["ev", "electric vehicle", "tesla", "charging", "battery", "autonomous"],
        "Semiconductors": ["chip", "semiconductor", "processor", "gpu", "cpu", "tsmc"],
        "Healthcare": ["drug", "vaccine", "biotech", "clinical", "hospital", "medtech"],
        "Cloud": ["cloud", "saas", "datacenter", "kubernetes", "serverless"],
        "Cybersecurity": ["security", "cyber", "ransomware", "zero-day", "infosec"]
    }

    def detect_top_trends(self, dataset: CleanedTrendingDataset, top_n: int = 10) -> List[KeywordFrequency]:
        """Extract top keywords by category from cleaned entries."""
        if not dataset.entries:
            return []

        category_counters: Dict[str, Counter] = defaultdict(Counter)
        for entry in dataset.entries:
            text = f"{entry.title} {entry.content}".lower()
            for category, keywords in self.INDUSTRY_KEYWORDS.items():
                for keyword in keywords:
                    count = text.count(keyword)
                    if count > 0:
                        category_counters[category][keyword] += count

        results: List[KeywordFrequency] = []
        for category, counter in category_counters.items():
            total = sum(counter.values())
            for rank, (keyword, freq) in enumerate(counter.most_common(top_n), start=1):
                pct = (freq / total * 100.0) if total else 0.0
                results.append(
                    KeywordFrequency(
                        keyword=keyword,
                        category=category,
                        frequency=freq,
                        percentage_of_total=round(pct, 2),
                        rank_in_category=rank
                    )
                )

        results.sort(key=lambda x: (x.category, x.rank_in_category))
        return results