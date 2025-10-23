import React, { useState, useEffect, useRef } from "react";
import { Send, Bot, User, Loader2, CheckCircle, XCircle, AlertCircle } from "lucide-react";
import { v4 as uuidv4 } from "uuid";

const BrowserAgentDemo = () => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [wsConnected, setWsConnected] = useState(false); // <-- added
  const messagesEndRef = useRef(null);
  const wsRef = useRef(null);

  // Generate a unique session_id per client
  const sessionId = useRef(uuidv4());

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Connect to WebSocket on mount
  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/${sessionId.current}`);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log("WebSocket connected");
      setWsConnected(true); // <-- mark connection ready
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      let msg;
      if (data.type === 'user' || data.type === 'agent' || data.type === 'system') {
        msg = {
          type: data.type === 'system' ? 'agent' : data.type,
          content: data.content,
          timestamp: new Date(data.timestamp)
        };
      } else if (data.type === 'action') {
        msg = {
          ...data,
          timestamp: new Date(data.timestamp)
        };
      } else if (data.type === 'error') {
        msg = {
          type: 'agent',
          content: `Error: ${data.content}`,
          timestamp: new Date()
        };
      }

      if (msg) setMessages(prev => [...prev, msg]);
      setIsProcessing(false);
    };

    ws.onclose = () => console.log("WebSocket disconnected");
    ws.onerror = (err) => console.error("WebSocket error", err);

    return () => ws.close();
  }, []);

  // Send user message only if WebSocket is connected
  const handleSend = () => {
    if (input.trim() && wsRef.current && wsConnected) {
      setIsProcessing(true);
      wsRef.current.send(JSON.stringify({ message: input }));
      setInput('');
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed': return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'in_progress': return <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />;
      case 'failed': return <XCircle className="w-4 h-4 text-red-500" />;
      default: return <AlertCircle className="w-4 h-4 text-yellow-500" />;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'bg-green-100 border-green-300';
      case 'in_progress': return 'bg-blue-100 border-blue-300';
      case 'failed': return 'bg-red-100 border-red-300';
      default: return 'bg-yellow-100 border-yellow-300';
    }
  };

  const renderMessage = (msg, index) => {
    if (msg.type === 'user') {
      return (
        <div key={index} className="flex justify-end mb-4">
          <div className="flex items-start gap-2 max-w-2xl">
            <div className="bg-blue-600 text-white rounded-lg px-4 py-2 shadow">
              <p className="text-sm">{msg.content}</p>
            </div>
            <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0">
              <User className="w-5 h-5 text-white" />
            </div>
          </div>
        </div>
      );
    }

    if (msg.type === 'agent') {
      return (
        <div key={index} className="flex justify-start mb-4">
          <div className="flex items-start gap-2 max-w-2xl">
            <div className="w-8 h-8 rounded-full bg-purple-600 flex items-center justify-center flex-shrink-0">
              <Bot className="w-5 h-5 text-white" />
            </div>
            <div className="bg-gray-100 rounded-lg px-4 py-2 shadow">
              <p className="text-sm text-gray-800">{msg.content}</p>
            </div>
          </div>
        </div>
      );
    }

    if (msg.type === 'action') {
      return (
        <div key={index} className="flex justify-start mb-3">
          <div className="flex items-start gap-2 max-w-2xl w-full">
            <div className="w-8 h-8 flex items-center justify-center flex-shrink-0">
              {getStatusIcon(msg.status)}
            </div>
            <div className={`border rounded-lg px-4 py-3 shadow-sm flex-1 ${getStatusColor(msg.status)}`}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-gray-700 uppercase tracking-wide">{msg.action}</span>
                <span className={`text-xs px-2 py-0.5 rounded-full ${
                  msg.status === 'completed' ? 'bg-green-200 text-green-800' :
                  msg.status === 'in_progress' ? 'bg-blue-200 text-blue-800' :
                  'bg-red-200 text-red-800'
                }`}>
                  {msg.status}
                </span>
              </div>
              <p className="text-sm text-gray-700 mb-1">
                <span className="font-medium">Target:</span> <code className="bg-white px-1 rounded text-xs">{msg.target}</code>
              </p>
              {msg.value && <p className="text-sm text-gray-700 mb-1"><span className="font-medium">Value:</span> {msg.value}</p>}
              {msg.result && (
                <div className="mt-2 bg-white rounded p-2">
                  <p className="text-xs font-medium text-gray-600 mb-2">Extracted {msg.result.count} items:</p>
                  {msg.result.items.map((item, i) => (
                    <div key={i} className="text-xs text-gray-700 mb-1 pb-1 border-b last:border-b-0">
                      <span className="font-medium">{item.name}</span> • {item.price} • {item.rating}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      );
    }

    return null;
  };

  return (
    <div className="flex flex-col h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <div className="bg-white shadow-md px-6 py-4 border-b">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-gradient-to-br from-purple-600 to-blue-600 flex items-center justify-center">
            <Bot className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-800">Browser Control Agent</h1>
            <p className="text-xs text-gray-500">Natural language browser automation</p>
          </div>
        </div>
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-6 py-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-20 h-20 rounded-full bg-gradient-to-br from-purple-100 to-blue-100 flex items-center justify-center mb-4">
              <Bot className="w-10 h-10 text-purple-600" />
            </div>
            <h2 className="text-xl font-semibold text-gray-700 mb-2">Welcome to Browser Agent</h2>
            <p className="text-gray-500 max-w-md mb-6">
              Tell me what you'd like to do. I can search products, fill forms, find places, and more.
            </p>
          </div>
        ) : (
          <>
            {messages.map(renderMessage)}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Input Area */}
      <div className="bg-white border-t px-6 py-4 shadow-lg">
        <div className="flex gap-2 max-w-4xl mx-auto">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Tell me what you'd like to do..."
            disabled={isProcessing || !wsConnected}
            className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500 disabled:bg-gray-100 disabled:cursor-not-allowed"
          />
          <button
            onClick={handleSend}
            disabled={isProcessing || !input.trim() || !wsConnected}
            className="px-6 py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-lg hover:from-purple-700 hover:to-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center gap-2 font-medium"
          >
            {isProcessing ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
            Send
          </button>
        </div>
                {isProcessing && (
          <p className="text-xs text-gray-500 text-center mt-2">
            Processing your request...
          </p>
        )}
      </div>
    </div>
  );
};

export default BrowserAgentDemo;

