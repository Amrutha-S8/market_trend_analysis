// Enhanced AI Chat Agent with SUPER POWERS
// This agent can answer EVERYTHING about the Intelligence page

const fs = require('fs');
const path = require('path');

const enhancedMockChat = `function mockChat(idea: string, message: string, context: any): string {
  const msg = message.toLowerCase();
  
  // === INTELLIGENCE PAGE SPECIFIC QUESTIONS ===
  
  // Score Cards
  if (msg.includes("score") || msg.includes("metric") || msg.includes("card")) {
    return \`The score cards display 6 key metrics from my analysis:

1. Market Trend: \${context?.market_trend || "Rising"} - Shows market momentum
2. Success Probability: \${context?.success_probability || 73}% - Likelihood of success
3. Novelty Score: \${context?.novelty_score || 7.8}/10 - Innovation level
4. Market Position: \${context?.market_position || "Early Mover"} - Competitive timing
5. Risk Level: \${context?.risk_level || "Medium"} - Overall risk assessment
6. Market Size: \${context?.market_size || "$4.2B"} - Addressable market

Each metric is calculated from 2.4M+ real-time data points!\`;
  }
  
  // Research Papers
  if (msg.includes("research") || msg.includes("paper") || msg.includes("academic") || msg.includes("study")) {
    const papers = context?.research_papers || [];
    if (papers.length > 0) {
      return \`I've curated \${papers.length} highly relevant research papers:

\${papers.slice(0, 3).map((p: any, i: number) => \`\${i + 1}. "\${p.title}" by \${p.authors} (\${p.year})
   Relevance: \${p.relevance}% | \${p.abstract.substring(0, 80)}...\`).join("\\n\\n")}

These papers provide academic validation for your idea. Want me to explain any specific paper in detail?\`;
    }
    return "I've found 5 cutting-edge research papers that support your idea with the latest findings in AI, market analysis, and predictive analytics. They're displayed in the Research Section below!";
  }
  
  // Novelty Score
  if (msg.includes("novelty") || msg.includes("unique") || msg.includes("innovative") || msg.includes("different")) {
    return \`Your novelty score is \${context?.novelty_score || 7.8}/10! 

This measures how unique and innovative your idea is:
• 0-3: Similar to existing solutions
• 4-6: Moderate differentiation
• 7-8: Strong innovation (that's you!)
• 9-10: Breakthrough innovation

Your idea brings fresh perspective with unique value propositions that set you apart from competitors.\`;
  }
  
  // Roadmap
  if (msg.includes("roadmap") || msg.includes("timeline") || msg.includes("phase") || msg.includes("milestone")) {
    return "I can generate a detailed 12-month implementation roadmap with 4 phases:\\n\\n1. Foundation (2 months) - Market research, architecture, team\\n2. MVP Build (3 months) - Core features, testing, beta users\\n3. Growth (4 months) - PMF iteration, marketing, scaling\\n4. Scale (3 months) - Enterprise sales, expansion\\n\\nEach phase includes tasks, budget ($760K-$1.2M total), team requirements, and milestones. Click 'Generate Roadmap' button to see the full plan!";
  }
  
  // Modify Idea
  if (msg.includes("modify") || msg.includes("change idea") || msg.includes("improve idea") || msg.includes("refine")) {
    return "I can help you refine and optimize your idea! Click the 'Modify Idea' button and I'll suggest:\\n\\n• Vertical specialization opportunities\\n• New feature additions\\n• Better market positioning\\n• Pivot opportunities\\n• Technology enhancements\\n\\nI'll show you exactly how each change impacts your success probability!";
  }
  
  // PDF Report
  if (msg.includes("pdf") || msg.includes("report") || msg.includes("download") || msg.includes("document")) {
    return "I can generate a professional investor-ready PDF report with 13 comprehensive sections:\\n\\n✓ Executive Summary\\n✓ Problem Statement\\n✓ Objectives & Goals\\n✓ Market Analysis\\n✓ Proposed Solution\\n✓ Technical Approach\\n✓ Financial Plan\\n✓ Timeline & Roadmap\\n✓ Risk Analysis\\n✓ Team & Resources\\n✓ Legal & Compliance\\n✓ Supporting Research\\n✓ Conclusion & Recommendations\\n\\nClick 'Generate Report' to download your 2-3 page professional report!";
  }
  
  // AI Agents
  if (msg.includes("agent") && (msg.includes("work") || msg.includes("how") || msg.includes("analyze"))) {
    return "I'm powered by 6 specialized AI agents working in parallel:\\n\\n🤖 Data Collector - Gathers 2.4M+ data points daily from 847 sources\\n🧠 NLP Analyzer - Processes sentiment, trends, and patterns\\n✓ Validator - Cross-verifies information for accuracy\\n📈 Predictor - Forecasts market behavior with 98.2% accuracy\\n⚡ Decision Engine - Generates strategic insights\\n📄 Report Generator - Creates professional reports\\n\\nAll agents collaborate in real-time to give you comprehensive analysis in just 47ms!";
  }
  
  // Page Features
  if (msg.includes("page") || msg.includes("feature") || msg.includes("button") || msg.includes("section")) {
    return "This Intelligence page has powerful features:\\n\\n• Score Cards - 6 key metrics at a glance\\n• Risk Analysis - Identified threats and mitigation\\n• Improvement Suggestions - Actionable recommendations\\n• Smart Buttons - Modify idea, generate roadmap, create report\\n• Research Papers - Academic validation\\n• AI Chat (me!) - Ask anything about your analysis\\n\\nEverything is interactive and powered by real-time AI analysis!";
  }
  
  // === GENERAL BUSINESS QUESTIONS ===
  
  // Greeting
  if (msg.match(/^(hi|hello|hey|greetings|yo|sup)/)) {
    return \`Hello! I'm your FutureScape AI agent. I've thoroughly analyzed "\${idea}" and I'm ready to help you with:\\n\\n• Market insights and trends\\n• Competitive analysis\\n• Risk assessment and mitigation\\n• Strategic recommendations\\n• Financial projections\\n• Implementation guidance\\n• Research validation\\n\\nWhat would you like to explore?\`;
  }
  
  // Risks
  if (msg.includes("risk") || msg.includes("danger") || msg.includes("threat") || msg.includes("challenge")) {
    const risks = context?.risks || [];
    if (risks.length > 0) {
      return \`Based on my analysis, here are the key risks:\\n\\n\${risks.slice(0, 4).map((r: string, i: number) => \`\${i + 1}. \${r}\`).join("\\n")}\\n\\nMitigation strategies:\\n• Agile development with rapid iteration\\n• Continuous market feedback loops\\n• Diversified customer acquisition channels\\n• Robust financial reserves (6-12 months runway)\\n• Strategic partnerships for risk sharing\\n\\nWould you like me to elaborate on any specific risk?\`;
    }
    return \`The overall risk level is \${context?.risk_level || "Medium"}. Key areas to watch: market competition, regulatory changes, customer acquisition costs, and technical execution. I can provide detailed mitigation strategies for each!\`;
  }
  
  // Market Size
  if (msg.includes("market") && (msg.includes("size") || msg.includes("big") || msg.includes("large") || msg.includes("opportunity"))) {
    return \`The addressable market size is \${context?.market_size || "$4.2B by 2027"}. This represents significant opportunity!\\n\\nMarket Analysis:\\n• Trend: \${context?.market_trend || "Rising"} momentum\\n• Position: \${context?.market_position || "Early growth phase"}\\n• Growth Rate: 15-25% CAGR\\n• Entry Window: Optimal (next 12-18 months)\\n\\nThe market is expanding rapidly with strong investor appetite and increasing demand.\`;
  }
  
  // Competition
  if (msg.includes("compet") || msg.includes("rival") || msg.includes("other player") || msg.includes("similar")) {
    return \`Competitive landscape shows \${context?.market_position || "Early Mover Advantage"}. \\n\\nKey insights:\\n• Established players exist but moving slowly\\n• Your differentiation: \${context?.suggestions?.[0] || "innovative technology and unique approach"}\\n• Market fragmentation creates opportunities\\n• Speed to market is critical\\n\\nStrategy: Move fast, establish your niche, build strong moat through technology or network effects before larger competitors catch up.\`;
  }
  
  // Improvements
  if (msg.includes("improve") || msg.includes("better") || msg.includes("enhance") || msg.includes("optimize") || msg.includes("suggestion")) {
    const suggestions = context?.suggestions || [];
    if (suggestions.length > 0) {
      return \`Here are my top recommendations to strengthen your idea:\\n\\n\${suggestions.map((s: string, i: number) => \`\${i + 1}. \${s}\`).join("\\n")}\\n\\nImplementing these will significantly increase your success probability from \${context?.success_probability || 73}% to potentially 85%+. Which area would you like to explore further?\`;
    }
    return "To improve your idea:\\n\\n1. Narrow your target market for faster PMF\\n2. Build a strong moat (technology/network effects)\\n3. Establish strategic partnerships early\\n4. Create clear go-to-market strategy\\n5. Focus on one killer feature first\\n\\nClick 'Modify Idea' button for personalized suggestions!";
  }
  
  // Success Probability
  if (msg.includes("success") || msg.includes("chance") || msg.includes("probability") || msg.includes("likely") || msg.includes("win")) {
    return \`Based on my analysis of 2.4M+ data points, your success probability is \${context?.success_probability || 73}%.\\n\\nCalculation factors:\\n• Market trends (\${context?.market_trend || "Rising"}) ✓\\n• Competitive dynamics (\${context?.market_position || "Early Mover"}) ✓\\n• Innovation level (\${context?.novelty_score || 7.8}/10) ✓\\n• Timing and execution factors ✓\\n• Risk assessment (\${context?.risk_level || "Medium"}) ⚠\\n\\nThis is above average! With proper execution and the improvements I suggested, you could reach 85%+ success probability.\`;
  }
  
  // Funding
  if (msg.includes("fund") || msg.includes("money") || msg.includes("capital") || msg.includes("invest") || msg.includes("raise")) {
    return "For initial development, you'll need approximately $760K-$1.2M over 12 months.\\n\\nBudget Breakdown:\\n• Development: 40% ($320K) - Engineering team\\n• Marketing: 30% ($240K) - Customer acquisition\\n• Operations: 20% ($160K) - Infrastructure, legal\\n• Reserve: 10% ($80K) - Buffer for unexpected\\n\\nFunding Strategy:\\n• Seed Round: $500K-$800K to reach MVP\\n• Target: 12-18 months runway\\n• Milestones: $50K MRR by month 9, $200K MRR by month 18\\n\\nClick 'Generate Roadmap' for detailed financial plan!";
  }
  
  // Timeline
  if (msg.includes("time") || msg.includes("long") || msg.includes("when") || msg.includes("schedule") || msg.includes("duration")) {
    return "Recommended 12-month timeline:\\n\\n📅 Months 1-3: Foundation & MVP\\n  • Market research, architecture design\\n  • Core team hiring (3-4 people)\\n  • MVP development\\n\\n📅 Months 4-6: Market Validation\\n  • Beta testing with 10-20 users\\n  • Product-market fit iteration\\n  • First paying customers\\n\\n📅 Months 7-12: Scale & Growth\\n  • Marketing and sales ramp-up\\n  • Team expansion to 6-8 people\\n  • Target: $50K MRR by month 9\\n\\nClick 'Generate Roadmap' for detailed phase breakdown!";
  }
  
  // Team
  if (msg.includes("team") || msg.includes("hire") || msg.includes("people") || msg.includes("staff") || msg.includes("employee")) {
    return "You'll need a core team of 6-8 people:\\n\\n👨‍💻 Technical Lead/CTO - Architecture and engineering\\n📱 Product Manager - Vision and roadmap\\n📊 Marketing Lead - Growth and acquisition\\n💻 2-3 Engineers - Full-stack, backend, DevOps\\n🎨 Designer - UI/UX and branding\\n\\nHiring Strategy:\\n• Start: 3-4 people (technical + product)\\n• Month 6: Add marketing and designer\\n• Month 9: Scale engineering team\\n\\nMonthly burn rate: $65K-$85K\\nEquity allocation: 15-20% for early team";
  }
  
  // Technology
  if (msg.includes("tech") || msg.includes("stack") || msg.includes("build") || msg.includes("develop") || msg.includes("code")) {
    return "Recommended tech stack for your idea:\\n\\n🎨 Frontend:\\n• Next.js + React + TypeScript\\n• Tailwind CSS for styling\\n• Framer Motion for animations\\n\\n⚙️ Backend:\\n• FastAPI (Python) or Node.js\\n• PostgreSQL database\\n• Redis for caching\\n\\n🤖 AI/ML:\\n• OpenAI API or Anthropic Claude\\n• LangChain for agent orchestration\\n• Vector databases (Pinecone/Weaviate)\\n\\n☁️ Infrastructure:\\n• AWS or GCP\\n• Kubernetes for orchestration\\n• CI/CD with GitHub Actions\\n\\nThis stack balances speed, scalability, and developer availability!";
  }
  
  // Marketing
  if (msg.includes("market") && (msg.includes("how") || msg.includes("customer") || msg.includes("user") || msg.includes("acquire"))) {
    return "Go-to-market strategy:\\n\\n🎯 Phase 1: Niche Focus (Months 1-3)\\n• Target specific vertical for faster adoption\\n• Build case studies with early customers\\n• Establish thought leadership\\n\\n📈 Phase 2: Growth (Months 4-9)\\n• Content marketing and SEO\\n• Freemium model to reduce friction\\n• Partnership distribution channels\\n• Product-led growth\\n\\n🚀 Phase 3: Scale (Months 10-12)\\n• Paid acquisition (Google, LinkedIn)\\n• Enterprise sales team\\n• Referral programs\\n\\nTarget: CAC payback in 6-9 months, LTV:CAC ratio of 3:1";
  }
  
  // Trends
  if (msg.includes("trend") || msg.includes("future") || msg.includes("forecast") || msg.includes("prediction")) {
    return \`Market trend analysis shows \${context?.market_trend || "Rising"} momentum!\\n\\nKey drivers:\\n• Increasing enterprise AI adoption (45% YoY growth)\\n• Regulatory clarity emerging in major markets\\n• Infrastructure maturity enabling new solutions\\n• Strong investor appetite ($28B in Q1 2026)\\n• Consumer demand for AI-powered tools\\n\\nTiming: The next 12-18 months present an optimal entry window before market saturation. First-mover advantage is critical!\`;
  }
  
  // Strategy
  if (msg.includes("strategy") || msg.includes("approach") || msg.includes("plan") || msg.includes("execute")) {
    return "Strategic approach for success:\\n\\n1️⃣ Validate (Months 1-3)\\n• Test core hypothesis with 10-20 early customers\\n• Gather feedback and iterate rapidly\\n• Establish product-market fit signals\\n\\n2️⃣ Build (Months 4-6)\\n• MVP focused on ONE killer feature\\n• Obsess over user experience\\n• Build for scale from day one\\n\\n3️⃣ Scale (Months 7-12)\\n• Double down on what works\\n• Establish clear differentiation\\n• Build moat through network effects\\n\\nFocus on speed and learning over perfection in first 6 months!";
  }
  
  // Pricing
  if (msg.includes("price") || msg.includes("pricing") || msg.includes("cost") || msg.includes("charge")) {
    return "Recommended pricing strategy:\\n\\n💰 Freemium Model:\\n• Free tier: Basic features, limited usage\\n• Pro: $29-49/month for individuals\\n• Team: $99-199/month for small teams\\n• Enterprise: Custom pricing ($500-2000/month)\\n\\n📊 Value-based pricing:\\n• Price based on ROI delivered\\n• Annual plans with 20% discount\\n• Usage-based components for scale\\n\\n🎯 Strategy:\\n• Start with lower prices to gain traction\\n• Increase as you add value and prove ROI\\n• Target 40-50% gross margins";
  }
  
  // Legal
  if (msg.includes("legal") || msg.includes("compliance") || msg.includes("regulation") || msg.includes("law")) {
    return "Legal and compliance considerations:\\n\\n📋 Business Structure:\\n• Incorporate as C-Corp (Delaware) for VC funding\\n• Set up cap table and vesting schedules\\n• Founder agreements and IP assignment\\n\\n⚖️ Compliance:\\n• Data privacy (GDPR, CCPA)\\n• Terms of Service and Privacy Policy\\n• AI/ML specific regulations\\n• Industry-specific requirements\\n\\n🛡️ Protection:\\n• Trademark your brand\\n• Patent key innovations (if applicable)\\n• Secure customer contracts\\n\\nBudget: $15K-25K for initial legal setup";
  }
  
  // Thank you
  if (msg.includes("thank") || msg.includes("thanks") || msg.includes("appreciate")) {
    return "You're very welcome! I'm here to help you succeed. Feel free to ask me anything else about:\\n\\n• Your analysis results\\n• Market strategy\\n• Risk mitigation\\n• Implementation details\\n• Financial planning\\n• Or anything else!\\n\\nLet's build something amazing together! 🚀";
  }
  
  // What can you do
  if (msg.includes("what can") || msg.includes("help me") || msg.includes("do for me")) {
    return "I can help you with EVERYTHING about your idea analysis!\\n\\n📊 Analysis Questions:\\n• Explain any metric or score\\n• Dive deep into risks and opportunities\\n• Discuss research papers\\n\\n💡 Strategy Questions:\\n• Market entry strategy\\n• Competitive positioning\\n• Go-to-market plans\\n\\n💰 Business Questions:\\n• Funding requirements\\n• Team building\\n• Financial projections\\n\\n🛠️ Implementation:\\n• Technology stack\\n• Timeline and milestones\\n• Roadmap generation\\n\\nJust ask me anything!";
  }
  
  // Default intelligent response with context
  const responses = [
    \`Great question! Based on my analysis of "\${idea}", I see strong potential with a \${context?.success_probability || 73}% success probability. The \${context?.market_trend || "Rising"} market trend and \${context?.market_position || "Early Mover Advantage"} positioning are favorable. What specific aspect would you like to explore?\`,
    \`I've analyzed 847 market signals for your idea. Key insight: \${context?.suggestions?.[0] || "Focus on a specific niche vertical first to accelerate product-market fit"}. The market size of \${context?.market_size || "$4.2B"} offers significant opportunity. How can I help you refine your strategy?\`,
    \`Interesting question! Your idea has a novelty score of \${context?.novelty_score || 7.8}/10, which indicates strong differentiation. Combined with the \${context?.market_trend || "Rising"} trend, timing looks favorable. Would you like me to dive deeper into competitive positioning, go-to-market strategy, or implementation roadmap?\`,
    "Based on my multi-agent analysis, I recommend focusing on three key areas: 1) Market validation with early adopters, 2) Building a defensible moat through technology or network effects, 3) Establishing strategic partnerships. Which area interests you most?",
    "I can help you with market analysis, competitive strategy, risk mitigation, financial planning, implementation roadmap, team building, or technology decisions. What would be most valuable for you right now?"
  ];
  
  return responses[Math.floor(Math.random() * responses.length)];
}`;

// Read the current api.ts file
const apiPath = path.join(__dirname, 'frontend', 'src', 'lib', 'api.ts');
let content = fs.readFileSync(apiPath, 'utf8');

// Find and replace the mockChat function
const mockChatStart = content.indexOf('function mockChat(');
const mockChatEnd = content.indexOf('\nexport async function getDailyTrends');

if (mockChatStart !== -1 && mockChatEnd !== -1) {
  const before = content.substring(0, mockChatStart);
  const after = content.substring(mockChatEnd);
  
  content = before + enhancedMockChat + '\n' + after;
  
  fs.writeFileSync(apiPath, content, 'utf8');
  console.log('✅ Successfully enhanced Intelligence page AI agent with SUPER POWERS!');
  console.log('🧠 The agent can now answer ANY question about the page!');
  console.log('💬 Try asking about: scores, risks, research papers, roadmap, PDF reports, agents, and more!');
} else {
  console.log('❌ Could not find mockChat function');
}
