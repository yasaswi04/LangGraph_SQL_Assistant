import React, { useState } from 'react';
import { ChevronDown, ChevronUp, Download } from 'lucide-react';

function ResultsTable({ results, columns }) {
  const [sortColumn, setSortColumn] = useState(null);
  const [sortDirection, setSortDirection] = useState('asc');
  const [showAll, setShowAll] = useState(false);

  if (!results || results.length === 0) {
    return (
      <div className="text-chat-text-secondary text-sm italic">
        No results returned
      </div>
    );
  }

  // Get columns from first result if not provided
  const tableColumns = columns && columns.length > 0 
    ? columns 
    : Object.keys(results[0] || {});

  // Sort results
  const sortedResults = [...results].sort((a, b) => {
    if (!sortColumn) return 0;
    
    const aVal = a[sortColumn];
    const bVal = b[sortColumn];
    
    if (aVal === null || aVal === undefined) return 1;
    if (bVal === null || bVal === undefined) return -1;
    
    if (typeof aVal === 'number' && typeof bVal === 'number') {
      return sortDirection === 'asc' ? aVal - bVal : bVal - aVal;
    }
    
    const aStr = String(aVal).toLowerCase();
    const bStr = String(bVal).toLowerCase();
    
    if (sortDirection === 'asc') {
      return aStr.localeCompare(bStr);
    }
    return bStr.localeCompare(aStr);
  });

  // Limit displayed results
  const displayedResults = showAll ? sortedResults : sortedResults.slice(0, 10);
  const hasMore = results.length > 10;

  const handleSort = (column) => {
    if (sortColumn === column) {
      setSortDirection(prev => prev === 'asc' ? 'desc' : 'asc');
    } else {
      setSortColumn(column);
      setSortDirection('asc');
    }
  };

  const handleDownload = () => {
    // Create CSV content
    const headers = tableColumns.join(',');
    const rows = results.map(row => 
      tableColumns.map(col => {
        const val = row[col];
        // Escape values with commas or quotes
        if (typeof val === 'string' && (val.includes(',') || val.includes('"'))) {
          return `"${val.replace(/"/g, '""')}"`;
        }
        return val ?? '';
      }).join(',')
    );
    const csv = [headers, ...rows].join('\n');
    
    // Download
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'query_results.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const formatValue = (value) => {
    if (value === null || value === undefined) {
      return <span className="text-chat-text-secondary italic">null</span>;
    }
    if (typeof value === 'boolean') {
      return value ? 'true' : 'false';
    }
    if (typeof value === 'number') {
      return value.toLocaleString();
    }
    // Truncate long strings
    const str = String(value);
    if (str.length > 50) {
      return str.slice(0, 50) + '...';
    }
    return str;
  };

  return (
    <div className="rounded-lg border border-chat-border overflow-hidden">
      {/* Toolbar */}
      <div className="flex items-center justify-between px-3 py-2 bg-chat-hover border-b border-chat-border">
        <span className="text-xs text-chat-text-secondary">
          {results.length} row{results.length !== 1 ? 's' : ''}
        </span>
        <button
          onClick={handleDownload}
          className="flex items-center gap-1 text-xs text-chat-text-secondary 
                   hover:text-chat-text transition-colors"
        >
          <Download size={14} />
          <span>Export CSV</span>
        </button>
      </div>

      {/* Table */}
      <div className="overflow-x-auto max-h-80">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-chat-hover">
            <tr>
              {tableColumns.map((column) => (
                <th
                  key={column}
                  onClick={() => handleSort(column)}
                  className="px-4 py-2 text-left text-chat-text font-medium cursor-pointer 
                           hover:bg-chat-border/30 transition-colors select-none"
                >
                  <div className="flex items-center gap-1">
                    <span>{column}</span>
                    {sortColumn === column && (
                      sortDirection === 'asc' 
                        ? <ChevronUp size={14} /> 
                        : <ChevronDown size={14} />
                    )}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {displayedResults.map((row, rowIndex) => (
              <tr 
                key={rowIndex}
                className="border-t border-chat-border/50 hover:bg-chat-hover/30"
              >
                {tableColumns.map((column) => (
                  <td key={column} className="px-4 py-2 text-chat-text">
                    {formatValue(row[column])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Show more */}
      {hasMore && (
        <div className="px-3 py-2 border-t border-chat-border bg-chat-hover">
          <button
            onClick={() => setShowAll(!showAll)}
            className="text-xs text-chat-accent hover:underline"
          >
            {showAll 
              ? 'Show less' 
              : `Show all ${results.length} rows`
            }
          </button>
        </div>
      )}
    </div>
  );
}

export default ResultsTable;
