import { useState } from 'react';
import Landing from './components/Landing';
import Chat from './components/Chat';

export default function App() {
  const [view, setView] = useState('landing'); // 'landing' | 'chat'
  
  return (
    <>
      {view === 'landing' ? (
        <Landing onStart={() => setView('chat')} />
      ) : (
        <Chat onBack={() => setView('landing')} />
      )}
    </>
  );
}
