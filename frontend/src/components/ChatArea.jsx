import React, { useState, useRef, useEffect } from 'react';
import { Menu, Send, Database, Sparkles } from 'lucide-react';
import ChatMessage from './ChatMessage';

function ChatArea({ 
  messages, 
  loading, 
  onSendMessage, 
  sidebarOpen,
  onToggleSidebar 
}) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Focus input on mount
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !loading) {
      onSendMessage(input);
      setInput('');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const exampleQueries = [
    "How many active customers do we have?",
    "What are the top 5 plans by subscribers?",
    "Show total revenue by month",
    "Which customers have the highest data usage?",
    "List high priority support tickets",
    "What is the average call duration?"
  ];

  return (
    <div className="flex-1 flex flex-col h-full">
      {/* Header */}
      <header className="h-14 flex items-center px-4 border-b border-chat-border bg-chat-bg">
        {!sidebarOpen && (
          <button
            onClick={onToggleSidebar}
            className="p-2 hover:bg-chat-hover rounded-lg transition-colors mr-2"
          >
            <Menu size={20} className="text-chat-text" />
          </button>
        )}
        <div className="flex items-center gap-2">
          <Database size={20} className="text-chat-accent" />
          <h1 className="text-lg font-semibold text-chat-text">SQL Assistant</h1>
        </div>
      </header>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          // Welcome Screen
          <div className="h-full flex flex-col items-center justify-center px-4">
            <div className="max-w-2xl w-full text-center mb-8">
              <div className="inline-flex items-center justify-center w-16 h-16 rounded-full 
                            bg-chat-accent/10 mb-6">
                <Sparkles size={32} className="text-chat-accent" />
              </div>
              <h2 className="text-2xl font-semibold text-chat-text mb-2">
                Welcome to SQL Assistant
              </h2>
              <p className="text-chat-text-secondary">
                Ask questions about your telecom data in natural language
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-w-2xl w-full">
              {exampleQueries.map((query, index) => (
                <button
                  key={index}
                  onClick={() => {
                    setInput(query);
                    inputRef.current?.focus();
                  }}
                  className="p-4 text-left rounded-xl border border-chat-border 
                           hover:bg-chat-hover transition-colors group"
                >
                  <p className="text-sm text-chat-text group-hover:text-chat-accent transition-colors">
                    {query}
                  </p>
                </button>
              ))}
            </div>
          </div>
        ) : (
          // Chat Messages
          <div className="py-4">
            {messages.map((message, index) => (
              <ChatMessage 
                key={message.id || index} 
                message={message}
                isLast={index === messages.length - 1}
              />
            ))}
            
            {/* Loading indicator */}
            {loading && (
              <div className="py-6 px-4 md:px-8 bg-chat-assistant animate-fade-in">
                <div className="max-w-3xl mx-auto flex gap-4">
                  <div className="w-8 h-8 rounded-full bg-chat-accent flex items-center justify-center flex-shrink-0">
                    <Database size={16} className="text-white" />
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-2 text-chat-text">
                      <span>Thinking</span>
                      <span className="loading-dots"></span>
                    </div>
                  </div>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input Area */}
      <div className="p-4 border-t border-chat-border bg-chat-bg">
        <form onSubmit={handleSubmit} className="max-w-3xl mx-auto">
          <div className="relative flex items-center">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about your data..."
              disabled={loading}
              rows={1}
              className="w-full px-4 py-3 pr-12 rounded-xl bg-chat-hover border border-chat-border
                       text-chat-text placeholder-chat-text-secondary resize-none
                       focus:outline-none focus:border-chat-accent focus:ring-1 focus:ring-chat-accent
                       disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ minHeight: '48px', maxHeight: '200px' }}
            />
            <button
              type="submit"
              disabled={!input.trim() || loading}
              className="absolute right-2 p-2 rounded-lg bg-chat-accent text-white
                       hover:bg-chat-accent/80 transition-colors
                       disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Send size={18} />
            </button>
          </div>
          <p className="text-xs text-chat-text-secondary text-center mt-2">
            Press Enter to send, Shift+Enter for new line
          </p>
        </form>
      </div>
    </div>
  );
}

export default ChatArea;
