'use client'

import { useState, useRef, useEffect } from 'react'
import { Send, Cloud, Sun, CloudRain, Zap, History, Settings } from 'lucide-react'
// import { CopilotPopup, CopilotSidebar } from '@copilotkit/react-ui'  // Disabled for now

// Backend API URL
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface ChatMessage {
  id: string
  type: 'user' | 'assistant'
  content: string
  timestamp: Date
  displayType?: 'current_weather' | 'weekly_forecast' | 'accuracy_prediction' | 'historical_days' | null
  toolData?: {
    current_weather?: any
    week_forecast?: any
    similar_patterns?: any
    accuracy?: any
    forecast_accuracy?: any
    historical_days?: any
  } | null
}

interface ChatHistory {
  id: string
  title: string
  timestamp: Date
  location: string
  messageCount: number
}

export default function WeatherChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [chatHistory, setChatHistory] = useState<ChatHistory[]>([])
  const [selectedChat, setSelectedChat] = useState<string | null>(null)
  const [isOnline, setIsOnline] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // Check backend health on mount
  useEffect(() => {
    const checkHealth = async () => {
      try {
        const response = await fetch(`${API_URL}/api/health`)
        if (response.ok) {
          setIsOnline(true)
        }
      } catch (error) {
        console.error('Backend health check failed:', error)
        setIsOnline(false)
      }
    }
    
    checkHealth()
    const interval = setInterval(checkHealth, 30000) // Check every 30s
    
    return () => clearInterval(interval)
  }, [])

  // Fetch chat history on mount
  useEffect(() => {
    const fetchSessions = async () => {
      try {
        const response = await fetch(`${API_URL}/api/sessions?limit=10`)
        if (response.ok) {
          const data = await response.json()
          const formattedSessions = data.sessions.map((session: any) => ({
            id: session.id,
            title: session.title,
            timestamp: new Date(session.timestamp),
            location: session.location,
            messageCount: session.message_count
          }))
          setChatHistory(formattedSessions)
        }
      } catch (error) {
        console.error('Failed to fetch sessions:', error)
      }
    }
    
    fetchSessions()
    // Refresh sessions every 10 seconds
    const interval = setInterval(fetchSessions, 10000)
    
    return () => clearInterval(interval)
  }, [])

  const handleSendMessage = async () => {
    if (!input.trim() || isLoading) return

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      type: 'user',
      content: input,
      timestamp: new Date()
    }

    setMessages(prev => [...prev, userMessage])
    const currentInput = input
    setInput('')
    setIsLoading(true)

    try {
      // Call backend API
      const response = await fetch(`${API_URL}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: currentInput,
          session_id: sessionId,
          user_id: 'frontend_user'
        })
      })

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`)
      }

      const data = await response.json()
      
      // Update session ID if new
      if (!sessionId) {
        setSessionId(data.session_id)
      }

      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: data.response,
        timestamp: new Date(),
        displayType: data.display_type || null,
        toolData: data.tool_data || null
      }

      setMessages(prev => [...prev, assistantMessage])
      setIsLoading(false)

    } catch (error) {
      console.error('Error sending message:', error)
      
      // Show error message
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: `Sorry, I encountered an error connecting to the backend. Please make sure the backend server is running on ${API_URL}. Error: ${error}`,
        timestamp: new Date()
      }
      
      setMessages(prev => [...prev, errorMessage])
      setIsLoading(false)
    }
  }

  const handleNewChat = () => {
    setMessages([])
    setSessionId(null)
    setSelectedChat(null)
  }

  const handleSelectChat = async (chatId: string) => {
    setSelectedChat(chatId)
    setSessionId(chatId)
    
    // Fetch messages for this session
    try {
      const response = await fetch(`${API_URL}/api/history/${chatId}`)
      if (response.ok) {
        const data = await response.json()
        const loadedMessages = data.messages.map((msg: any) => ({
          id: msg.timestamp,
          type: msg.role === 'user' ? 'user' : 'assistant',
          content: msg.content,
          timestamp: new Date(msg.timestamp),
          displayType: msg.metadata?.display_type || null,
          toolData: msg.metadata?.tool_data || null
        }))
        setMessages(loadedMessages)
      }
    } catch (error) {
      console.error('Failed to load chat history:', error)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const getWeatherIcon = (condition: string) => {
    switch (condition.toLowerCase()) {
      case 'sunny':
      case 'clear':
        return <Sun className="w-6 h-6 text-yellow-500" />
      case 'cloudy':
      case 'partly cloudy':
        return <Cloud className="w-6 h-6 text-gray-500" />
      case 'rainy':
      case 'rain':
        return <CloudRain className="w-6 h-6 text-blue-500" />
      case 'stormy':
      case 'thunderstorm':
        return <Zap className="w-6 h-6 text-purple-500" />
      case 'foggy':
      case 'fog':
        return <Cloud className="w-6 h-6 text-gray-400" />
      default:
        return <Cloud className="w-6 h-6 text-gray-500" />
    }
  }

  const parseCurrentWeather = (content: string) => {
    // Parse current weather data from content
    const tempMatch = content.match(/(?:temperature.*?of\s+|is\s+)([\d.]+)\s*(?:degrees\s+)?(?:Celsius|°C)/i)
    const conditionMatch = content.match(/(?:is|weather is|conditions? (?:is|are))\s+(\w+)/i)
    const humidityMatch = content.match(/([\d.]+)%\s+humidity/i)
    const windMatch = content.match(/([\d.]+)\s+m\/s/i)
    const pressureMatch = content.match(/([\d.]+)\s+hPa/i)
    const locationMatch = content.match(/(?:in|for)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*(?:,\s*[A-Z]{2})?)/i)
    
    if (!tempMatch) return null
    
    return {
      temperature: parseFloat(tempMatch[1]),
      condition: conditionMatch ? conditionMatch[1] : 'Unknown',
      humidity: humidityMatch ? parseFloat(humidityMatch[1]) : null,
      windSpeed: windMatch ? parseFloat(windMatch[1]) : null,
      pressure: pressureMatch ? parseFloat(pressureMatch[1]) : null,
      location: locationMatch ? locationMatch[1] : 'Unknown Location'
    }
  }

  // Render weekly forecast from structured tool data
  const renderWeeklyForecastFromData = (weekForecastData: any) => {
    if (!weekForecastData || !weekForecastData.daily_forecast) {
      return null
    }
    
    const dailyForecast = weekForecastData.daily_forecast
    
    return (
      <div className="mt-4 space-y-4">
        {/* Forecast Grid */}
        <div className="grid grid-cols-7 gap-2">
          {dailyForecast.map((day: any, idx: number) => {
            // Use day_label from backend if available (Today, Tomorrow, etc.)
            // Otherwise calculate from date
            const date = new Date(day.date + 'T12:00:00') // Add noon time to avoid timezone issues
            const calculatedDayName = date.toLocaleDateString('en-US', { weekday: 'short' })
            const dayName = day.day_label === 'Today' ? 'Today' : 
                          day.day_label === 'Tomorrow' ? 'Tomorrow' : 
                          calculatedDayName
            const monthDay = date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
            
            return (
              <div 
                key={idx} 
                className="bg-gradient-to-br from-blue-50 to-white border border-blue-200 rounded-lg p-3 flex flex-col items-center text-center hover:shadow-md transition-shadow"
              >
                <div className="text-xs font-semibold text-gray-600 mb-1">{dayName}</div>
                <div className="text-xs text-gray-500 mb-2">{monthDay}</div>
                {getWeatherIcon(day.dominant_condition)}
                <div className="text-xs text-gray-700 mt-2 mb-1">{day.dominant_condition}</div>
                <div className="flex items-center justify-center space-x-1 text-xs">
                  <span className="font-bold text-red-600">{Math.round(day.temp_max)}°</span>
                  <span className="text-gray-400">/</span>
                  <span className="font-bold text-blue-600">{Math.round(day.temp_min)}°</span>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    )
  }

  const renderCurrentWeather = (weather: {
    temperature: number,
    condition: string,
    humidity: number | null,
    windSpeed: number | null,
    pressure: number | null,
    location: string
  }) => {
    return (
      <div className="mt-4">
        <div className="bg-gradient-to-br from-blue-50 via-white to-blue-50 border-2 border-blue-300 rounded-xl p-6 shadow-lg hover:shadow-xl transition-shadow">
          {/* Header with location */}
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-lg font-bold text-gray-800">{weather.location}</h3>
              <p className="text-xs text-gray-500">Current Weather</p>
            </div>
            <div className="scale-150">
              {getWeatherIcon(weather.condition)}
            </div>
          </div>
          
          {/* Main temperature display */}
          <div className="flex items-center justify-center mb-4">
            <div className="text-center">
              <div className="text-5xl font-bold text-gray-800">
                {Math.round(weather.temperature)}°C
              </div>
              <div className="text-lg text-gray-600 mt-1 capitalize">
                {weather.condition}
              </div>
            </div>
          </div>
          
          {/* Weather details grid */}
          <div className="grid grid-cols-3 gap-4 mt-4 pt-4 border-t border-blue-200">
            {weather.humidity !== null && (
              <div className="text-center">
                <div className="text-xs text-gray-500 mb-1">Humidity</div>
                <div className="text-sm font-semibold text-gray-700">{Math.round(weather.humidity)}%</div>
              </div>
            )}
            {weather.windSpeed !== null && (
              <div className="text-center">
                <div className="text-xs text-gray-500 mb-1">Wind</div>
                <div className="text-sm font-semibold text-gray-700">{weather.windSpeed.toFixed(1)} m/s</div>
              </div>
            )}
            {weather.pressure !== null && (
              <div className="text-center">
                <div className="text-xs text-gray-500 mb-1">Pressure</div>
                <div className="text-sm font-semibold text-gray-700">{Math.round(weather.pressure)} hPa</div>
              </div>
            )}
          </div>
        </div>
      </div>
    )
  }

  // Extract the natural language summary (everything before the forecast dates)
  const extractSummaryText = (content: string) => {
    // Find where the forecast dates start
    const firstDateMatch = content.match(/\*\*(\d{4}-\d{2}-\d{2}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}|Tomorrow|Day\s+\d+)/)
    
    if (firstDateMatch && firstDateMatch.index) {
      // Extract everything before the first date
      const summaryText = content.substring(0, firstDateMatch.index).trim()
      // Remove any trailing markdown or bullets
      return summaryText.replace(/\*+\s*$/g, '').trim()
    }
    
    return null
  }

  const renderSummaryBox = (summaryText: string) => {
    return (
      <div className="mt-4">
        <div className="bg-gradient-to-br from-indigo-50 via-white to-purple-50 border-2 border-indigo-200 rounded-xl p-4 shadow-lg">
          <div className="flex items-start space-x-3">
            <div className="flex-1">
              <div className="text-sm text-gray-800 leading-relaxed whitespace-pre-wrap">
                {summaryText}
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  const renderForecast = (forecastDays: Array<{date: string, condition: string, high: number, low: number}>, originalContent: string) => {
    return (
      <div className="mt-4 space-y-4">
        {/* Forecast Grid */}
        <div className="grid grid-cols-7 gap-2">
          {forecastDays.map((day: any, idx) => {
            // Add noon time to date string to avoid timezone issues
            const date = new Date(day.date + 'T12:00:00')
            const calculatedDayName = date.toLocaleDateString('en-US', { weekday: 'short' })
            // Use labels like "Today" and "Tomorrow" for first two days
            const dayName = idx === 0 ? 'Today' : 
                          idx === 1 ? 'Tomorrow' : 
                          calculatedDayName
            const monthDay = date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
            
            return (
              <div 
                key={idx} 
                className="bg-gradient-to-br from-blue-50 to-white border border-blue-200 rounded-lg p-3 flex flex-col items-center text-center hover:shadow-md transition-shadow"
              >
                <div className="text-xs font-semibold text-gray-600 mb-1">{dayName}</div>
                <div className="text-xs text-gray-500 mb-2">{monthDay}</div>
                {getWeatherIcon(day.condition)}
                <div className="text-xs text-gray-700 mt-2 mb-1">{day.condition}</div>
                <div className="flex items-center justify-center space-x-1 text-xs">
                  <span className="font-bold text-red-600">{Math.round(day.high)}°</span>
                  <span className="text-gray-400">/</span>
                  <span className="font-bold text-blue-600">{Math.round(day.low)}°</span>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    )
  }

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Co-pilot Kit Sidebar - Disabled, using custom sidebar instead */}
      {/* <CopilotSidebar 
        instructions="You are a weather prediction AI agent. Help users understand weather forecasts, analyze historical patterns, and provide accuracy predictions for weather data."
        labels={{
          title: "Weather Prediction Agent",
          initial: "Ask me about weather forecasts, accuracy predictions, or historical weather patterns for any location.",
        }}
      /> */}
      
      {/* Left Sidebar - Chat History */}
      <div className="w-80 bg-white border-r border-gray-200 flex flex-col">
        <div className="p-4 border-b border-gray-200">
          <h1 className="text-xl font-bold text-gray-900">Weather Agent</h1>
          <p className="text-sm text-gray-500">AI Weather Predictions</p>
        </div>
        
        <div className="flex-1 overflow-y-auto">
          <div className="p-4">
            <button 
              onClick={handleNewChat}
              className="w-full bg-primary-500 text-white py-2 px-4 rounded-lg hover:bg-primary-600 transition-colors mb-4"
            >
              + New Chat
            </button>
          </div>
          
          <div className="px-4">
            <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
              Recent Chats
            </h3>
            {chatHistory.map((chat) => (
              <div
                key={chat.id}
                className={`sidebar-item ${selectedChat === chat.id ? 'active' : ''}`}
                onClick={() => handleSelectChat(chat.id)}
              >
                <div className="flex items-center justify-between">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {chat.title}
                    </p>
                    <p className="text-xs text-gray-500">{chat.location}</p>
                  </div>
                  <div className="flex items-center space-x-2 ml-2">
                    <span className="text-xs text-gray-400">{chat.messageCount}</span>
                    <History className="w-4 h-4 text-gray-400" />
                  </div>
                </div>
                <p className="text-xs text-gray-400 mt-1">
                  {chat.timestamp.toLocaleDateString()}
                </p>
              </div>
            ))}
          </div>
        </div>
        
        <div className="p-4 border-t border-gray-200">
          <button className="flex items-center space-x-2 text-gray-600 hover:text-gray-900 transition-colors">
            <Settings className="w-4 h-4" />
            <span className="text-sm">Settings</span>
          </button>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Chat Header */}
        <div className="bg-white border-b border-gray-200 p-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold text-gray-900">
                Weather Prediction Chat
              </h2>
              <p className="text-sm text-gray-500">
                Ask about weather forecasts and accuracy predictions
              </p>
            </div>
            <div className="flex items-center space-x-2">
              <div className={`w-3 h-3 rounded-full ${isOnline ? 'bg-green-500' : 'bg-red-500'}`}></div>
              <span className="text-sm text-gray-500">{isOnline ? 'Online' : 'Offline'}</span>
            </div>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <Cloud className="w-16 h-16 text-gray-300 mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                Welcome to Weather Prediction Agent
              </h3>
              <p className="text-gray-500 mb-6 max-w-md">
                Ask me about weather forecasts, historical patterns, or accuracy predictions for any location.
              </p>
              <div className="grid grid-cols-2 gap-4 max-w-md">
                <button
                  onClick={() => setInput("What's the weather like in New York?")}
                  className="p-3 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors text-left"
                >
                  <div className="font-medium text-sm">Current Weather</div>
                  <div className="text-xs text-gray-500">Get current conditions</div>
                </button>
                <button
                  onClick={() => setInput("How accurate are weather forecasts for Miami?")}
                  className="p-3 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors text-left"
                >
                  <div className="font-medium text-sm">Forecast Accuracy</div>
                  <div className="text-xs text-gray-500">Analyze prediction reliability</div>
                </button>
              </div>
            </div>
          ) : (
            messages.map((message) => (
              <div key={message.id} className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`chat-message ${message.type}`}>
                  <div className="flex items-start space-x-3">
                    {message.type === 'assistant' && (
                      <div className="flex-shrink-0">
                        <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                          <Cloud className="w-4 h-4 text-primary-600" />
                        </div>
                      </div>
                    )}
                    <div className="flex-1">
                      {(() => {
                        // Priority 1: Use structured tool_data if available
                        if (message.toolData) {
                          if (message.displayType === 'weekly_forecast' && message.toolData.week_forecast) {
                            const weekData = message.toolData.week_forecast
                            
                            return (
                              <>
                                {/* Show full agent response text */}
                                <p className="text-sm mb-4 whitespace-pre-wrap">{message.content}</p>
                                
                                {/* Show current weather card if available */}
                                {weekData.current_weather_display && (() => {
                                  const weather = weekData.current_weather_display
                                  const currentWeather = {
                                    temperature: weather.current?.temperature || 0,
                                    condition: weather.current?.condition || 'Unknown',
                                    humidity: weather.current?.humidity || null,
                                    windSpeed: weather.current?.wind_speed || null,
                                    pressure: weather.current?.pressure || null,
                                    location: weather.location || 'Unknown'
                                  }
                                  return renderCurrentWeather(currentWeather)
                                })()}
                                
                                {/* Show weekly forecast */}
                                {renderWeeklyForecastFromData(weekData)}
                              </>
                            )
                          }
                          
                          if (message.displayType === 'current_weather' && message.toolData.current_weather) {
                            const weather = message.toolData.current_weather
                            
                            // The tool returns { location, station_id, current: {...}, forecast_hourly: [...], daily_forecast: [...] }
                            const currentWeather = {
                              temperature: weather.current?.temperature || 0,
                              condition: weather.current?.condition || 'Unknown',
                              humidity: weather.current?.humidity || null,
                              windSpeed: weather.current?.wind_speed || null,
                              pressure: weather.current?.pressure || null,
                              location: weather.location || 'Unknown'
                            }
                            
                            return (
                              <>
                                {/* Show full agent response text */}
                                <p className="text-sm mb-2 whitespace-pre-wrap">{message.content}</p>
                                {renderCurrentWeather(currentWeather)}
                              </>
                            )
                          }
                          
                          if (message.displayType === 'accuracy_prediction' && message.toolData.forecast_accuracy) {
                            const accuracyData = message.toolData.forecast_accuracy
                            const accuracyPercent = accuracyData.predicted_accuracy * 100
                            const confidencePercent = accuracyData.confidence * 100
                            
                            // Color based on accuracy level
                            const getAccuracyColor = (percent: number) => {
                              if (percent >= 80) return 'bg-green-500'
                              if (percent >= 60) return 'bg-yellow-500'
                              return 'bg-orange-500'
                            }
                            
                            const getConfidenceColor = (percent: number) => {
                              if (percent >= 75) return 'bg-blue-500'
                              if (percent >= 50) return 'bg-blue-400'
                              return 'bg-blue-300'
                            }
                            
                            return (
                              <>
                                {/* Show agent's accuracy explanation */}
                                <p className="text-sm mb-4 whitespace-pre-wrap">{message.content}</p>
                                
                                {/* Show current weather card if available */}
                                {accuracyData.current_weather_display && (() => {
                                  const weather = accuracyData.current_weather_display
                                  const currentWeather = {
                                    temperature: weather.current?.temperature || 0,
                                    condition: weather.current?.condition || 'Unknown',
                                    humidity: weather.current?.humidity || null,
                                    windSpeed: weather.current?.wind_speed || null,
                                    pressure: weather.current?.pressure || null,
                                    location: weather.location || 'Unknown'
                                  }
                                  return renderCurrentWeather(currentWeather)
                                })()}
                                
                                {/* Show weekly forecast if available */}
                                {accuracyData.weekly_forecast_display && (
                                  <div className="mt-4">
                                    {renderWeeklyForecastFromData(accuracyData.weekly_forecast_display)}
                                    
                                    {/* Accuracy Progress Bar */}
                                    <div className="bg-gradient-to-br from-blue-50 to-white border border-blue-200 rounded-lg p-4 mt-2">
                                      <div className="space-y-3">
                                        {/* Forecast Accuracy */}
                                        <div>
                                          <div className="flex items-center justify-between mb-1">
                                            <span className="text-sm font-semibold text-gray-700">Forecast Accuracy</span>
                                            <span className="text-sm font-bold text-gray-900">{accuracyData.accuracy_percentage}</span>
                                          </div>
                                          <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
                                            <div 
                                              className={`h-full ${getAccuracyColor(accuracyPercent)} transition-all duration-500 ease-out rounded-full flex items-center justify-end pr-1`}
                                              style={{ width: `${accuracyPercent}%` }}
                                            >
                                              <span className="text-[10px] text-white font-semibold drop-shadow">
                                                {accuracyPercent >= 15 ? accuracyData.accuracy_percentage : ''}
                                              </span>
                                            </div>
                                          </div>
                                          <p className="text-xs text-gray-500 mt-1">
                                            {accuracyData.accuracy_level === 'high' && 'High accuracy - Very reliable forecast'}
                                            {accuracyData.accuracy_level === 'medium' && 'Medium accuracy - Generally reliable'}
                                            {accuracyData.accuracy_level === 'low' && 'Low accuracy - Use with caution'}
                                          </p>
                                        </div>
                                        
                                        {/* Confidence Level */}
                                        <div>
                                          <div className="flex items-center justify-between mb-1">
                                            <span className="text-sm font-semibold text-gray-700">Confidence Level</span>
                                            <span className="text-sm font-bold text-gray-900">{accuracyData.confidence_percentage}</span>
                                          </div>
                                          <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
                                            <div 
                                              className={`h-full ${getConfidenceColor(confidencePercent)} transition-all duration-500 ease-out rounded-full flex items-center justify-end pr-1`}
                                              style={{ width: `${confidencePercent}%` }}
                                            >
                                              <span className="text-[10px] text-white font-semibold drop-shadow">
                                                {confidencePercent >= 15 ? accuracyData.confidence_percentage : ''}
                                              </span>
                                            </div>
                                          </div>
                                          <p className="text-xs text-gray-500 mt-1">
                                            Based on {accuracyData.patterns_analyzed} similar historical patterns
                                          </p>
                                        </div>
                                      </div>
                                    </div>
                                  </div>
                                )}
                              </>
                            )
                          }
                          
                          if (message.displayType === 'historical_days' && message.toolData.historical_days) {
                            const historicalData = message.toolData.historical_days
                            
                            return (
                              <>
                                {/* Show agent's summary */}
                                <p className="text-sm mb-4 whitespace-pre-wrap">{message.content}</p>
                                
                                {/* Show current weather card if available */}
                                {historicalData.current_weather_display && (() => {
                                  const weather = historicalData.current_weather_display
                                  const currentWeather = {
                                    temperature: weather.current?.temperature || 0,
                                    condition: weather.current?.condition || 'Unknown',
                                    humidity: weather.current?.humidity || null,
                                    windSpeed: weather.current?.wind_speed || null,
                                    pressure: weather.current?.pressure || null,
                                    location: weather.location || 'Unknown'
                                  }
                                  return renderCurrentWeather(currentWeather)
                                })()}
                                
                                {/* Show historical periods */}
                                {historicalData.historical_periods_display && (
                                  <div className="mt-4">
                                    <div className="grid grid-cols-3 gap-3">
                                      {historicalData.historical_periods_display.map((period: any, idx: number) => {
                                        const startDate = new Date(period.date_range.start)
                                        const endDate = new Date(period.date_range.end)
                                        const startStr = startDate.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
                                        const endStr = endDate.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
                                        
                                        return (
                                          <div 
                                            key={idx} 
                                            className="bg-gradient-to-br from-purple-50 to-white border border-purple-200 rounded-lg p-4 flex flex-col hover:shadow-md transition-shadow"
                                          >
                                            {/* Header */}
                                            <div className="text-center mb-3 border-b border-purple-100 pb-2">
                                              <div className="text-xs font-semibold text-purple-600 mb-1">
                                                Period {idx + 1}
                                              </div>
                                              <div className="text-xs text-gray-600 font-medium">
                                                {startStr}
                                              </div>
                                              <div className="text-xs text-gray-500">
                                                to {endStr}
                                              </div>
                                              <div className="text-xs font-bold text-purple-700 mt-1">
                                                {period.similarity_percentage} Similar
                                              </div>
                                            </div>
                                            
                                            {/* Weather Details */}
                                            <div className="space-y-2 text-xs">
                                              {/* Condition */}
                                              <div className="flex items-center justify-between">
                                                <span className="text-gray-600">Condition:</span>
                                                <span className="font-semibold text-gray-800">{period.conditions.dominant_condition}</span>
                                              </div>
                                              
                                              {/* Temperature */}
                                              <div className="flex items-center justify-between">
                                                <span className="text-gray-600">Avg Temp:</span>
                                                <span className="font-semibold text-gray-800">
                                                  {period.conditions.temperature.average}°C
                                                </span>
                                              </div>
                                              
                                              {/* Temp Trend */}
                                              <div className="flex items-center justify-between">
                                                <span className="text-gray-600">Trend:</span>
                                                <span className={`font-semibold ${
                                                  period.conditions.temperature.trend === 'rising' ? 'text-red-600' :
                                                  period.conditions.temperature.trend === 'falling' ? 'text-blue-600' :
                                                  'text-gray-600'
                                                }`}>
                                                  {period.conditions.temperature.trend === 'rising' ? '↑' :
                                                   period.conditions.temperature.trend === 'falling' ? '↓' : '→'}
                                                  {' '}{period.conditions.temperature.trend}
                                                </span>
                                              </div>
                                              
                                              {/* Precipitation */}
                                              <div className="flex items-center justify-between">
                                                <span className="text-gray-600">Rain:</span>
                                                <span className="font-semibold text-gray-800">
                                                  {period.conditions.precipitation.total_mm}mm
                                                  <span className="text-xs text-gray-500"> ({period.conditions.precipitation.hours_with_rain}h)</span>
                                                </span>
                                              </div>
                                              
                                              {/* Stability */}
                                              <div className="flex items-center justify-between">
                                                <span className="text-gray-600">Stability:</span>
                                                <span className={`font-semibold ${
                                                  period.weather_stability.description === 'stable' ? 'text-green-600' : 'text-orange-600'
                                                }`}>
                                                  {period.weather_stability.description}
                                                </span>
                                              </div>
                                            </div>
                                          </div>
                                        )
                                      })}
                                    </div>
                                  </div>
                                )}
                              </>
                            )
                          }
                        }
                        
                        // Priority 2: Fallback to text parsing for old messages without tool_data
                        if (message.displayType === 'weekly_forecast') {
                          // For old messages, just show the text
                          return <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                        }
                        
                        if (message.displayType === 'current_weather') {
                          // For old messages without tool_data, try to parse from text
                          const currentWeather = parseCurrentWeather(message.content)
                          if (currentWeather) {
                            return (
                              <>
                                <p className="text-sm mb-2 whitespace-pre-wrap">{message.content}</p>
                                {renderCurrentWeather(currentWeather)}
                              </>
                            )
                          }
                          // If parsing failed, just show text
                          return <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                        }
                        
                        // Default: just show the text (for plain messages or old messages without tool_data)
                        return <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                      })()}
                      <p className="text-xs text-gray-400 mt-2">
                        {message.timestamp.toLocaleTimeString()}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
          
          {isLoading && (
            <div className="flex justify-start">
              <div className="chat-message assistant">
                <div className="flex items-center space-x-3">
                  <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                    <Cloud className="w-4 h-4 text-primary-600" />
                  </div>
                  <div className="flex items-center space-x-2">
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary-500"></div>
                    <span className="text-sm text-gray-500">Analyzing weather data...</span>
                  </div>
                </div>
              </div>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="bg-white border-t border-gray-200 p-4">
          <div className="flex items-end space-x-4">
            <div className="flex-1">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask about weather forecasts, accuracy, or historical patterns..."
                className="w-full p-3 border border-gray-300 rounded-lg resize-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                rows={1}
                disabled={isLoading}
              />
            </div>
            <button
              onClick={handleSendMessage}
              disabled={!input.trim() || isLoading}
              className="bg-primary-500 text-white p-3 rounded-lg hover:bg-primary-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>
      
      {/* Co-pilot Kit Popup - Disabled for now */}
      {/* <CopilotPopup 
        instructions="You are a weather prediction AI agent. Help users understand weather forecasts, analyze historical patterns, and provide accuracy predictions for weather data."
        labels={{
          title: "Weather Prediction Agent",
          initial: "Ask me about weather forecasts, accuracy predictions, or historical weather patterns for any location.",
        }}
      /> */}
    </div>
  )
}
