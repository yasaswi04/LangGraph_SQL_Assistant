import React, { useState } from 'react';
import { User, Database, ChevronDown, ChevronUp, Clock, Wrench, Cpu } from 'lucide-react';
import SQLBlock from './SQLBlock';
import ResultsTable from './ResultsTable';
import TracePanel from './TracePanel';

function ChatMessage({ message, isLast }) {
  const [showTrace, setShowTrace] = useState(false);
  
  const isUser = message.role === 'user';
  const isError = message.error;

  return (
    <div 
      className={`py-6 px-4 md:px-8 animate-fade-in ${
        isUser ? 'bg-chat-user' : 'bg-chat-assistant'
      }`}
    >
      <div className="max-w-3xl mx-auto flex gap-4">
        {/* Avatar */}
        <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
          isUser 
            ? 'bg-blue-500' 
            : isError 
              ? 'bg-red-500' 
              : 'bg-chat-accent'
        }`}>
          {isUser ? (
            <User size={16} className="text-white" />
          ) : (
            <Database size={16} className="text-white" />
          )}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          {/* Role label */}
          <div className={`text-sm font-medium mb-2 ${
            isUser ? 'text-blue-400' : 'text-chat-accent'
          }`}>
            {isUser ? 'You' : 'SQL Assistant'}
          </div>

          {/* User message */}
          {isUser && (
            <p className="text-chat-text whitespace-pre-wrap">{message.content}</p>
          )}

          {/* Assistant message */}
          {!isUser && (
            <div className="space-y-4">
              {/* SQL Query */}
              {message.sql && (
                <div>
                  <div className="text-sm font-medium text-chat-text-secondary mb-2">
                    Generated SQL
                  </div>
                  <SQLBlock sql={message.sql} />
                </div>
              )}

              {/* Results Table */}
              {message.results && message.results.length > 0 && (
                <div>
                  <div className="text-sm font-medium text-chat-text-secondary mb-2">
                    Results ({message.rowCount || message.results.length} rows)
                  </div>
                  <ResultsTable 
                    results={message.results} 
                    columns={message.columns}
                  />
                </div>
              )}

              {/* Analysis */}
              {message.content && (
                <div>
                  <div className="text-sm font-medium text-chat-text-secondary mb-2">
                    Analysis
                  </div>
                  <div className="text-chat-text prose prose-invert max-w-none">
                    {message.content.split('\n').map((paragraph, idx) => (
                      <p key={idx} className="mb-2">{paragraph}</p>
                    ))}
                  </div>
                </div>
              )}

              {/* Trace Toggle */}
              {message.traceId && (
                <div className="pt-2">
                  <button
                    onClick={() => setShowTrace(!showTrace)}
                    className="flex items-center gap-2 text-xs text-chat-text-secondary 
                             hover:text-chat-text transition-colors"
                  >
                    <Wrench size={14} />
                    <span>Debug Trace</span>
                    {showTrace ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                  </button>
                  
                  {showTrace && (
                    <div className="mt-3">
                      <TracePanel traceId={message.traceId} />
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default ChatMessage;
