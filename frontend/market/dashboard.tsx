// @ts-nocheck
// RealTimeDashboard.tsx
import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend
} from 'recharts';
import { 
  TrendingUp, 
  TrendingDown, 
  Minus, 
  Zap, 
  RefreshCw, 
  Clock, 
  Activity,
  Bell,
  BellOff,
  ChevronUp,
  ChevronDown
} from 'lucide-react';
import './RealTimeDashboard.css';

// ============================================
// Types
// ============================================

interface TrendData {
  category: string;
  trend: 'RISING' | 'DECLINING' | 'STABLE' | 'VOLATILE';
  confidence: number;
}

interface HistoricalDataPoint {
  timestamp: string;
  value: number;
  confidence: number;
}

interface CategoryWithHistory extends TrendData {
  history: HistoricalDataPoint[];
  previousConfidence: number;
  previousTrend: string;
  color: string;
  animation: 'pulse' | 'slide-up' | 'slide-down' | null;
}

interface MarketUpdate {
  timestamp: string;
  changes: number;
  mostChanged: string;
}

// ============================================
// API Service with Caching
// ============================================

class RealTimeTrendService {
  private static cache: Map<string, { data: any; timestamp: number }> = new Map();
  private static CACHE_DURATION = 30000; // 30 seconds

  static async getDailyTrends(forceRefresh = false): Promise<TrendData[]> {
    const cacheKey = 'daily-trends';
    const cached = this.cache.get(cacheKey);
    
    if (!forceRefresh && cached && Date.now() - cached.timestamp < this.CACHE_DURATION) {
      console.log('Returning cached trends');
      return cached.data;
    }

    const response = await fetch('http://localhost:8000/daily-trends');
    if (!response.ok) throw new Error('Failed to fetch trends');
    const data = await response.json();
    
    this.cache.set(cacheKey, { data, timestamp: Date.now() });
    return data;
  }

  static async getHistoricalData(categories: string[]): Promise<Record<string, HistoricalDataPoint[]>> {
    const response = await fetch(
      `http://localhost:8000/trends/historical/bulk?categories=${categories.join(',')}`
    );
    if (!response.ok) throw new Error('Failed to fetch historical data');
    return response.json();
  }

  static async getMarketUpdate(): Promise<MarketUpdate> {
    const response = await fetch('http://localhost:8000/trends/latest-update');
    if (!response.ok) throw new Error('Failed to fetch market update');
    return response.json();
  }
}

// ============================================
// Mini Trend Chart Component
// ============================================

const RealTimeMiniChart: React.FC<{ 
  data: HistoricalDataPoint[]; 
  trend: string;
  animate?: boolean;
}> = ({ data, trend, animate = false }) => {
  
  const chartData = data.map(point => ({
    ...point,
    date: new Date(point.timestamp).toLocaleTimeString('en-US', { 
      hour: '2-digit', 
      minute: '2-digit' 
    })
  }));

  const strokeColor = trend === 'RISING' ? '#10b981' : 
                      trend === 'DECLINING' ? '#ef4444' : 
                      trend === 'VOLATILE' ? '#f59e0b' : '#6b7280';

  return (
    <ResponsiveContainer width="100%" height={80}>
      <AreaChart data={chartData} margin={{ top: 5, right: 5, left: 5, bottom: 5 }}>
        <defs>
          <linearGradient id={`gradient-${trend}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor={strokeColor} stopOpacity={0.3}/>
            <stop offset="95%" stopColor={strokeColor} stopOpacity={0}/>
          </linearGradient>
        </defs>
        <Area
          type="monotone"
          dataKey="value"
          stroke={strokeColor}
          strokeWidth={2}
          fill={`url(#gradient-${trend})`}
          dot={false}
          isAnimationActive={animate}
          animationDuration={1000}
        />
        <Tooltip
          content={({ active, payload }) => {
            if (active && payload && payload.length) {
              return (
                <div className="glass-effect p-2 rounded-lg shadow-lg text-xs">
                  <p className="font-semibold">{payload[0].payload.date}</p>
                  <p>Value: {(payload[0].payload.value * 100).toFixed(1)}%</p>
                </div>
              );
            }
            return null;
          }}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
};

// ============================================
// Countdown Timer Component
// ============================================

const CountdownTimer: React.FC<{ 
  nextRefresh: Date; 
  onRefresh: () => void;
}> = ({ nextRefresh, onRefresh }) => {
  const [timeLeft, setTimeLeft] = useState<string>('');

  useEffect(() => {
    const timer = setInterval(() => {
      const now = new Date();
      const diff = nextRefresh.getTime() - now.getTime();
      
      if (diff <= 0) {
        onRefresh();
        setTimeLeft('0:00');
      } else {
        const seconds = Math.floor(diff / 1000);
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = seconds % 60;
        setTimeLeft(`${minutes}:${remainingSeconds.toString().padStart(2, '0')}`);
      }
    }, 1000);

    return () => clearInterval(timer);
  }, [nextRefresh, onRefresh]);

  return (
    <div className="flex items-center space-x-2 text-sm">
      <Clock className="w-4 h-4" />
      <span>Next refresh: {timeLeft}</span>
    </div>
  );
};

// ============================================
// Notification Badge
// ============================================

const NotificationBadge: React.FC<{ changes: number }> = ({ changes }) => {
  if (changes === 0) return null;
  
  return (
    <div className={`notification-badge ${changes > 0 ? 'positive' : 'negative'}`}>
      {changes > 0 ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
      <span>{Math.abs(changes)}</span>
    </div>
  );
};

// ============================================
// Category Card Component with Animations
// ============================================

const RealTimeCategoryCard: React.FC<{ 
  data: CategoryWithHistory; 
  onHover: (category: string) => void;
}> = ({ data, onHover }) => {
  
  const getTrendIcon = () => {
    switch (data.trend) {
      case 'RISING':
        return <TrendingUp className="w-5 h-5 text-green-500" />;
      case 'DECLINING':
        return <TrendingDown className="w-5 h-5 text-red-500" />;
      case 'VOLATILE':
        return <Zap className="w-5 h-5 text-yellow-500" />;
      default:
        return <Minus className="w-5 h-5 text-gray-500" />;
    }
  };

  const getConfidenceColor = () => {
    if (data.confidence >= 0.7) return 'bg-green-500';
    if (data.confidence >= 0.5) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  const getTrendBadgeColor = () => {
    switch (data.trend) {
      case 'RISING':
        return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'DECLINING':
        return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      case 'VOLATILE':
        return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      default:
        return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const confidenceChange = data.confidence - data.previousConfidence;
  const trendChanged = data.trend !== data.previousTrend;

  return (
    <div 
      className={`category-card glass-effect ${data.animation || ''} ${trendChanged ? 'trend-changed' : ''}`}
      onMouseEnter={() => onHover(data.category)}
    >
      <div className="flex justify-between items-start mb-4">
        <div>
          <div className="flex items-center space-x-2">
            <h3 className="text-xl font-bold text-gray-900 dark:text-white">{data.category}</h3>
            {trendChanged && (
              <div className="trend-change-indicator">
                {data.trend === 'RISING' ? '↑' : data.trend === 'DECLINING' ? '↓' : '→'}
              </div>
            )}
          </div>
          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium mt-2 ${getTrendBadgeColor()}`}>
            {getTrendIcon()}
            <span className="ml-1">{data.trend}</span>
          </span>
        </div>
        <div className="text-right">
          <div className="flex items-center space-x-1">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">
              {(data.confidence * 100).toFixed(0)}%
            </div>
            {confidenceChange !== 0 && (
              <div className={`confidence-change ${confidenceChange > 0 ? 'positive' : 'negative'}`}>
                {confidenceChange > 0 ? '+' : ''}{(confidenceChange * 100).toFixed(0)}%
              </div>
            )}
          </div>
          <div className="text-xs text-gray-500 dark:text-gray-400">confidence</div>
        </div>
      </div>

      {/* Real-Time Mini Graph */}
      <div className="mt-4">
        <RealTimeMiniChart 
          data={data.history} 
          trend={data.trend}
          animate={!!data.animation}
        />
      </div>

      {/* Confidence Bar with Animation */}
      <div className="mt-4">
        <div className="w-full bg-gray-200 rounded-full h-2 dark:bg-gray-700 overflow-hidden">
          <div
            className={`${getConfidenceColor()} h-2 rounded-full transition-all duration-1000 ease-out`}
            style={{ width: `${data.confidence * 100}%` }}
          />
        </div>
      </div>

      {/* Last Update Indicator */}
      <div className="mt-3 text-xs text-gray-400 flex items-center justify-between">
        <span>Last updated: just now</span>
        {confidenceChange !== 0 && (
          <span className="text-green-500 animate-pulse">● Live</span>
        )}
      </div>
    </div>
  );
};

// ============================================
// Main Real-Time Dashboard
// ============================================

const RealTimeDashboard: React.FC = () => {
  const [trends, setTrends] = useState<CategoryWithHistory[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date());
  const [nextRefresh, setNextRefresh] = useState<Date>(new Date(Date.now() + 30000));
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [refreshInterval, setRefreshInterval] = useState(30); // seconds
  const [marketUpdate, setMarketUpdate] = useState<MarketUpdate | null>(null);
  const [hoveredCategory, setHoveredCategory] = useState<string | null>(null);
  const [showNotifications, setShowNotifications] = useState(true);
  
  const refreshTimeoutRef = useRef<NodeJS.Timeout>();
  const previousDataRef = useRef<Map<string, TrendData>>(new Map());

  const colors = [
    '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
    '#ec4899', '#06b6d4', '#84cc16', '#f97316', '#6366f1'
  ];

  // Detect changes between old and new data
  const detectChanges = (oldData: TrendData[], newData: TrendData[]) => {
    const changes = new Map();
    let changeCount = 0;
    let mostChanged = '';

    newData.forEach(newItem => {
      const oldItem = oldData.find(o => o.category === newItem.category);
      if (oldItem) {
        const confidenceChange = Math.abs(newItem.confidence - oldItem.confidence);
        const trendChanged = newItem.trend !== oldItem.trend;
        
        if (confidenceChange > 0.05 || trendChanged) {
          changeCount++;
          changes.set(newItem.category, { confidenceChange, trendChanged });
          if (confidenceChange > (changes.get(mostChanged)?.confidenceChange || 0)) {
            mostChanged = newItem.category;
          }
        }
      }
    });

    return { changeCount, mostChanged, changes };
  };

  // Determine animation based on change
  const getAnimation = (
    category: string, 
    oldData: TrendData | undefined, 
    newData: TrendData
  ): 'pulse' | 'slide-up' | 'slide-down' | null => {
    if (!oldData) return null;
    
    if (newData.trend !== oldData.trend) {
      return 'pulse';
    }
    
    const confidenceChange = newData.confidence - oldData.confidence;
    if (confidenceChange > 0.05) return 'slide-up';
    if (confidenceChange < -0.05) return 'slide-down';
    
    return null;
  };

  // Fetch and update data
  const fetchData = useCallback(async (isAutoRefresh = false) => {
    if (!autoRefresh && isAutoRefresh) return;
    
    setLoading(true);
    
    try {
      // Fetch current trends
      const trendsData = await RealTimeTrendService.getDailyTrends(!isAutoRefresh);
      
      // Get previous data for change detection
      const previousData = previousDataRef.current;
      const previousTrends = Array.from(previousData.values());
      
      // Detect changes
      const { changeCount, mostChanged } = detectChanges(previousTrends, trendsData);
      
      // Fetch historical data
      const categories = trendsData.map(t => t.category);
      const historicalData = await RealTimeTrendService.getHistoricalData(categories);
      
      // Enrich data with animations
      const enrichedData: CategoryWithHistory[] = trendsData.map((trend, index) => {
        const previous = previousData.get(trend.category);
        const animation = getAnimation(trend.category, previous, trend);
        
        return {
          ...trend,
          history: historicalData[trend.category] || [],
          previousConfidence: previous?.confidence || trend.confidence,
          previousTrend: previous?.trend || trend.trend,
          color: colors[index % colors.length],
          animation
        };
      });
      
      // Update market update info
      if (changeCount > 0) {
        setMarketUpdate({
          timestamp: new Date().toISOString(),
          changes: changeCount,
          mostChanged
        });
        
        // Show notification if enabled
        if (showNotifications && changeCount > 0) {
          new Notification('Market Update', {
            body: `${changeCount} categories changed. ${mostChanged} most affected.`,
            icon: '/favicon.ico'
          });
        }
      }
      
      // Update state
      setTrends(enrichedData);
      setLastUpdated(new Date());
      
      // Store current data for next comparison
      const currentDataMap = new Map();
      trendsData.forEach(t => currentDataMap.set(t.category, t));
      previousDataRef.current = currentDataMap;
      
    } catch (err) {
      setError('Failed to fetch real-time trends');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [autoRefresh, showNotifications, colors]);

  // Auto-refresh setup
  useEffect(() => {
    if (!autoRefresh) return;
    
    const startAutoRefresh = () => {
      if (refreshTimeoutRef.current) {
        clearTimeout(refreshTimeoutRef.current);
      }
      
      refreshTimeoutRef.current = setTimeout(() => {
        fetchData(true);
        setNextRefresh(new Date(Date.now() + refreshInterval * 1000));
        startAutoRefresh(); // Schedule next
      }, refreshInterval * 1000);
    };
    
    startAutoRefresh();
    
    return () => {
      if (refreshTimeoutRef.current) {
        clearTimeout(refreshTimeoutRef.current);
      }
    };
  }, [autoRefresh, refreshInterval, fetchData]);

  // Initial load
  useEffect(() => {
    fetchData(false);
    
    // Request notification permission
    if (showNotifications && Notification.permission === 'default') {
      Notification.requestPermission();
    }
  }, []);

  // Manual refresh
  const handleManualRefresh = () => {
    fetchData(false);
    setNextRefresh(new Date(Date.now() + refreshInterval * 1000));
  };

  // Get overall statistics
  const getStats = () => {
    const stats = {
      rising: trends.filter(t => t.trend === 'RISING').length,
      declining: trends.filter(t => t.trend === 'DECLINING').length,
      stable: trends.filter(t => t.trend === 'STABLE').length,
      volatile: trends.filter(t => t.trend === 'VOLATILE').length,
      avgConfidence: trends.reduce((sum, t) => sum + t.confidence, 0) / trends.length
    };
    return stats;
  };

  const stats = getStats();

  if (loading && trends.length === 0) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800">
        <div className="text-center">
          <div className="relative">
            <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-500 mx-auto"></div>
            <div className="absolute inset-0 flex items-center justify-center">
              <Activity className="w-6 h-6 text-blue-500 animate-pulse" />
            </div>
          </div>
          <p className="mt-4 text-gray-600 dark:text-gray-400 font-medium">
            Initializing Real-Time Market Feed...
          </p>
          <p className="text-sm text-gray-400 mt-2">Connecting to FutureScape Cortex</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800">
      {/* Animated Background */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-blue-400 rounded-full mix-blend-multiply filter blur-xl opacity-10 animate-blob"></div>
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-purple-400 rounded-full mix-blend-multiply filter blur-xl opacity-10 animate-blob animation-delay-2000"></div>
      </div>

      {/* Header with Real-Time Indicators */}
      <header className="sticky top-0 z-50 backdrop-blur-md bg-white/80 dark:bg-gray-900/80 border-b border-gray-200 dark:border-gray-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex flex-col md:flex-row justify-between items-center space-y-4 md:space-y-0">
            <div className="flex items-center space-x-4">
              <div className="relative">
                <div className="absolute inset-0 animate-ping rounded-full bg-green-400 opacity-75"></div>
                <div className="relative w-3 h-3 bg-green-500 rounded-full"></div>
              </div>
              <div>
                <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                  FutureScape Cortex
                </h1>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Real-Time Market Intelligence
                </p>
              </div>
            </div>

            <div className="flex items-center space-x-6">
              {/* Real-Time Stats */}
              <div className="hidden md:flex space-x-4">
                <div className="text-center">
                  <p className="text-xs text-gray-500">Live Updates</p>
                  <p className="text-sm font-semibold text-green-600">
                    {lastUpdated.toLocaleTimeString()}
                  </p>
                </div>
                <div className="text-center">
                  <p className="text-xs text-gray-500">Active Categories</p>
                  <p className="text-sm font-semibold">{trends.length}</p>
                </div>
              </div>

              {/* Controls */}
              <div className="flex items-center space-x-3">
                <CountdownTimer 
                  nextRefresh={nextRefresh} 
                  onRefresh={handleManualRefresh}
                />
                
                <button
                  onClick={() => setAutoRefresh(!autoRefresh)}
                  className={`p-2 rounded-lg transition-all ${
                    autoRefresh 
                      ? 'bg-green-500 hover:bg-green-600 text-white' 
                      : 'bg-gray-500 hover:bg-gray-600 text-white'
                  }`}
                  title={autoRefresh ? 'Auto-refresh on' : 'Auto-refresh off'}
                >
                  {autoRefresh ? <Bell className="w-4 h-4" /> : <BellOff className="w-4 h-4" />}
                </button>

                <button
                  onClick={handleManualRefresh}
                  disabled={loading}
                  className="p-2 rounded-lg bg-blue-500 hover:bg-blue-600 text-white transition-all disabled:opacity-50"
                >
                  <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                </button>
              </div>
            </div>
          </div>

          {/* Market Update Alert */}
          {marketUpdate && marketUpdate.changes > 0 && (
            <div className="mt-4 p-3 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg animate-slide-down">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Activity className="w-4 h-4 text-yellow-600 animate-pulse" />
                  <span className="text-sm font-medium text-yellow-800 dark:text-yellow-200">
                    Market Update: {marketUpdate.changes} categories changed
                  </span>
                  <span className="text-xs text-yellow-600 dark:text-yellow-400">
                    {marketUpdate.mostChanged} most affected
                  </span>
                </div>
                <button
                  onClick={() => setMarketUpdate(null)}
                  className="text-yellow-600 hover:text-yellow-800"
                >
                  ×
                </button>
              </div>
            </div>
          )}
        </div>
      </header>

      {/* Summary Stats with Real-Time Animations */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <StatCard 
            label="RISING" 
            value={stats.rising} 
            color="green"
            icon={<TrendingUp className="w-5 h-5" />}
          />
          <StatCard 
            label="DECLINING" 
            value={stats.declining} 
            color="red"
            icon={<TrendingDown className="w-5 h-5" />}
          />
          <StatCard 
            label="STABLE" 
            value={stats.stable} 
            color="gray"
            icon={<Minus className="w-5 h-5" />}
          />
          <StatCard 
            label="VOLATILE" 
            value={stats.volatile} 
            color="yellow"
            icon={<Zap className="w-5 h-5" />}
          />
          <StatCard 
            label="AVG CONFIDENCE" 
            value={`${(stats.avgConfidence * 100).toFixed(0)}%`} 
            color="blue"
            icon={<Activity className="w-5 h-5" />}
          />
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mb-6">
          <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4 animate-shake">
            <p className="text-red-700 dark:text-red-300">{error}</p>
          </div>
        </div>
      )}

      {/* Trends Grid with Real-Time Updates */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-12">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {trends.map((trend) => (
            <RealTimeCategoryCard 
              key={trend.category} 
              data={trend}
              onHover={setHoveredCategory}
            />
          ))}
        </div>
      </div>

      {/* Live Indicator Footer */}
      <footer className="fixed bottom-0 left-0 right-0 bg-white/80 dark:bg-gray-900/80 backdrop-blur-md border-t border-gray-200 dark:border-gray-700 py-2">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center text-xs text-gray-500">
            <div className="flex items-center space-x-2">
              <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
              <span>Live Feed Active</span>
            </div>
            <div>
              Polling every {refreshInterval} seconds • 
              {autoRefresh ? ' Auto-refresh ON' : ' Auto-refresh OFF'}
            </div>
            <div>
              {hoveredCategory && `Viewing: ${hoveredCategory}`}
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};

// ============================================
// Stat Card Component
// ============================================

const StatCard: React.FC<{
  label: string;
  value: string | number;
  color: string;
  icon: React.ReactNode;
}> = ({ label, value, color, icon }) => {
  const colorClasses = {
    green: 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800',
    red: 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800',
    yellow: 'bg-yellow-50 dark:bg-yellow-900/20 border-yellow-200 dark:border-yellow-800',
    gray: 'bg-gray-50 dark:bg-gray-800 border-gray-200 dark:border-gray-700',
    blue: 'bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800'
  };

  const textColors = {
    green: 'text-green-600 dark:text-green-400',
    red: 'text-red-600 dark:text-red-400',
    yellow: 'text-yellow-600 dark:text-yellow-400',
    gray: 'text-gray-600 dark:text-gray-400',
    blue: 'text-blue-600 dark:text-blue-400'
  };

  return (
    <div className={`rounded-lg p-4 border ${colorClasses[color]} transition-all hover:scale-105 duration-300`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs text-gray-500 dark:text-gray-400">{label}</p>
          <p className={`text-2xl font-bold ${textColors[color]}`}>{value}</p>
        </div>
        <div className={textColors[color]}>{icon}</div>
      </div>
    </div>
  );
};

export default RealTimeDashboard;