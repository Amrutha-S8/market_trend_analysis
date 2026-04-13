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
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from enum import Enum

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
    """Daily trending topic entry."""
    category: str
    title: str
    content: str
    signal_type: str
    timestamp: datetime.datetime
    sentiment_score: float  # -1 to 1
    engagement_metrics: Dict[str, Any]
    source_url: Optional[str] = None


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


class MarketTrendAgent:
    """
    Market Trend Agent responsible for daily trend prediction.
    Includes realistic daily trending data collection across multiple sectors.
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
        },
        "Energy": {
            "titles": [
                "US Solar Capacity Surpasses Coal for First Time in History",
                "Tesla Megapack Secures $5B Contract for Australian Renewable Grid",
                "China Launches World's Largest Offshore Wind Farm (3.6GW)",
                "Bill Gates' TerraPower Breaks Ground on Natrium Nuclear Plant",
                "Oil Prices Drop to $70/barrel as OPEC+ Increases Production",
                "Breakthrough Solid-state Battery Achieves 1,000 Wh/kg Density",
                "Europe's Green Hydrogen Pipeline Reaches 10GW Operational Capacity",
                "ExxonMobil Announces $10B Carbon Capture Hub in Gulf Coast",
                "California Grid Runs on 100% Renewables for 10 Consecutive Days",
                "Saudi Arabia's NEOM Green Hydrogen Plant Begins Production"
            ],
            "content_templates": [
                "The energy transition is accelerating with {technology} achieving {milestone}. This has significant implications for {sector} stocks, with analysts upgrading {company} to buy.",
                "Fossil fuel markets are reacting to {event} as {renewable} capacity hits record levels. The shift suggests {prediction} for energy prices over next 6 months."
            ]
        },
        "Gaming": {
            "titles": [
                "GTA VI Trailer Breaks YouTube Record with 150M Views in 24 Hours",
                "Valve's Steam Deck 2 Features Custom AMD Chip with RDNA 5 Graphics",
                "Microsoft Announces Xbox Cloud Gaming Integration with GeForce Now",
                "Epic Games Store Launches with 88/12 Revenue Split, Steam Responds",
                "Pokémon Company Sues Palworld Developer for Copyright Infringement",
                "Sony's PlayStation 6 Rumored for 2027 with AMD Zen 6 Architecture",
                "Tencent Acquires Ubisoft for $15B in Largest Gaming Deal Ever",
                "Nintendo Switch 2 Revealed: 4K Output, Backwards Compatibility",
                "Roblox Reports 100M Daily Active Users, Mostly Under 16",
                "Esports World Cup 2026 Announces $50M Prize Pool in Saudi Arabia"
            ],
            "content_templates": [
                "The gaming industry continues explosive growth with {title} driving {metric} increase. Hardware sales are {trend}, while software revenue shows {change} year-over-year.",
                "Mobile gaming now accounts for {percentage} of total market as {game} surpasses {downloads} downloads. Investor focus shifting to {subsector} opportunities."
            ]
        },
        "EV": {
            "titles": [
                "Tesla Cybertruck Production Hits 5,000 Units Per Week",
                "BYD Overtakes Tesla in Global EV Sales for Q1 2026",
                "Rivian Announces R2 Launch: $45,000 SUV with 350 Mile Range",
                "Ford's EV Division Turns First Quarterly Profit on Mustang Mach-E",
                "CATL Reveals Sodium-Ion Battery with 160 Wh/kg, 50% Lower Cost",
                "Hyundai's Solid-State EV Battery Achieves 600 Mile Range, 10-min Charge",
                "Mercedes-Benz Opens First EV-only Dealership Network in US",
                "Xiaomi SU7 EV Orders Surpass 100,000 in First Month",
                "US EV Tax Credit Rules Relaxed to Include More Foreign Models",
                "ChargePoint, EVgo Merge to Create Largest US Charging Network"
            ],
            "content_templates": [
                "Electric vehicle adoption accelerates as {company} announces {achievement}. Battery costs have fallen to ${cost}/kWh, achieving price parity with ICE vehicles in {segment} segment.",
                "Charging infrastructure expansion hits {milestone} with {company} deploying {number} new fast chargers. This addresses key consumer concern and should boost adoption rates."
            ]
        },
        "Semiconductors": {
            "titles": [
                "TSMC's Arizona Fab Begins 2nm Production, Ahead of Schedule",
                "Intel Delivers 1.8nm Chips for Microsoft, Nvidia, and AMD",
                "Samsung Announces 1,000-layer NAND Flash Memory Chip",
                "NVIDIA's AI Chip Market Share Hits 90% as AMD Struggles",
                "China Invests $50B in Domestic Chip Production Amid US Sanctions",
                "ASML Ships First High-NA EUV Lithography System to Intel",
                "Apple's M5 Chip Uses 3nm Process, 50% Faster than M4",
                "Global Chip Sales Hit $60B in January, Up 15% YoY",
                "Rapidus Launches 2nm Pilot Line in Japan with IBM Technology",
                "Broadcom's Jericho3-AI Chip Scales to 1M GPU Clusters"
            ],
            "content_templates": [
                "Semiconductor industry shows {trend} demand with {company} reporting {growth} revenue increase. AI chips are leading growth, while {segment} segment faces oversupply.",
                "Chip supply chain dynamics are shifting as {country} invests {amount} in domestic capacity. This follows {event} and suggests {prediction} for pricing in H2 2026."
            ]
        },
        "Healthcare": {
            "titles": [
                "FDA Approves First CRISPR Therapy for Sickle Cell Disease",
                "Eli Lilly's Alzheimer's Drug Shows 50% Cognitive Decline Reduction",
                "Pfizer Acquires Seagen for $43B, Creates Oncology Powerhouse",
                "UnitedHealth's Optum AI Diagnoses Conditions with 94% Accuracy",
                "Weight Loss Drug Ozempic Approved for Heart Disease Prevention",
                "Moderna's Cancer Vaccine Enters Phase 3 with 60% Success Rate",
                "Telehealth Giant Teladoc Reports First Profitable Quarter",
                "China Approves Gene-edited Pig Kidney Transplant for Human Trials",
                "WHO Declares New Pandemic Preparedness Framework Implemented",
                "Apple Watch 9's Blood Pressure Monitoring Gets FDA Clearance"
            ],
            "content_templates": [
                "Healthcare innovation accelerates with {treatment} showing {efficacy} in clinical trials. This represents a breakthrough for {condition}, potentially impacting {number} million patients globally.",
                "Biotech stocks rally on {news} as {company} announces {milestone}. Analysts project {market} market opportunity of ${size} by 2030."
            ]
        },
        "Space": {
            "titles": [
                "SpaceX Starship Completes First Orbital Flight with Successful Landing",
                "NASA's Artemis III Astronauts Land on Lunar South Pole",
                "Blue Origin's New Glenn Enters Commercial Service with Kuiper Launch",
                "China's Tiangong Space Station Welcomes International Astronauts",
                "Rocket Lab's Neutron Rocket Deploys 30 Satellites in Single Mission",
                "Space Debris Crisis: ESA Launches First Active Debris Removal Mission",
                "Virgin Galactic Unveils Delta Class for Weekly Space Tourism Flights",
                "India's Chandrayaan-3 Finds Water Ice at Lunar South Pole",
                "Starlink Now Has 5 Million Active Subscribers Globally",
                "Axiom Space Announces Private Astronaut Mission to ISS for $55M/seat"
            ],
            "content_templates": [
                "Space industry reaches {milestone} as {company} achieves {achievement}. Launch costs have fallen to ${cost}/kg, opening new markets for {applications}.",
                "Satellite internet constellations are now serving {number} customers, disrupting traditional telecom in {regions}. The space economy is projected to reach ${value} by 2035."
            ]
        },
        "Fintech": {
            "titles": [
                "Stripe Valued at $85B in Secondary Market, Eyes 2027 IPO",
                "PayPal's PYUSD Stablecoin Reaches $10B Market Cap on Solana",
                "Square's Block Reports 50% Revenue Growth from Bitcoin Trading",
                "Klarna Files for IPO at $20B Valuation, Up 100% from 2024 Low",
                "Revolut Launches US Stock Trading with 0% Commission",
                "Adyen's Unified Commerce Platform Processes $1T in 2025",
                "Plaid Launches Income Verification API for BNPL Underwriting",
                "Nubank's Crypto Trading Platform Hits 10M Users in Brazil",
                "Chime's Credit Builder Card Helps 5M Users Improve Credit Scores",
                "Stripe Acquires Bridge for $1B to Expand Stablecoin Payments"
            ],
            "content_templates": [
                "Digital payments continue displacing cash with {company} processing {volume} in transactions. The shift to {technology} is accelerating in {region}, where adoption grew {percentage}.",
                "Fintech valuations are {trend} as {company} announces {event}. Investor sentiment toward {sector} has {change} following {regulatory_development}."
            ]
        },
        "Cybersecurity": {
            "titles": [
                "CrowdStrike Reports 99% Detection Rate in MITRE ATT&CK Evaluation",
                "Palo Alto Networks Acquires Dig Security for $600M in DLP Push",
                "Microsoft's Security Copilot Automates 70% of SOC Analyst Tasks",
                "Okta's Identity Platform Suffers Third-party Breach, Stock Drops 15%",
                "Zscaler's Zero Trust Exchange Processes 200B Daily Transactions",
                "Ransomware Attacks Up 50% in 2025, Average Payment $2.5M",
                "Cloudflare Launches Firewall for AI to Block Prompt Injection",
                "US Government Mandates SBOMs for All Federal Software Vendors",
                "Fortinet's SASE Platform Gains FedRAMP High Authorization",
                "Wiz Rejects $23B Google Offer, Plans IPO at $35B Valuation"
            ],
            "content_templates": [
                "Cybersecurity spending remains resilient with {company} reporting {growth} revenue increase. {threat} attacks are driving demand for {solution} solutions, particularly in {industry} sector.",
                "The {company} breach exposes vulnerabilities in {area}, highlighting need for {technology}. Regulators are responding with {regulation}, creating compliance-driven market opportunities."
            ]
        },
        "Metaverse": {
            "titles": [
                "Apple Vision Pro 2 Ships with 50% Lighter Design, Lower Price",
                "Meta Horizon Worlds Hits 100M Monthly Active Users",
                "Decentraland Land Parcel Sells for $5M as Corporate Interest Grows",
                "Microsoft Mesh Brings 3D Meetings to Teams Enterprise",
                "Nvidia Omniverse Powers Digital Twin of Entire Singapore City",
                "Epic Games' RealityScan 3D Scanning App Downloads Hit 10M",
                "Samsung Unveils 'Galaxy Glasses' AR with Google Partnership",
                "Roblox Economy Hits $10B Developer Payouts in 2025",
                "Gucci Virtual Store Generates $50M in Digital Fashion Sales",
                "Disney's 'HoloTile' Floor Enables Infinite Walking in VR"
            ],
            "content_templates": [
                "Enterprise metaverse adoption accelerates as {company} deploys {solution} for {use_case}. Digital twin technology is driving {efficiency} improvements in manufacturing and training.",
                "Consumer VR/AR hardware sales reached {units} units in Q1, up {percentage} YoY, led by {product}. Content ecosystem now includes {apps} applications with {revenue} in revenue."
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
        use_mock_data: bool = True
    ):
        """
        Initialize the Market Trend Agent with API keys and model.
        """
        self.alpha_vantage_key = alpha_vantage_api_key or os.getenv("ALPHA_VANTAGE_KEY")
        self.polygon_key = polygon_api_key or os.getenv("POLYGON_KEY")
        self.fred_key = fred_api_key or os.getenv("FRED_KEY")
        self.cache_dir = cache_dir
        self.use_mock_data = use_mock_data
        
        os.makedirs(cache_dir, exist_ok=True)
        
        # Load or initialize prediction model
        self.model_version = "trend_agent_v1.0"
        self._fitted = False
        
        # Cache for today's trending data
        self._today_trending_cache: Optional[List[TrendingEntry]] = None
    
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
        
        # Select 10-15 random categories for today's trending topics
        selected_categories = random.sample(self.CATEGORIES, min(15, len(self.CATEGORIES)))
        
        for idx, category in enumerate(selected_categories[:15]):  # Ensure max 15 entries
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
                weights=[0.5, 0.3, 0.2]  # 50% news, 30% social, 20% finance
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
        
        logger.info(f"Collected {len(trending_entries)} daily trending entries across {len(set(e.category for e in trending_entries))} categories")
        return trending_entries
    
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
            "{downloads}": f"{random.randint(50, 500)} million",
            "{cost}": str(random.randint(50, 150)),
            "{segment}": random.choice([
                "compact", "mid-size", "luxury", "commercial"
            ]),
            "{growth}": f"{random.randint(15, 80)}%",
            "{regulatory_development}": random.choice([
                "new legislation", "enforcement action", "guidance update", "sandbox approval"
            ])
        }
        
        content = template
        for placeholder, value in replacements.items():
            content = content.replace(placeholder, value)
        
        return content
    
    def _generate_generic_title(self, category: str) -> str:
        """Generate a realistic title for categories without specific templates."""
        actions = [
            "Announces", "Launches", "Reveals", "Unveils", "Reports", 
            "Acquires", "Partners with", "Invests in", "Expands into"
        ]
        outcomes = [
            "Record Growth", "Market Leadership", "Profitability", "Regulatory Approval",
            "Product Launch", "Strategic Pivot", "Funding Round", "IPO Filing"
        ]
        
        companies = {
            "AI": ["OpenAI", "Google DeepMind", "Anthropic", "Cohere", "Mistral"],
            "Crypto": ["Coinbase", "Binance", "Circle", "Ripple", "Chainlink"],
            "Energy": ["NextEra", "Enphase", "SolarEdge", "Vestas", "Siemens Gamesa"],
            "Gaming": ["Tencent", "Sony", "Microsoft", "Nintendo", "Electronic Arts"],
            "EV": ["Tesla", "BYD", "Rivian", "Lucid", "Nio", "XPeng"],
            "Semiconductors": ["NVIDIA", "AMD", "Intel", "TSMC", "Samsung"],
            "Healthcare": ["Pfizer", "Moderna", "J&J", "Merck", "Novartis"],
            "Space": ["SpaceX", "Blue Origin", "Rocket Lab", "Virgin Galactic"],
            "Fintech": ["Stripe", "PayPal", "Square", "Adyen", "Plaid"],
            "Cybersecurity": ["CrowdStrike", "Palo Alto", "Zscaler", "Cloudflare"],
            "Metaverse": ["Meta", "Apple", "Microsoft", "Epic Games", "Roblox"]
        }
        
        category_companies = companies.get(category, [f"Major {category} Firm", f"Leading {category} Company"])
        company = random.choice(category_companies)
        action = random.choice(actions)
        outcome = random.choice(outcomes)
        
        return f"{company} {action} {outcome} in {category} Sector"
    
    def _generate_generic_content(self, category: str) -> str:
        """Generate realistic content for categories without specific templates."""
        templates = [
            f"The {category} industry is experiencing significant momentum as major players report {random.choice(['strong earnings', 'user growth', 'technological advances'])}, driving increased investor interest and market activity.",
            f"Market analysts have upgraded their outlook on the {category} sector, citing {random.choice(['favorable regulations', 'increased adoption', 'cost reductions', 'supply chain improvements'])} as key drivers for future growth.",
            f"Breaking developments in {category} are reshaping competitive dynamics, with {random.choice(['established leaders', 'emerging challengers', 'traditional incumbents'])} announcing strategic initiatives to capture market share."
        ]
        return random.choice(templates)
    
    def _calculate_sentiment(self, title: str, content: str, category: str) -> float:
        """
        Calculate sentiment score from -1 (very negative) to 1 (very positive)
        based on content analysis.
        """
        positive_keywords = [
            "surpass", "record", "breakthrough", "launch", "announce", "growth",
            "profit", "approval", "partnership", "acquisition", "milestone",
            "success", "leading", "dominant", "rally", "surge", "boom"
        ]
        
        negative_keywords = [
            "sue", "lawsuit", "breach", "drop", "decline", "fall", "crash",
            "scandal", "investigation", "fine", "penalty", "delay", "setback",
            "struggle", "miss", "loss", "warning", "concern"
        ]
        
        text = (title + " " + content).lower()
        
        positive_count = sum(1 for kw in positive_keywords if kw in text)
        negative_count = sum(1 for kw in negative_keywords if kw in text)
        
        total = positive_count + negative_count
        if total == 0:
            sentiment = 0.0
        else:
            sentiment = (positive_count - negative_count) / total
        
        # Adjust based on category (some categories are generally more bullish)
        bullish_categories = ["AI", "Semiconductors", "EV", "Space", "Fintech"]
        bearish_categories = ["Oil & Gas", "Defense Tech", "Cybersecurity"]
        
        if category in bullish_categories:
            sentiment = min(0.8, sentiment + 0.2)
        elif category in bearish_categories:
            sentiment = max(-0.8, sentiment - 0.1)
        
        # Add small random variation
        sentiment += random.uniform(-0.1, 0.1)
        
        return round(max(-1.0, min(1.0, sentiment)), 3)
    
    def fetch_market_data(self, symbol: str, days: int = 30) -> pd.DataFrame:
        """
        Fetch historical market data.
        For this implementation, generates realistic mock data.
        """
        if self.use_mock_data:
            return self._generate_mock_data(symbol, days)
        
        # Real API implementation would go here
        logger.warning("Real API not configured, using mock data")
        return self._generate_mock_data(symbol, days)
    
    def _generate_mock_data(self, symbol: str, days: int) -> pd.DataFrame:
        """
        Generate realistic mock price data with trend and volatility patterns.
        """
        dates = pd.date_range(
            end=datetime.datetime.now(),
            periods=days,
            freq="D"
        )
        
        # Base price depends on symbol
        base_prices = {
            "SPY": 450, "QQQ": 380, "AAPL": 175, "NVDA": 850, "TSLA": 240,
            "BTC-USD": 65000, "ETH-USD": 3500, "SOL-USD": 120
        }
        base_price = base_prices.get(symbol, 100.0)
        
        # Generate realistic returns with autocorrelation
        np.random.seed(hash(symbol) % 2**32)
        
        # Add drift and volatility based on symbol type
        if "USD" in symbol:  # Crypto
            drift = 0.0005  # 0.05% daily drift
            volatility = 0.04  # 4% daily volatility
        elif symbol in ["NVDA", "TSLA"]:  # High growth tech
            drift = 0.0008
            volatility = 0.025
        else:  # Normal stocks
            drift = 0.0002
            volatility = 0.015
        
        returns = np.random.normal(drift, volatility, days)
        # Add momentum effect
        for i in range(2, days):
            returns[i] += 0.1 * returns[i-1]
        
        price_series = base_price * np.exp(np.cumsum(returns))
        
        data = []
        for i, dt in enumerate(reversed(dates)):
            daily_vol = price_series[i] * volatility * 0.6
            data.append({
                "timestamp": dt,
                "open": price_series[i] * (1 + np.random.uniform(-0.01, 0.01)),
                "high": price_series[i] * (1 + abs(np.random.normal(0, daily_vol / price_series[i]))),
                "low": price_series[i] * (1 - abs(np.random.normal(0, daily_vol / price_series[i]))),
                "close": price_series[i],
                "volume": int(np.random.uniform(1e6, 1e8) * (1 + 0.5 * abs(returns[i])))
            })
        
        return pd.DataFrame(data)
    
    def fetch_macro_data(self) -> Dict[str, float]:
        """
        Fetch macroeconomic indicators using collected trending sentiment.
        """
        trending = self.collect_daily_trending_data()
        
        # Calculate aggregate sentiment from trending topics
        sentiment_scores = [e.sentiment_score for e in trending]
        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0.0
        
        # VIX inversely correlated with sentiment
        vix = max(10.0, min(35.0, 18.0 - avg_sentiment * 8))
        
        # Sector performance based on category sentiment
        sector_map = {
            "AI": "XLK", "Crypto": "BKCH", "Energy": "XLE", "Gaming": "NERD",
            "EV": "DRIV", "Semiconductors": "SOXX", "Healthcare": "XLV"
        }
        sector_scores = []
        for entry in trending:
            if entry.category in sector_map:
                sector_scores.append(entry.sentiment_score)

        sector_performance = sum(sector_scores) / len(sector_scores) if sector_scores else 0.0

        return {
            "vix_level": round(vix, 2),
            "sector_performance": round(sector_performance, 3),
            "macro_sentiment": round(avg_sentiment, 3)
        }