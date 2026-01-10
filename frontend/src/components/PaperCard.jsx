import { ExternalLink, FileText, ChevronDown, ChevronUp } from 'lucide-react';
import { useState } from 'react';

export default function PaperCard({ paper, index }) {
  const [expanded, setExpanded] = useState(false);
  
  const year = paper.published?.slice(0, 4) || 'N/A';
  const authors = paper.authors?.slice(0, 3).join(', ') || 'Unknown';
  const hasMoreAuthors = paper.authors?.length > 3;
  
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2">
          {index && (
            <span className="text-xs font-bold bg-gray-800 text-white w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0">
              {index}
            </span>
          )}
          <h3 className="font-semibold text-gray-900 leading-tight">
            {paper.title}
          </h3>
        </div>
        <span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded whitespace-nowrap">
          {(paper.relevance_score * 100).toFixed(0)}% match
        </span>
      </div>
      
      {/* Meta */}
      <p className="text-sm text-gray-600 mt-1">
        {authors}{hasMoreAuthors && ' et al.'} • {year}
      </p>
      
      {/* Categories */}
      <div className="flex flex-wrap gap-1 mt-2">
        {paper.categories?.slice(0, 3).map(cat => (
          <span key={cat} className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
            {cat}
          </span>
        ))}
      </div>
      
      {/* Reasoning */}
      {paper.reasoning && (
        <p className="text-sm text-green-700 bg-green-50 px-2 py-1 rounded mt-2">
          {paper.reasoning}
        </p>
      )}
      
      {/* Abstract toggle */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700 mt-2"
      >
        {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        {expanded ? 'Hide' : 'Show'} abstract
      </button>
      
      {/* Abstract */}
      {expanded && (
        <p className="text-sm text-gray-600 mt-2 leading-relaxed">
          {paper.abstract}
        </p>
      )}
      
      {/* Links */}
      <div className="flex gap-3 mt-3 pt-3 border-t border-gray-100">
        <a
          href={paper.arxiv_url}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center gap-1 text-sm text-blue-600 hover:text-blue-800"
        >
          <ExternalLink size={14} />
          arXiv
        </a>
        {paper.pdf_url && (
          <a
            href={paper.pdf_url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 text-sm text-blue-600 hover:text-blue-800"
          >
            <FileText size={14} />
            PDF
          </a>
        )}
      </div>
    </div>
  );
}