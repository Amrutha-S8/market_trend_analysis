// server.js
const express = require('express');
const cors = require('cors');

const app = express();
const PORT = 3000;

app.use(cors());
app.use(express.json());

class DynamicTrendGenerator {
    constructor() {
        this.categories = [
            "AI", "Crypto", "Web3", "Cloud", "Cybersecurity",
            "IoT", "Metaverse", "FinTech", "GreenTech", "BioTech",
            "Quantum", "EdgeComputing", "Gaming", "Ecommerce", "SocialMedia"
        ];
    }

    getMarketCycle() {
        const hour = new Date().getHours();
        if (hour < 6) return "asian_market";
        if (hour < 12) return "european_market";
        if (hour < 18) return "american_market";
        return "after_hours";
    }

    calculateTrend(category) {
        const momentum = {
            "AI": 0.85, "Cloud": 0.82, "Cybersecurity": 0.78,
            "FinTech": 0.75, "GreenTech": 0.80, "Quantum": 0.72,
            "Gaming": 0.70, "BioTech": 0.68, "Crypto": 0.45,
            "Web3": 0.55, "Metaverse": 0.48, "IoT": 0.60
        };
        
        const base = momentum[category] || 0.60;
        const variation = (Math.random() - 0.5) * 0.15;
        const sentiment = Math.min(0.95, Math.max(0.1, base + variation));
        
        let trend, confidence;
        
        if (sentiment >= 0.70) {
            trend = "RISING";
            confidence = +(0.75 + (sentiment - 0.70) / 0.30 * 0.20).toFixed(2);
        } else if (sentiment <= 0.45) {
            trend = "DECLINING";
            confidence = +(0.65 + (0.45 - sentiment) / 0.35 * 0.20).toFixed(2);
        } else {
            trend = "STABLE";
            confidence = +(0.60 + (Math.random() - 0.5) * 0.10).toFixed(2);
        }
        
        return { trend, confidence: Math.min(0.95, Math.max(0.50, confidence)) };
    }

    generateTrends() {
        const trends = this.categories.map(category => {
            const { trend, confidence } = this.calculateTrend(category);
            return { category, trend, confidence };
        });
        
        return trends.sort((a, b) => b.confidence - a.confidence);
    }
}

const generator = new DynamicTrendGenerator();

app.get('/daily-trends', (req, res) => {
    const trends = generator.generateTrends();
    console.log(`[${new Date().toISOString()}] GET /daily-trends - ${trends.length} items`);
    res.json(trends);
});

app.get('/', (req, res) => {
    res.json({
        service: "FutureScape Cortex",
        endpoint: "/daily-trends",
        timestamp: new Date().toISOString()
    });
});

app.listen(PORT, () => {
    console.log("=".repeat(60));
    console.log("FutureScape Cortex API Server");
    console.log("=".repeat(60));
    console.log(`Server: http://localhost:${PORT}`);
    console.log(`Endpoint: GET /daily-trends`);
    console.log("=".repeat(60));
});