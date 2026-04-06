import React, { useState } from 'react';
import { Copy, Check } from 'lucide-react';

function SQLBlock({ sql }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(sql);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  // Simple SQL syntax highlighting
  const highlightSQL = (code) => {
    const keywords = [
      'SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER',
      'ON', 'AND', 'OR', 'NOT', 'IN', 'IS', 'NULL', 'AS', 'ORDER', 'BY',
      'GROUP', 'HAVING', 'LIMIT', 'OFFSET', 'UNION', 'ALL', 'DISTINCT',
      'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'CASE', 'WHEN', 'THEN', 'ELSE',
      'END', 'ASC', 'DESC', 'LIKE', 'BETWEEN', 'EXISTS', 'COALESCE'
    ];
    
    let result = code;
    
    // Highlight keywords
    keywords.forEach(keyword => {
      const regex = new RegExp(`\\b(${keyword})\\b`, 'gi');
      result = result.replace(regex, `<span class="text-purple-400 font-medium">$1</span>`);
    });
    
    // Highlight strings
    result = result.replace(/'([^']*)'/g, `<span class="text-green-400">'$1'</span>`);
    
    // Highlight numbers
    result = result.replace(/\b(\d+)\b/g, `<span class="text-orange-400">$1</span>`);
    
    return result;
  };

  return (
    <div className="relative group">
      <pre className="bg-[#1E1E1E] rounded-lg p-4 overflow-x-auto">
        <code 
          className="text-sm text-gray-300 font-mono"
          dangerouslySetInnerHTML={{ __html: highlightSQL(sql) }}
        />
      </pre>
      
      <button
        onClick={handleCopy}
        className="absolute top-2 right-2 p-2 rounded-md bg-gray-700/50 
                 opacity-0 group-hover:opacity-100 transition-opacity
                 hover:bg-gray-600/50"
        title="Copy to clipboard"
      >
        {copied ? (
          <Check size={16} className="text-green-400" />
        ) : (
          <Copy size={16} className="text-gray-400" />
        )}
      </button>
    </div>
  );
}

export default SQLBlock;
