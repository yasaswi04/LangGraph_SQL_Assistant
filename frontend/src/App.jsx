import React, { useState, useEffect, useRef } from 'react';
import Sidebar from './components/Sidebar';
import ChatArea from './components/ChatArea';
import api from './api';

function App() {
  const [conversations, setConversations] = useState([]);
  const [currentConversation, setCurrentConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [tables, setTables] = useState([]);
  const [metadata, setMetadata] = useState({});

  // Load conversations and metadata on mount
  useEffect(() => {
    loadConversations();
    loadMetadata();
  }, []);

  const loadConversations = async () => {
    try {
      const convs = await api.listConversations();
      setConversations(convs);
    } catch (error) {
      console.error('Failed to load conversations:', error);
    }
  };

  const loadMetadata = async () => {
    try {
      const [tablesData, metaData] = await Promise.all([
        api.getTables(),
        api.getAllMetadata()
      ]);
      setTables(tablesData.tables || []);
      setMetadata(metaData || {});
    } catch (error) {
      console.error('Failed to load metadata:', error);
    }
  };

  const handleNewChat = async () => {
    try {
      const newConv = await api.createConversation();
      setCurrentConversation(newConv.conversation_id);
      setMessages([]);
      await loadConversations();
    } catch (error) {
      console.error('Failed to create conversation:', error);
    }
  };

  const handleSelectConversation = async (conversationId) => {
    try {
      const conv = await api.getConversation(conversationId);
      setCurrentConversation(conversationId);
      
      // Convert messages to display format
      const displayMessages = (conv.messages || []).map(msg => ({
        id: msg.message_id,
        role: msg.role,
        content: msg.content,
        sql: msg.sql_query,
        results: msg.query_results,
        rowCount: msg.row_count,
        traceId: msg.trace_id,
        timestamp: msg.timestamp
      }));
      
      setMessages(displayMessages);
    } catch (error) {
      console.error('Failed to load conversation:', error);
    }
  };

  const handleDeleteConversation = async (conversationId) => {
    try {
      await api.deleteConversation(conversationId);
      if (currentConversation === conversationId) {
        setCurrentConversation(null);
        setMessages([]);
      }
      await loadConversations();
    } catch (error) {
      console.error('Failed to delete conversation:', error);
    }
  };

  const handleSendMessage = async (query) => {
    if (!query.trim() || loading) return;

    // Create conversation if needed
    let convId = currentConversation;
    if (!convId) {
      try {
        const newConv = await api.createConversation();
        convId = newConv.conversation_id;
        setCurrentConversation(convId);
      } catch (error) {
        console.error('Failed to create conversation:', error);
        return;
      }
    }

    // Add user message immediately
    const userMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: query,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, userMessage]);
    setLoading(true);

    try {
      const result = await api.sendQuery(query, convId);
      
      // Add assistant message
      const assistantMessage = {
        id: result.message_id || `assistant-${Date.now()}`,
        role: 'assistant',
        content: result.analysis || '',
        sql: result.sql,
        results: result.results,
        columns: result.columns,
        rowCount: result.row_count,
        traceId: result.message_id,
        error: result.error,
        timestamp: new Date().toISOString()
      };
      
      setMessages(prev => [...prev, assistantMessage]);
      await loadConversations(); // Refresh sidebar
      
    } catch (error) {
      const errorMessage = {
        id: `error-${Date.now()}`,
        role: 'assistant',
        content: `Sorry, I encountered an error: ${error.message}`,
        error: true,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-chat-bg">
      {/* Sidebar */}
      <Sidebar
        isOpen={sidebarOpen}
        onToggle={() => setSidebarOpen(!sidebarOpen)}
        conversations={conversations}
        currentConversation={currentConversation}
        onNewChat={handleNewChat}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={handleDeleteConversation}
        tables={tables}
        metadata={metadata}
      />

      {/* Main Chat Area */}
      <ChatArea
        messages={messages}
        loading={loading}
        onSendMessage={handleSendMessage}
        sidebarOpen={sidebarOpen}
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
      />
    </div>
  );
}

export default App;
