"use client";

import { useState, useRef, useEffect } from "react";
import { 
  ServerIcon, 
  PlusCircleIcon, 
  ChatBubbleLeftRightIcon, 
  CodeBracketSquareIcon,
  PaperAirplaneIcon,
  ArrowPathIcon
} from "@heroicons/react/24/outline";
import { HashtagIcon } from "@heroicons/react/24/solid";

type Message = { role: "user" | "ai"; content: string };

export default function Home() {
  const [repoUrl, setRepoUrl] = useState("");
  const [syncedRepos, setSyncedRepos] = useState<string[]>([]);
  const [activeRepo, setActiveRepo] = useState<string | null>(null);
  
  const [isIngesting, setIsIngesting] = useState(false);
  const [ingestStatus, setIngestStatus] = useState<{ type: 'success' | 'error' | null, msg: string }>({ type: null, msg: "" });

  const [question, setQuestion] = useState("");
  const [chats, setChats] = useState<Record<string, Message[]>>({});
  const [isTyping, setIsTyping] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const getRepoName = (url: string) => url.split("/").pop()?.replace(".git", "") || "";
  const currentMessages = activeRepo ? (chats[activeRepo] || []) : [];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [currentMessages, isTyping]);


  // --- UPDATED HANDLER: Smart Routing for PRs ---
  const handleIngest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!repoUrl) return;

    // Detect if the user pasted a Pull Request link
    const isPR = repoUrl.includes("/pull/");

    setIsIngesting(true);
    setIngestStatus({ type: null, msg: isPR ? "Fetching PR diff..." : "Cloning & Indexing Repo..." });
    
    try {
      // Dynamically select the endpoint and payload
      const endpoint = isPR ? "http://localhost:8000/ingest-pr" : "http://localhost:8000/ingest";
      const payload = isPR ? { pr_url: repoUrl } : { github_url: repoUrl };

      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      
      const data = await response.json();

      if (!response.ok || data.status === "error") {
        throw new Error(data.message || "Backend failed to ingest.");
      }
      
      // If it's a PR, backend gives us a special name (e.g., "react-pr-123")
      const finalCollectionName = isPR ? data.repo_name : getRepoName(repoUrl);
      
      setIngestStatus({ type: 'success', msg: `Successfully synced ${finalCollectionName}!` });
      
      if (!syncedRepos.includes(finalCollectionName)) {
        setSyncedRepos(prev => [...prev, finalCollectionName]);
        setChats(prev => ({ ...prev, [finalCollectionName]: [] }));
      }
      
      setActiveRepo(finalCollectionName);
      setRepoUrl("");
      
    } catch (error: any) {
      setIngestStatus({ type: 'error', msg: error.message || "Failed to connect to backend." });
    } finally {
      setIsIngesting(false);
      setTimeout(() => setIngestStatus({ type: null, msg: "" }), 5000);
    }
  };

  const handleChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !activeRepo) return;

    const newUserMsg: Message = { role: "user", content: question };
    
    setChats(prev => ({
      ...prev,
      [activeRepo]: [...(prev[activeRepo] || []), newUserMsg]
    }));
    setQuestion("");
    setIsTyping(true);

    try {
      const response = await fetch("http://localhost:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
          question: newUserMsg.content,
          repo_name: activeRepo
        }),
      });
      
      if (!response.ok) throw new Error("Chat request failed.");
      const data = await response.json();
      
      const newAiMsg: Message = { role: "ai", content: data.answer };
      
      setChats(prev => ({
        ...prev,
        [activeRepo]: [...(prev[activeRepo] || []), newAiMsg]
      }));

    } catch (error) {
      const errorMsg: Message = { role: "ai", content: "⚠️ Error: Could not reach the AI brain." };
      setChats(prev => ({
        ...prev,
        [activeRepo]: [...(prev[activeRepo] || []), errorMsg]
      }));
    } finally {
      setIsTyping(false);
    }
  };


  return (
    <div className="flex h-screen bg-neutral-950 text-neutral-200 font-sans overflow-hidden">
      
      {/* Sidebar */}
      <aside className="w-80 bg-neutral-900 border-r border-neutral-800 p-5 flex flex-col shadow-2xl z-10 relative">
        <div className="flex items-center gap-3 mb-8 pl-1">
          <div className="bg-blue-600 p-2 rounded-xl shadow-lg shadow-blue-900/30">
            <CodeBracketSquareIcon className="h-6 w-6 text-white" />
          </div>
          <h1 className="text-xl font-bold text-white tracking-tight">CodeCortex</h1>
        </div>

        {/* Sync Repo Form */}
        <div className="mb-8">
          <h2 className="text-xs font-semibold text-neutral-500 uppercase tracking-wider mb-3 pl-1">Sync Repo or PR</h2>
          <form onSubmit={handleIngest} className="space-y-3">
            <div className="relative">
              <input 
                type="text" 
                className="w-full bg-neutral-950/50 border border-neutral-800 rounded-lg pl-3 pr-10 py-2.5 text-sm text-white placeholder-neutral-600 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/50 transition-all"
                placeholder="https://github.com/... (or PR link)"
                value={repoUrl}
                onChange={(e) => setRepoUrl(e.target.value)}
                disabled={isIngesting}
              />
               <div className="absolute inset-y-0 right-0 flex items-center pr-3 pointer-events-none text-neutral-600">
                <ServerIcon className="h-4 w-4" />
               </div>
            </div>
            <button 
              type="submit"
              disabled={isIngesting || !repoUrl}
              className="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-neutral-800 disabled:text-neutral-500 text-white px-4 py-2.5 rounded-lg text-sm font-medium transition-all shadow-md shadow-blue-900/20 hover:shadow-blue-900/40 disabled:shadow-none"
            >
              {isIngesting ? <ArrowPathIcon className="h-4 w-4 animate-spin" /> : <PlusCircleIcon className="h-4 w-4" />}
              {isIngesting ? "Syncing..." : "Sync Source Code"}
            </button>
          </form>
          
          {ingestStatus.msg && (
            <div className={`mt-3 text-xs flex items-start gap-1.5 ${ingestStatus.type === 'success' ? 'text-green-400' : ingestStatus.type === 'error' ? 'text-red-400' : 'text-blue-400'}`}>
                <div className={`mt-0.5 w-1.5 h-1.5 rounded-full ${ingestStatus.type === 'success' ? 'bg-green-400' : ingestStatus.type === 'error' ? 'bg-red-400' : 'bg-blue-400 animate-pulse'}`}></div>
                <p className="flex-1">{ingestStatus.msg}</p>
            </div>
          )}
        </div>

        {/* Synced Repos List */}
        <div className="flex-1 overflow-y-auto -mx-2 px-2 space-y-1">
          <h2 className="text-xs font-semibold text-neutral-500 uppercase tracking-wider mb-3 pl-1">Available Workspaces</h2>
          {syncedRepos.length === 0 ? (
            <div className="text-sm text-neutral-600 italic pl-1 pt-2">No codebases synced yet.</div>
          ) : (
            syncedRepos.map((repo) => (
              <button
                key={repo}
                onClick={() => setActiveRepo(repo)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all group ${activeRepo === repo ? 'bg-blue-600/10 text-blue-400 border border-blue-500/20' : 'hover:bg-neutral-800/50 text-neutral-300 border border-transparent'}`}
              >
                <HashtagIcon className={`h-4 w-4 shrink-0 ${activeRepo === repo ? 'text-blue-400' : 'text-neutral-500 group-hover:text-neutral-400'}`} />
                <span className="truncate">{repo}</span>
              </button>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="flex-1 flex flex-col bg-neutral-950 relative overflow-hidden">
        
        <header className="h-16 bg-neutral-900/50 border-b border-neutral-800/50 flex items-center px-6 shadow-sm z-10">
          {activeRepo ? (
            <div className="flex items-center gap-2.5">
              <HashtagIcon className="h-5 w-5 text-neutral-500" />
              <h2 className="text-lg font-semibold text-white">{activeRepo}</h2>
            </div>
          ) : (
            <div className="flex items-center gap-2.5 text-neutral-500">
              <ChatBubbleLeftRightIcon className="h-5 w-5" />
              <h2 className="text-lg font-medium">Select or sync code to start chatting</h2>
            </div>
          )}
        </header>
        
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {!activeRepo ? (
            <div className="h-full flex flex-col items-center justify-center text-neutral-500 space-y-4">
              <div className="bg-neutral-900 p-4 rounded-2xl">
                <ChatBubbleLeftRightIcon className="h-12 w-12 text-neutral-700" />
              </div>
              <p className="text-lg font-medium">Your AI workspace is ready.</p>
              <p className="text-sm text-center">Sync a Repo or Pull Request from the sidebar<br/>to begin analyzing code.</p>
            </div>
          ) : currentMessages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-neutral-500 space-y-2">
               <p className="text-xl font-semibold text-neutral-300">Ask anything about {activeRepo}</p>
               <p className="text-sm text-center">E.g., "Summarize the changes made in this code."<br/>"Are there any security vulnerabilities here?"</p>
            </div>
          ) : (
            currentMessages.map((msg, index) => (
              <div key={index} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[80%] rounded-2xl px-5 py-3 shadow-sm ${msg.role === 'user' ? 'bg-blue-600 text-white rounded-br-none' : 'bg-neutral-800/70 border border-neutral-700/50 text-neutral-200 rounded-bl-none'}`}>
                  <p className="whitespace-pre-wrap leading-relaxed text-sm">{msg.content}</p>
                </div>
              </div>
            ))
          )}
          
          {isTyping && (
            <div className="flex justify-start">
              <div className="bg-neutral-800/70 border border-neutral-700/50 text-neutral-400 rounded-2xl rounded-bl-none px-5 py-3 flex items-center gap-2 shadow-sm">
                <div className="flex gap-1">
                  <div className="w-1.5 h-1.5 bg-neutral-500 rounded-full animate-pulse"></div>
                  <div className="w-1.5 h-1.5 bg-neutral-500 rounded-full animate-pulse" style={{ animationDelay: '150ms' }}></div>
                  <div className="w-1.5 h-1.5 bg-neutral-500 rounded-full animate-pulse" style={{ animationDelay: '300ms' }}></div>
                </div>
                <span className="text-sm font-medium ml-1">Llama 3.2 is analyzing...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="p-6 bg-neutral-950 border-t border-neutral-800/50 z-10">
          <form onSubmit={handleChat} className="relative flex items-center max-w-4xl mx-auto">
            <input 
              type="text" 
              className="w-full bg-neutral-900/50 border border-neutral-800 rounded-xl pl-5 pr-14 py-3.5 text-white placeholder-neutral-500 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/50 transition-all shadow-sm"
              placeholder={activeRepo ? `Ask about ${activeRepo}...` : "Select code to start chatting..."}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              disabled={!activeRepo || isTyping}
            />
            <button 
              type="submit"
              disabled={!activeRepo || isTyping || !question.trim()}
              className="absolute right-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-neutral-800 disabled:text-neutral-600 text-white p-2 rounded-lg transition-all shadow-md"
            >
              <PaperAirplaneIcon className="h-5 w-5 -rotate-45" />
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}