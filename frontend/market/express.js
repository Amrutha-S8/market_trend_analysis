// server.js - Express.js implementation
const express = require('express');
const cors = require('cors');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());

// Dynamic trend generator
class DynamicTrendGenerator {
    constructor() {
        this.categories = [
            "AI", "Crypto", "Web3", "Cloud", "Cybersecurity",
            "IoT", "Metaverse", "FinTech", "GreenTech", "BioTech",
            "Quantum", "EdgeComputing", "Gaming", "Ecommerce", "SocialMedia"
        ];
    }

    getTimeContext() {
        const hour = new Date().getHours();
        if (hour >= 6 && hour < 12) return "asia_market_open";
        if (hour >= 12 && hour < 16) return "europe_active";
        if (hour >= 16 && hour < 21) return "us_market_open";
        return "off_hours";
    }

    getDayContext() {
        const day = new Date().getDay();
        const patterns = {
            1: { volatility: 1.2, sentiment_shift: 0.05 },  // Monday
            2: { volatility: 1.0, sentiment_shift: 0.02 },  // Tuesday
            3: { volatility: 1.0, sentiment_shift: 0.00 },  // Wednesday
            4: { volatility: 1.1, sentiment_shift: -0.02 }, // Thursday
            5: { volatility: 1.3, sentiment_shift: -0.05 }, // Friday
            6: { volatility: 0.8, sentiment_shift: -0.03 }, // Saturday
            0: { volatility: 0.7, sentiment_shift: 0.03 }    // Sunday
        };
        return patterns[day] || { volatility: 1.0, sentiment_shift: 0.0 };
    }

    calculateFrequency(category) {
        const baseFrequency = {
            "AI": 0.85, "Crypto": 0.75, "Web3": 0.65, "Cloud": 0.70,
            "Cybersecurity": 0.60, "IoT": 0.45, "Metaverse": 0.40, "FinTech": 0.68,
            "GreenTech": 0.55, "BioTech": 0.50, "Quantum": 0.35, "Gaming": 0.62
        }[category] || 0.50;
        
        // Add random variation
        return Math.min(1.0, Math.max(0.1, baseFrequency + (Math.random() - 0.5) * 0.1));
    }

    calculateSentiment(category) {
        // Base sentiment with random variation
        let sentiment = 0.4 + Math.random() * 0.5;
        
        // Add category bias
        const positiveBiases = ["AI", "Cloud", "GreenTech", "Quantum"];
        const negativeBiases = ["Crypto", "Metaverse", "IoT"];
        
        if (positiveBiases.includes(category)) sentiment += 0.1;
        if (negativeBiases.includes(category)) sentiment -= 0.1;
        
        return Math.min(0.95, Math.max(0.15, sentiment));
    }

    determineTrend(frequency, sentiment) {
        if (frequency > 0.65 && sentiment > 0.65) {
            const confidence = Math.min(0.95, (frequency * 0.4 + sentiment * 0.6));
            return { trend: "RISING", confidence: parseFloat(confidence.toFixed(2)) };
        }
        
        if (frequency < 0.35 || sentiment < 0.35) {
            let confidence = 0.55;
            if (frequency < 0.35 && sentiment < 0.35) confidence = 0.75;
            else if (frequency < 0.35) confidence = 0.62;
            else confidence = 0.68;
            return { trend: "DECLINING", confidence: parseFloat(confidence.toFixed(2)) };
        }
        
        if (frequency >= 0.35 && frequency <= 0.65) {
            return { trend: "STABLE", confidence: 0.65 };
        }
        
        return { trend: "STABLE", confidence: 0.55 };
    }

    generateTrends() {
        const trends = [];
        
        for (const category of this.categories) {
            const frequency = this.calculateFrequency(category);
            const sentiment = this.calculateSentiment(category);
            const { trend, confidence } = this.determineTrend(frequency, sentiment);
            
            trends.push({ category, trend, confidence });
        }
        
        // Sort by confidence descending
        trends.sort((a, b) => b.confidence - a.confidence);
        
        return trends;
    }
}

const generator = new DynamicTrendGenerator();

// Routes
app.get('/', (req, res) => {
    res.json({
        service: "FutureScape Cortex",
        endpoints: ["/daily-trends", "/health"],
        timestamp: new Date().toISOString()
    });
});

app.get('/health', (req, res) => {
    res.json({
        status: "healthy",
        timestamp: new Date().toISOString(),
        categories: generator.categories.length
    });
});

app.get('/daily-trends', (req, res) => {
    try {
        const trends = generator.generateTrends();
        console.log(`[${new Date().toISOString()}] Daily trends generated: ${trends.length} categories`);
        res.json(trends);
    } catch (error) {
        res.status(500).json({ error: "Failed to generate trends" });
    }
});

app.get('/daily-trends/:category', (req, res) => {
    const trends = generator.generateTrends();
    const trend = trends.find(t => t.category.toLowerCase() === req.params.category.toLowerCase());
    
    if (trend) {
        res.json(trend);
    } else {
        res.status(404).json({ error: "Category not found" });
    }
});

// Start server
app.listen(PORT, () => {
    console.log("=".repeat(60));
    console.log("FutureScape Cortex API Server");
    console.log("=".repeat(60));
    console.log(`Server running on http://localhost:${PORT}`);
    console.log(`GET /daily-trends - Dynamic trends endpoint`);
    console.log("=".repeat(60));
});