import { useState, useRef, useEffect } from 'react';
import { Send, Loader2, ArrowLeft, Search } from 'lucide-react';
import ChatMessage from './ChatMessage';
import PaperCard from './PaperCard';
import * as api from '../api/client';

export default function Chat({ onBack }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState(null); // 'clarifying' | 'searching' | 'chatting'
  const [papers, setPapers] = useState([]);
  const messagesEndRef = useRef(null);
  
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };
  
  useEffect(() => {
    scrollToBottom();
  }, [messages]);
  
  const addMessage = (role, content, type = 'text') => {
    setMessages(prev => [...prev, { role, content, type, id: Date.now() }]);
  };
  
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    
    const userMessage = input.trim();
    setInput('');
    addMessage('user', userMessage);
    setLoading(true);
    
    try {
      if (status === 'chatting') {
        // Continue chatting about papers
        const res = await api.chat(userMessage);
        addMessage('assistant', res.response, 'markdown');
      } else if (status === 'clarifying') {
        // Continue conversation for query clarification
        const res = await api.continueConversation(userMessage);
        handleQueryResponse(res);
      } else {
        // Start new conversation
        const res = await api.startConversation(userMessage);
        handleQueryResponse(res);
      }
    } catch (err) {
      addMessage('assistant', `Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };
  
  const handleQueryResponse = async (res) => {
    if (res.status === 'needs_clarification') {
      addMessage('assistant', res.message);
      setStatus('clarifying');
    } else if (res.status === 'ready') {
      addMessage('assistant', `${res.message} Searching...`);
      setStatus('searching');
      
      // Execute search
      try {
        const searchRes = await api.executeSearch(10);
        setPapers(searchRes.papers || []);
        addMessage('assistant', searchRes.response, 'markdown');
        setStatus('chatting'); // Now in chat mode
      } catch (err) {
        addMessage('assistant', `Search failed: ${err.message}`);
        setStatus(null);
      }
    }
  };
  
  const handleNewSearch = async () => {
    await api.cancelConversation();
    setMessages([]);
    setPapers([]);
    setStatus(null);
  };
  
  return (
    <div className="flex h-screen bg-gray-50">
      {/* Chat Panel */}
      <div className="flex-1 flex flex-col max-w-3xl mx-auto w-full">
        {/* Header */}
        <header className="bg-white border-b px-4 py-3 flex items-center gap-3">
          <button onClick={onBack} className="p-1 hover:bg-gray-100 rounded">
            <ArrowLeft size={20} />
          </button>
          <div>
            <h1 className="font-semibold text-gray-900">Research Assistant</h1>
            <p className="text-xs text-gray-500">
              {status === 'chatting' ? 'Ask me anything about these papers' : 'Search for academic papers'}
            </p>
          </div>
          <div className="ml-auto flex gap-2">
            {status && (
              <button
                onClick={handleNewSearch}
                className="text-sm text-blue-600 hover:text-blue-800"
              >
                New Search
              </button>
            )}
          </div>
        </header>
        
        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && (
            <div className="text-center text-gray-500 mt-20">
              <Search size={48} className="mx-auto mb-4 text-gray-300" />
              <p className="font-medium">What would you like to research?</p>
              <p className="text-sm mt-1">Try: "efficient transformers for vision"</p>
            </div>
          )}
          
          {messages.map((msg) => (
            <ChatMessage key={msg.id} message={msg} />
          ))}
          
          {loading && (
            <div className="flex items-center gap-2 text-gray-500">
              <Loader2 size={16} className="animate-spin" />
              <span className="text-sm">Thinking...</span>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>
        
        {/* Input */}
        <form onSubmit={handleSubmit} className="p-4 bg-white border-t">
          <div className="flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                status === 'chatting' 
                  ? 'Ask about the papers... (e.g., "Compare papers 1 and 3")' 
                  : 'Type your research query...'
              }
              disabled={loading}
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Send size={20} />
            </button>
          </div>
          {status === 'chatting' && (
            <p className="text-xs text-gray-500 mt-2">
              💡 Ask questions like "Explain paper 2's methodology" or "Which paper is best for beginners?"
            </p>
          )}
        </form>
      </div>
      
      {/* Papers Panel */}
      {papers.length > 0 && (
        <div className="w-96 border-l bg-white overflow-y-auto hidden lg:block">
          <div className="p-4 border-b sticky top-0 bg-white">
            <h2 className="font-semibold text-gray-900">
              Found Papers ({papers.length})
            </h2>
            <p className="text-xs text-gray-500 mt-1">
              Reference these in your questions
            </p>
          </div>
          <div className="p-4 space-y-4">
            {papers.map((paper, i) => (
              <PaperCard key={paper.id || i} paper={paper} index={i + 1} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}