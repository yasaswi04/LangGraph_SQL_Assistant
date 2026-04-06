import React, { useState, useEffect } from 'react';
import { Clock, Wrench, Cpu, ArrowRight, AlertCircle } from 'lucide-react';
import api from '../api';

function TracePanel({ traceId }) {
  const [trace, setTrace] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadTrace();
  }, [traceId]);

  const loadTrace = async () => {
    try {
      setLoading(true);
      const data = await api.getTrace(traceId);
      setTrace(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-[#1a1a2e] rounded-lg p-4 animate-pulse">
        <div className="h-4 bg-chat-border rounded w-32 mb-3"></div>
        <div className="h-3 bg-chat-border rounded w-48"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-[#1a1a2e] rounded-lg p-4 text-red-400 flex items-center gap-2">
        <AlertCircle size={16} />
        <span className="text-sm">Failed to load trace: {error}</span>
      </div>
    );
  }

  if (!trace) {
    return (
      <div className="bg-[#1a1a2e] rounded-lg p-4 text-chat-text-secondary text-sm">
        No trace data available
      </div>
    );
  }

  const formatDuration = (ms) => {
    if (!ms) return 'N/A';
    if (ms < 1000) return `${Math.round(ms)}ms`;
    return `${(ms / 1000).toFixed(2)}s`;
  };

  return (
    <div className="bg-[#1a1a2e] rounded-lg p-4 space-y-4">
      {/* Metrics */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-chat-border/20 rounded-lg p-3">
          <div className="flex items-center gap-2 text-chat-text-secondary mb-1">
            <Clock size={14} />
            <span className="text-xs">Duration</span>
          </div>
          <div className="text-lg font-semibold text-chat-text">
            {formatDuration(trace.total_duration_ms)}
          </div>
        </div>
        
        <div className="bg-chat-border/20 rounded-lg p-3">
          <div className="flex items-center gap-2 text-chat-text-secondary mb-1">
            <Wrench size={14} />
            <span className="text-xs">Tool Calls</span>
          </div>
          <div className="text-lg font-semibold text-chat-text">
            {trace.tool_calls?.length || 0}
          </div>
        </div>
        
        <div className="bg-chat-border/20 rounded-lg p-3">
          <div className="flex items-center gap-2 text-chat-text-secondary mb-1">
            <Cpu size={14} />
            <span className="text-xs">LLM Calls</span>
          </div>
          <div className="text-lg font-semibold text-chat-text">
            {trace.llm_calls?.length || 0}
          </div>
        </div>
      </div>

      {/* Nodes Flow */}
      {trace.nodes_visited && trace.nodes_visited.length > 0 && (
        <div>
          <div className="text-xs font-medium text-chat-text-secondary mb-2">
            Execution Flow
          </div>
          <div className="flex items-center flex-wrap gap-1">
            {trace.nodes_visited.map((node, idx) => (
              <React.Fragment key={idx}>
                <span className="px-2 py-1 bg-chat-accent/20 text-chat-accent text-xs rounded">
                  {node}
                </span>
                {idx < trace.nodes_visited.length - 1 && (
                  <ArrowRight size={12} className="text-chat-text-secondary" />
                )}
              </React.Fragment>
            ))}
          </div>
        </div>
      )}

      {/* Tool Calls */}
      {trace.tool_calls && trace.tool_calls.length > 0 && (
        <div>
          <div className="text-xs font-medium text-chat-text-secondary mb-2">
            Tool Calls
          </div>
          <div className="space-y-2">
            {trace.tool_calls.map((tc, idx) => (
              <div 
                key={idx}
                className="flex items-center justify-between bg-chat-border/20 rounded px-3 py-2"
              >
                <div className="flex items-center gap-2">
                  <Wrench size={12} className="text-chat-accent" />
                  <span className="text-sm text-chat-text font-mono">
                    {tc.tool_name}
                  </span>
                </div>
                <span className="text-xs text-chat-text-secondary">
                  {formatDuration(tc.duration_ms)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tokens */}
      {(trace.prompt_tokens > 0 || trace.completion_tokens > 0) && (
        <div className="text-xs text-chat-text-secondary">
          Tokens: {trace.prompt_tokens || 0} prompt + {trace.completion_tokens || 0} completion 
          = {trace.total_tokens || 0} total
        </div>
      )}

      {/* Errors */}
      {trace.errors && trace.errors.length > 0 && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3">
          <div className="flex items-center gap-2 text-red-400 mb-1">
            <AlertCircle size={14} />
            <span className="text-xs font-medium">Errors</span>
          </div>
          {trace.errors.map((err, idx) => (
            <div key={idx} className="text-sm text-red-300">{err}</div>
          ))}
        </div>
      )}
    </div>
  );
}

export default TracePanel;
