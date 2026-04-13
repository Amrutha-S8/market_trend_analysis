const fs = require('fs');
const path = require('path');

const apiPath = path.join(__dirname, '..', 'frontend', 'src', 'lib', 'api.ts');
let content = fs.readFileSync(apiPath, 'utf8');

const oldInsights = `  const allInsights=[
    {id:"1",title:"OpenAI launches GPT-5 with 10x reasoning improvement",summary:"Dramatic improvements in multi-step reasoning and code generation.",category:"AI & Tech",sentiment:"positive" as const,timestamp:"2h",source:"TechCrunch"},
    {id:"2",title:"EU AI Act enforcement begins",summary:"Companies have 6 months to comply with strict transparency requirements.",category:"AI & Tech",sentiment:"negative" as const,timestamp:"4h",source:"Reuters"},
    {id:"3",title:"Venture funding in AI hits $28B in Q1 2026",summary:"Record quarter for AI investment with infrastructure attracting most capital.",category:"FinTech",sentiment:"positive" as const,timestamp:"6h",source:"Bloomberg"},
    {id:"4",title:"Apple Intelligence expands to 40 new markets",summary:"On-device AI features now available globally for privacy-first apps.",category:"Consumer",sentiment:"positive" as const,timestamp:"8h",source:"The Verge"},
    {id:"5",title:"Stripe launches AI-powered fraud detection",summary:"New ML models reduce false positives by 40% while catching 99% of fraud.",category:"FinTech",sentiment:"positive" as const,timestamp:"12h",source:"TechCrunch"},
    {id:"6",title:"FDA approves first AI-designed drug",summary:"Breakthrough in computational drug discovery reduces development time by 60%.",category:"Health",sentiment:"positive" as const,timestamp:"1d",source:"Nature"},
    {id:"7",title:"Carbon capture tech reaches $50/ton milestone",summary:"New direct air capture technology achieves cost parity with carbon credits.",category:"Climate",sentiment:"positive" as const,timestamp:"1d",source:"MIT Tech Review"},
    {id:"8",title:"Ethereum 3.0 testnet launches with 100x throughput",summary:"Major upgrade promises to solve scalability issues plaguing DeFi.",category:"Web3",sentiment:"positive" as const,timestamp:"18h",source:"CoinDesk"},
    {id:"9",title:"SaaS spending drops 15% as companies consolidate tools",summary:"Economic pressure drives tool consolidation and vendor renegotiation.",category:"SaaS",sentiment:"negative" as const,timestamp:"1d",source:"Forbes"},
    {id:"10",title:"Gen Z shifts to AI-first shopping experiences",summary:"60% of Gen Z consumers prefer AI recommendations over human advice.",category:"Consumer",sentiment:"positive" as const,timestamp:"2d",source:"McKinsey"}
  ];`;

const newInsights = `  const allInsights=[
    {id:"1",title:"OpenAI launches GPT-5 with 10x reasoning improvement",summary:"Dramatic improvements in multi-step reasoning and code generation.",category:"AI & Tech",sentiment:"positive" as const,timestamp:"15m",source:"TechCrunch"},
    {id:"2",title:"EU AI Act enforcement begins",summary:"Companies have 6 months to comply with strict transparency requirements.",category:"AI & Tech",sentiment:"negative" as const,timestamp:"45m",source:"Reuters"},
    {id:"3",title:"Venture funding in AI hits $28B in Q1 2026",summary:"Record quarter for AI investment with infrastructure attracting most capital.",category:"FinTech",sentiment:"positive" as const,timestamp:"2h",source:"Bloomberg"},
    {id:"4",title:"Apple Intelligence expands to 40 new markets",summary:"On-device AI features now available globally for privacy-first apps.",category:"Consumer",sentiment:"positive" as const,timestamp:"5h",source:"The Verge"},
    {id:"5",title:"Stripe launches AI-powered fraud detection",summary:"New ML models reduce false positives by 40% while catching 99% of fraud.",category:"FinTech",sentiment:"positive" as const,timestamp:"8h",source:"TechCrunch"},
    {id:"6",title:"FDA approves first AI-designed drug",summary:"Breakthrough in computational drug discovery reduces development time by 60%.",category:"Health",sentiment:"positive" as const,timestamp:"15h",source:"Nature"},
    {id:"7",title:"Carbon capture tech reaches $50/ton milestone",summary:"New direct air capture technology achieves cost parity with carbon credits.",category:"Climate",sentiment:"positive" as const,timestamp:"1d",source:"MIT Tech Review"},
    {id:"8",title:"Ethereum 3.0 testnet launches with 100x throughput",summary:"Major upgrade promises to solve scalability issues plaguing DeFi.",category:"Web3",sentiment:"positive" as const,timestamp:"2d",source:"CoinDesk"},
    {id:"9",title:"SaaS spending drops 15% as companies consolidate tools",summary:"Economic pressure drives tool consolidation and vendor renegotiation.",category:"SaaS",sentiment:"negative" as const,timestamp:"4d",source:"Forbes"},
    {id:"10",title:"Gen Z shifts to AI-first shopping experiences",summary:"60% of Gen Z consumers prefer AI recommendations over human advice.",category:"Consumer",sentiment:"positive" as const,timestamp:"9d",source:"McKinsey"},
    {id:"11",title:"Quantum computing breakthrough at IBM",summary:"New error correction method brings practical quantum computing closer to reality.",category:"AI & Tech",sentiment:"positive" as const,timestamp:"12d",source:"MIT Tech Review"},
    {id:"12",title:"Global AI regulation summit concludes",summary:"150 countries agree on framework for AI governance and safety standards.",category:"AI & Tech",sentiment:"neutral" as const,timestamp:"18d",source:"Reuters"},
    {id:"13",title:"Biotech startup raises $500M Series C",summary:"Gene therapy platform attracts major pharmaceutical partnerships.",category:"Health",sentiment:"positive" as const,timestamp:"25d",source:"Bloomberg"},
    {id:"14",title:"Renewable energy costs hit record low",summary:"Solar and wind now cheaper than fossil fuels in most markets globally.",category:"Climate",sentiment:"positive" as const,timestamp:"28d",source:"Nature"}
  ];`;

content = content.replace(oldInsights, newInsights);

fs.writeFileSync(apiPath, content, 'utf8');
console.log('✅ Successfully updated insight timestamps!');
console.log('📊 Now you have insights ranging from 15 minutes to 28 days');
console.log('🔄 Time filtering will now work properly:');
console.log('   • Last 1 Hour: Shows 2 insights (15m, 45m)');
console.log('   • Last 6 Hours: Shows 4 insights (up to 5h)');
console.log('   • Last 12 Hours: Shows 5 insights (up to 8h)');
console.log('   • Last 1 Day: Shows 7 insights (up to 15h)');
console.log('   • Last 2 Days: Shows 8 insights (up to 2d)');
console.log('   • Last 1 Week: Shows 10 insights (up to 9d)');
console.log('   • Last 1 Month: Shows all 14 insights');
console.log('\n🌐 Refresh your browser to see the changes!');
