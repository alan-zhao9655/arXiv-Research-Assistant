import { Search, Sparkles, BookOpen, MessageSquare } from 'lucide-react';

export default function Landing({ onStart }) {
  const features = [
    {
      icon: <MessageSquare className="text-blue-600" size={24} />,
      title: 'Conversational Search',
      desc: 'Ask questions naturally and get clarifying prompts for better results'
    },
    {
      icon: <Sparkles className="text-purple-600" size={24} />,
      title: 'AI-Powered Ranking',
      desc: 'Papers re-ranked by relevance using advanced language models'
    },
    {
      icon: <BookOpen className="text-green-600" size={24} />,
      title: 'Smart Summaries',
      desc: 'Get organized summaries with key insights from each paper'
    }
  ];
  
  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-50 to-white">
      {/* Hero */}
      <div className="max-w-4xl mx-auto px-4 pt-20 pb-16 text-center">
        <div className="inline-flex items-center gap-2 bg-blue-100 text-blue-700 px-3 py-1 rounded-full text-sm mb-6">
          <Sparkles size={14} />
          Powered by GPT-5-mini + Pinecone
        </div>
        
        <h1 className="text-4xl md:text-5xl font-bold text-gray-900 mb-4">
          arXiv Research Assistant
        </h1>
        
        <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
          Find relevant academic papers through natural conversation. 
          Ask questions, get clarifications, and discover research. (Now only for AI/ML papers!)
        </p>
        
        <button
          onClick={onStart}
          className="inline-flex items-center gap-2 bg-blue-600 text-white px-8 py-4 rounded-lg text-lg font-medium hover:bg-blue-700 transition-colors shadow-lg hover:shadow-xl"
        >
          <Search size={20} />
          Start Searching
        </button>
      </div>
      
      {/* Features */}
      <div className="max-w-4xl mx-auto px-4 pb-20">
        <div className="grid md:grid-cols-3 gap-6">
          {features.map((feature, i) => (
            <div key={i} className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
              <div className="w-12 h-12 bg-gray-50 rounded-lg flex items-center justify-center mb-4">
                {feature.icon}
              </div>
              <h3 className="font-semibold text-gray-900 mb-2">{feature.title}</h3>
              <p className="text-gray-600 text-sm">{feature.desc}</p>
            </div>
          ))}
        </div>
      </div>
      
      {/* Example queries */}
      <div className="max-w-4xl mx-auto px-4 pb-20">
        <h2 className="text-center text-gray-500 text-sm mb-4">Try asking about...</h2>
        <div className="flex flex-wrap justify-center gap-2">
          {[
            'efficient transformer architectures',
            'reinforcement learning for robotics',
            'vision-language models',
            'graph neural networks',
            'diffusion models for images'
          ].map((query, i) => (
            <span
              key={i}
              className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded-full text-sm"
            >
              {query}
            </span>
          ))}
        </div>
      </div>
      
      {/* Footer */}
      <footer className="border-t py-6 text-center text-gray-500 text-sm">
        Built with OpenAI, Pinecone, and React
      </footer>
    </div>
  );
}
