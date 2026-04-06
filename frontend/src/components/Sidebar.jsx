import React, { useState } from 'react';
import { 
  MessageSquarePlus, 
  MessageSquare, 
  Trash2, 
  Database,
  ChevronDown,
  ChevronRight,
  Table
} from 'lucide-react';

function Sidebar({ 
  isOpen, 
  conversations, 
  currentConversation,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  tables,
  metadata 
}) {
  const [expandedTable, setExpandedTable] = useState(null);
  const [showTables, setShowTables] = useState(false);

  if (!isOpen) return null;

  const formatDate = (dateStr) => {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const now = new Date();
    const diff = now - date;
    
    if (diff < 86400000) { // Less than 24 hours
      return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } else if (diff < 604800000) { // Less than 7 days
      return date.toLocaleDateString([], { weekday: 'short' });
    }
    return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
  };

  return (
    <div className="w-64 h-full bg-chat-sidebar flex flex-col border-r border-chat-border">
      {/* Header */}
      <div className="p-4">
        <button
          onClick={onNewChat}
          className="w-full flex items-center gap-3 px-4 py-3 rounded-lg border border-chat-border 
                     hover:bg-chat-hover transition-colors text-chat-text"
        >
          <MessageSquarePlus size={18} />
          <span className="font-medium">New Chat</span>
        </button>
      </div>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto px-2">
        <div className="text-xs font-semibold text-chat-text-secondary uppercase tracking-wider px-3 py-2">
          Recent Chats
        </div>
        
        <div className="space-y-1">
          {conversations.map((conv) => (
            <div
              key={conv.conversation_id}
              className={`group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer
                         transition-colors ${
                           currentConversation === conv.conversation_id
                             ? 'bg-chat-hover'
                             : 'hover:bg-chat-hover/50'
                         }`}
              onClick={() => onSelectConversation(conv.conversation_id)}
            >
              <MessageSquare size={16} className="text-chat-text-secondary flex-shrink-0" />
              <div className="flex-1 min-w-0">
                <div className="text-sm text-chat-text truncate">
                  {conv.title || 'New Chat'}
                </div>
                <div className="text-xs text-chat-text-secondary">
                  {formatDate(conv.updated_at)}
                </div>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onDeleteConversation(conv.conversation_id);
                }}
                className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-500/20 
                           rounded transition-all"
              >
                <Trash2 size={14} className="text-chat-text-secondary hover:text-red-400" />
              </button>
            </div>
          ))}
          
          {conversations.length === 0 && (
            <div className="text-sm text-chat-text-secondary text-center py-8">
              No conversations yet
            </div>
          )}
        </div>
      </div>

      {/* Database Schema Section */}
      <div className="border-t border-chat-border">
        <button
          onClick={() => setShowTables(!showTables)}
          className="w-full flex items-center gap-2 px-4 py-3 text-chat-text-secondary 
                     hover:bg-chat-hover transition-colors"
        >
          <Database size={16} />
          <span className="text-sm font-medium flex-1 text-left">Database Schema</span>
          {showTables ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </button>
        
        {showTables && (
          <div className="max-h-48 overflow-y-auto pb-2">
            {tables.slice(0, 10).map((table) => (
              <div key={table} className="px-2">
                <button
                  onClick={() => setExpandedTable(expandedTable === table ? null : table)}
                  className="w-full flex items-center gap-2 px-3 py-1.5 text-sm text-chat-text 
                             hover:bg-chat-hover rounded transition-colors"
                >
                  <Table size={14} className="text-chat-accent" />
                  <span className="truncate flex-1 text-left">{table}</span>
                  {expandedTable === table ? 
                    <ChevronDown size={14} /> : 
                    <ChevronRight size={14} />
                  }
                </button>
                
                {expandedTable === table && metadata[table] && (
                  <div className="ml-6 py-1 text-xs text-chat-text-secondary">
                    {metadata[table].description?.slice(0, 100)}...
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-chat-border">
        <div className="text-xs text-chat-text-secondary text-center">
          SQL Assistant v1.0
        </div>
      </div>
    </div>
  );
}

export default Sidebar;
