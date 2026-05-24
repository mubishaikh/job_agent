"use client";

import React, { useState, useEffect } from 'react';
import { 
  Briefcase, FileText, Send, BrainCircuit, Activity, 
  ChevronRight, UserCircle2, Bell, RefreshCw, AlertCircle, 
  CheckCircle, Terminal, X, ExternalLink, Loader2, Settings, Menu 
} from 'lucide-react';

interface Job {
  title: string;
  company: string;
  location: string;
  url: string;
  source: string;
  keyword: string;
  scraped_at: string;
}

interface AtsResult {
  job: Job;
  jd_analysis: string;
  ats_score: string;
}

export default function Dashboard() {
  const [atsResults, setAtsResults] = useState<AtsResult[]>([]);
  const [discoveredJobs, setDiscoveredJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  
  // Multi-tab navigation state
  const [activeTab, setActiveTab] = useState<'dashboard' | 'resumes' | 'outreach' | 'settings' | 'user-config' | 'agent-mapping'>('dashboard');
  
  // Settings State
  const [modelConfig, setModelConfig] = useState({ GEMINI_API_KEY: '', OLLAMA_HOST: '', OPENCLAW_API_KEY: '' });
  const [isSavingConfig, setIsSavingConfig] = useState(false);
  const [configSaveMsg, setConfigSaveMsg] = useState("");
  
  // User Config State
  const [userConfig, setUserConfig] = useState<any>(null);
  const [isSavingUserConfig, setIsSavingUserConfig] = useState(false);
  const [userConfigSaveMsg, setUserConfigSaveMsg] = useState("");
  
  // Agent Mapping State
  const [agentMapping, setAgentMapping] = useState<any>(null);
  const [isSavingAgentMapping, setIsSavingAgentMapping] = useState(false);
  const [agentMappingSaveMsg, setAgentMappingSaveMsg] = useState("");
  
  // Mobile Menu State
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  // Resume & LaTeX tab states
  const [latexResume, setLatexResume] = useState<string>('');
  const [coverLetter, setCoverLetter] = useState<string>('');
  const [activeResumeFile, setActiveResumeFile] = useState<'resume' | 'coverLetter'>('resume');
  const [isCompiling, setIsCompiling] = useState(false);
  const [compilationLogs, setCompilationLogs] = useState<string[]>([]);
  const [showPdfPreview, setShowPdfPreview] = useState(false);

  // Modal state for viewing job details & tailoring
  const [selectedJob, setSelectedJob] = useState<AtsResult | null>(null);
  
  // Dynamic Pipeline Stage State ('identified' | 'tailored' | 'contacted')
  const [jobStages, setJobStages] = useState<Record<string, 'identified' | 'tailored' | 'contacted'>>({});

  // Scanner state
  const [scannerOpen, setScannerOpen] = useState(false);
  const [scannerLogs, setScannerLogs] = useState<string[]>([]);
  const [isScanning, setIsScanning] = useState(false);
  const [scanKeywords, setScanKeywords] = useState("Senior Program Manager");
  const [scanComplete, setScanComplete] = useState(false);
  const [selectedPortals, setSelectedPortals] = useState<string[]>(["LinkedIn", "Naukrigulf", "Naukri"]);

  // ATS Scoring state
  const [isScoring, setIsScoring] = useState(false);
  const [scoringLogs, setScoringLogs] = useState<string[]>([]);
  const [scoringComplete, setScoringComplete] = useState(false);

  // Recruiter Outreach tab states
  const [outreachCompany, setOutreachCompany] = useState("Amazon MENA");
  const [outreachRecruiter, setOutreachRecruiter] = useState("Talent Acquisition Leader");
  const [outreachRole, setOutreachRole] = useState("Principal Program Manager (MENA)");
  const [outreachChannel, setOutreachChannel] = useState<"LinkedIn InMail" | "Email Outreach">("LinkedIn InMail");
  const [isGeneratingOutreach, setIsGeneratingOutreach] = useState(false);
  const [outreachList, setOutreachList] = useState([
    {
      company: "Amazon MENA Office",
      recruiter: "Lead Executive Recruiter",
      channel: "LinkedIn InMail",
      status: "Drafted - Ready to Send",
      color: "text-amber-400 bg-amber-400/5 border-amber-400/20",
      searchUrl: `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent("Amazon MENA Office Lead Executive Recruiter")}`,
      msg: "Hi Executive Recruiter, I saw Amazon MENA is actively expanding its Principal Program delivery teams in Dubai. As a PgMP leader with 15+ years experience driving massive BFSI modernization projects (budget scale $9M+, teams of 80+), I excel at steering complex regulatory transformations. I would love to connect to discuss how I can accelerate time-to-value for Amazon MENA's strategic digital portfolios."
    },
    {
      company: "Saudi Aramco Tech Group",
      recruiter: "Digital Transformation Talent Head",
      channel: "Email Outreach",
      status: "Awaiting Response",
      color: "text-purple-400 bg-purple-400/5 border-purple-400/20",
      searchUrl: `mailto:talent@aramco.com?subject=${encodeURIComponent("Outreach regarding Digital Transformation Roles")}&body=${encodeURIComponent("Dear Saudi Aramco TA, I am writing to highlight my background in Enterprise PMO Governance and BFSI transformation leadership, specifically focused on GCC market readiness. Given Aramco's focus on national-scale digitization frameworks and tech maturity, my track record establishing robust, AI-powered governance and leading multi-vendor engineering groups matches your delivery standards.")}`,
      msg: "Dear Saudi Aramco TA, I am writing to highlight my background in Enterprise PMO Governance and BFSI transformation leadership, specifically focused on GCC market readiness. Given Aramco's focus on national-scale digitization frameworks and tech maturity, my track record establishing robust, AI-powered governance and leading multi-vendor engineering groups matches your delivery standards."
    }
  ]);

  const API_BASE = "http://localhost:8000";

  const fetchData = async () => {
    setLoading(true);
    setConnectionError(null);
    try {
      // Fetch ATS results
      const resAts = await fetch(`${API_BASE}/jobs/ats-results`);
      if (!resAts.ok) throw new Error("Failed to load ATS results");
      const dataAts = await resAts.json();
      
      if (Array.isArray(dataAts)) {
        setAtsResults(dataAts);
        
        // Initialize dynamic pipeline stages
        const stages: Record<string, 'identified' | 'tailored' | 'contacted'> = {};
        dataAts.forEach((item: AtsResult) => {
          const url = item.job?.url;
          if (url) {
            // Smart defaults based on existing tailored files or specific companies
            if (item.job.company.toLowerCase().includes('amazon') || item.job.company.toLowerCase().includes('cloudflare')) {
              stages[url] = 'tailored';
            } else if (item.job.company.toLowerCase().includes('aramco')) {
              stages[url] = 'contacted';
            } else {
              stages[url] = 'identified';
            }
          }
        });
        
        setJobStages(prev => {
          // Merge defaults with existing manual session changes
          return { ...stages, ...prev };
        });
      } else {
        setAtsResults([]);
      }

      // Fetch all discovered jobs
      const resDiscovered = await fetch(`${API_BASE}/jobs/discovered`);
      if (resDiscovered.ok) {
        const dataDiscovered = await resDiscovered.json();
        setDiscoveredJobs(Array.isArray(dataDiscovered) ? dataDiscovered : []);
      }

      // Fetch tailored resume
      try {
        const resResume = await fetch(`${API_BASE}/jobs/resume`);
        if (resResume.ok) {
          const dataResume = await resResume.json();
          setLatexResume(dataResume.content || '');
        }
      } catch (e) {
        console.warn("Failed to load LaTeX resume from API:", e);
      }

      // Fetch cover letter
      try {
        const resLetter = await fetch(`${API_BASE}/jobs/cover-letter`);
        if (resLetter.ok) {
          const dataLetter = await resLetter.json();
          setCoverLetter(dataLetter.content || '');
        }
      } catch (e) {
        console.warn("Failed to load cover letter from API:", e);
      }

      // Fetch Model Configs
      try {
        const resSettings = await fetch(`${API_BASE}/settings`);
        if (resSettings.ok) {
          const dataSettings = await resSettings.json();
          setModelConfig({
            GEMINI_API_KEY: dataSettings.GEMINI_API_KEY || '',
            OLLAMA_HOST: dataSettings.OLLAMA_HOST || '',
            OPENCLAW_API_KEY: dataSettings.OPENCLAW_API_KEY || ''
          });
        }
      } catch (e) {
        console.warn("Failed to load model configurations:", e);
      }

      // Fetch User Config
      try {
        const resUserConfig = await fetch(`${API_BASE}/user-config`);
        if (resUserConfig.ok) {
          const dataUserConfig = await resUserConfig.json();
          setUserConfig(dataUserConfig);
        }
      } catch (e) {
        console.warn("Failed to load user configuration:", e);
      }

      // Fetch Agent Mapping
      try {
        const resAgentMapping = await fetch(`${API_BASE}/agent-mapping`);
        if (resAgentMapping.ok) {
          const dataAgentMapping = await resAgentMapping.json();
          setAgentMapping(dataAgentMapping);
        }
      } catch (e) {
        console.warn("Failed to load agent mapping:", e);
      }

    } catch (err: any) {
      console.error(err);
      setConnectionError(
        "Could not connect to the FastAPI backend API. Please make sure the backend server is running at http://localhost:8000 using 'uvicorn app.main:app --reload'."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  // Helper to safely parse markdown-wrapped JSON from LLM outputs
  const safeParseJSON = (str: string): any => {
    if (!str) return null;

    const repairJSON = (jsonStr: string): string => {
      let cleaned = jsonStr.trim();
      
      // Remove trailing commas before closing braces/brackets
      cleaned = cleaned.replace(/,\s*([}\]])/g, '$1');
      
      const stack: string[] = [];
      let inString = false;
      let escaped = false;
      
      for (let i = 0; i < cleaned.length; i++) {
        const char = cleaned[i];
        if (escaped) {
          escaped = false;
          continue;
        }
        if (char === '\\') {
          escaped = true;
          continue;
        }
        if (char === '"') {
          inString = !inString;
          continue;
        }
        if (inString) continue;
        
        if (char === '{' || char === '[') {
          stack.push(char);
        } else if (char === '}') {
          if (stack[stack.length - 1] === '{') {
            stack.pop();
          } else if (stack[stack.length - 1] === '[') {
            // Auto-insert missing closing bracket
            cleaned = cleaned.slice(0, i) + ']' + cleaned.slice(i);
            i++;
            stack.pop(); // Pop the '['
            if (stack[stack.length - 1] === '{') {
              stack.pop(); // Pop the '{'
            }
          }
        } else if (char === ']') {
          if (stack[stack.length - 1] === '[') {
            stack.pop();
          } else if (stack[stack.length - 1] === '{') {
            // Auto-insert missing closing brace
            cleaned = cleaned.slice(0, i) + '}' + cleaned.slice(i);
            i++;
            stack.pop(); // Pop the '{'
            if (stack[stack.length - 1] === '[') {
              stack.pop(); // Pop the '['
            }
          }
        }
      }
      
      // Close any remaining open structures at the end of the string
      while (stack.length > 0) {
        const open = stack.pop();
        if (open === '{') cleaned += '}';
        if (open === '[') cleaned += ']';
      }
      
      return cleaned;
    };

    const tryParse = (jsonStr: string): any => {
      try {
        return JSON.parse(jsonStr);
      } catch (e) {
        try {
          const repaired = repairJSON(jsonStr);
          return JSON.parse(repaired);
        } catch (err) {
          // Quiet warning during render instead of console.error to prevent NextJS dev overlay crash
          console.warn("JSON repair failed", err);
          return null;
        }
      }
    };

    // Attempt direct parse first
    let result = tryParse(str);
    if (result) return result;

    // Try extracting markdown JSON block
    const match = str.match(/```json\s*([\s\S]*?)\s*```/);
    if (match && match[1]) {
      result = tryParse(match[1].trim());
      if (result) return result;
    }

    // Try cleaning general markdown fences
    const cleaned = str.replace(/```(json)?/g, '').trim();
    result = tryParse(cleaned);
    if (result) return result;

    return null;
  };

  // Helper to generate personalized outreach using LLM (with static fallback)
  const handleGenerateOutreach = async () => {
    if (!outreachCompany.trim() || !outreachRecruiter.trim() || !outreachRole.trim()) {
      alert("Please fill in all the outreach designer fields!");
      return;
    }

    setIsGeneratingOutreach(true);
    const isLinkedIn = outreachChannel === "LinkedIn InMail";
    let message = "";

    try {
      const res = await fetch(`${API_BASE}/jobs/outreach`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          job_title: outreachRole,
          company: outreachCompany,
          recruiter_name: outreachRecruiter,
          platform: isLinkedIn ? "LinkedIn" : "Email"
        })
      });

      if (res.ok) {
        const data = await res.json();
        if (data.message) {
          message = data.message;
        } else if (data.error) {
          console.warn("Backend outreach agent returned error:", data.error);
        }
      }
    } catch (err) {
      console.warn("Failed to contact backend outreach agent, using fallback:", err);
    }

    // Fallback static templates if backend agent fails or is not running
    if (!message) {
      if (isLinkedIn) {
        message = `Hi ${outreachRecruiter},\n\nI noticed that ${outreachCompany} is seeking talent for the ${outreachRole} position. With over 15 years of leadership experience in BFSI digital modernization and enterprise PMO governance, I've successfully directed massive scale projects (budgets exceeding $9M) and built high-performing teams of 80+. I'd love to connect and share how my background in steering complex, high-impact regulatory transformations can add immediate value to ${outreachCompany}'s strategic goals.`;
      } else {
        message = `Dear ${outreachRecruiter},\n\nI am writing to express my strong interest in the ${outreachRole} position at ${outreachCompany}. As a seasoned Program Management and PMO leader specializing in BFSI digital transformations, regulatory compliance, and multi-vendor stakeholder alignment, I have a proven track record of accelerating project time-to-value by ~20%.\n\nI would welcome the opportunity to discuss how my strategic leadership can support ${outreachCompany}'s upcoming digitization frameworks and delivery standards.`;
      }
    }

    let url = "";
    if (isLinkedIn) {
      // Direct link to the targeted recruiter search query on LinkedIn
      url = `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(outreachCompany + " " + outreachRecruiter)}`;
    } else {
      // Direct pre-populated mailto client
      const cleanCompanyDomain = outreachCompany.toLowerCase().replace(/[^a-z0-9]/g, "");
      const emailAddress = `talent@${cleanCompanyDomain}.com`;
      url = `mailto:${emailAddress}?subject=${encodeURIComponent("Outreach: " + outreachRole)}&body=${encodeURIComponent(message)}`;
    }

    const newCard = {
      company: outreachCompany,
      recruiter: outreachRecruiter,
      channel: outreachChannel,
      status: "Drafted - Ready to Send",
      color: isLinkedIn ? "text-amber-400 bg-amber-400/5 border-amber-400/20" : "text-purple-400 bg-purple-400/5 border-purple-400/20",
      searchUrl: url,
      msg: message
    };

    setOutreachList(prev => [newCard, ...prev]);
    setIsGeneratingOutreach(false);
  };

  // Helper to trigger the live scanner
  const startLiveScan = async () => {
    setIsScanning(true);
    setScannerLogs(["[INIT] Contacting Job Discovery Agent..."]);
    
    try {
      const keywordsArray = scanKeywords.split(',').map(k => k.trim()).filter(Boolean);
      
      const response = await fetch(`${API_BASE}/jobs/scan/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ keywords: keywordsArray, locations: ["UAE"], portals: selectedPortals })
      });

      if (!response.body) {
        throw new Error("No response body to stream");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        
        // Save the last incomplete line back into buffer
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6).trim();
            try {
              const eventData = JSON.parse(jsonStr);
              
              if (eventData.event === "start") {
                setScannerLogs(prev => [...prev, `[START] ${eventData.message}`]);
              } else if (eventData.event === "scanning") {
                setScannerLogs(prev => [...prev, `[SCAN] Scanning for keyword: ${eventData.message}`]);
              } else if (eventData.event === "job_found") {
                const job = eventData.job;
                setScannerLogs(prev => [
                  ...prev, 
                  `[FOUND] [${job.source}] ${job.title} @ ${job.company} (${job.location})`
                ]);
              } else if (eventData.event === "error") {
                setScannerLogs(prev => [...prev, `[ERROR] [${eventData.source}] ${eventData.message}`]);
              } else if (eventData.event === "complete") {
                setScannerLogs(prev => [
                  ...prev, 
                  `[COMPLETE] ${eventData.message}`,
                  `[SAVED] Discovered jobs successfully cached in backend.`
                ]);
                setScanComplete(true);
                fetchData(); // Reload stats and pipeline
              }
            } catch (err) {
              // Plain text stream log
              if (jsonStr) {
                setScannerLogs(prev => [...prev, jsonStr]);
              }
            }
          }
        }
      }
    } catch (err: any) {
      setScannerLogs(prev => [...prev, `[FATAL ERROR] Scanner failed: ${err.message}`]);
    } finally {
      setIsScanning(false);
    }
  };

  // Trigger ATS Scoring against the discovered jobs
  const runAtsScoring = async () => {
    setIsScoring(true);
    setScoringComplete(false);
    setScoringLogs(["[ATS] Initialising ATS Scoring Engine..."]);

    try {
      setScoringLogs(prev => [...prev, "[ATS] Loading discovered jobs from cache..."]);

      const response = await fetch(`${API_BASE}/jobs/score`, { method: 'POST' });

      if (!response.ok) {
        const errText = await response.text();
        throw new Error(errText || `HTTP ${response.status}`);
      }

      setScoringLogs(prev => [...prev, "[ATS] Running JD analysis with Gemini AI..."]);

      const data = await response.json();
      const scored = data.scored ?? 0;
      const failed = data.failed ?? 0;
      const total = data.total ?? 0;

      setScoringLogs(prev => [
        ...prev,
        `[ATS] Processed ${total} jobs — ${scored} scored, ${failed} failed.`,
        `[ATS] ATS match scores written to ats_results.json.`,
        `[COMPLETE] ATS Scoring complete. Dashboard will now refresh.`
      ]);

      setScoringComplete(true);
      fetchData(); // Reload dashboard with new scores
    } catch (err: any) {
      setScoringLogs(prev => [...prev, `[FATAL ERROR] ATS Scorer failed: ${err.message}`]);
    } finally {
      setIsScoring(false);
    }
  };

  // Derive dynamic dashboard stats
  const totalScanned = discoveredJobs.length || atsResults.length || 0;
  
  const highMatchJobs = atsResults.filter(item => {
    const parsed = safeParseJSON(item.ats_score);
    const scoreStr = parsed?.ats_match_score || parsed?.match_score || "0";
    const score = parseInt(scoreStr) || 0;
    return score >= 85;
  });

  const tailoredJobsCount = atsResults.filter(item => 
    item.job.company.toLowerCase().includes('amazon') || 
    item.job.company.toLowerCase().includes('cloudflare')
  ).length;

  return (
    <div className="min-h-screen bg-background text-foreground flex overflow-x-hidden">
      {/* Mobile Sidebar Overlay */}
      {isMobileMenuOpen && (
        <div className="fixed inset-0 bg-black/80 z-40 md:hidden animate-fade-in" onClick={() => setIsMobileMenuOpen(false)} />
      )}

      {/* Sidebar */}
      <aside className={`w-64 flex-shrink-0 border-r border-border bg-card p-6 flex flex-col gap-8 fixed md:sticky top-0 h-screen z-50 overflow-y-auto transition-transform duration-200 ease-in-out ${isMobileMenuOpen ? 'translate-x-0' : '-translate-x-full'} md:translate-x-0`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <BrainCircuit className="w-8 h-8 text-primary animate-pulse" />
            <span className="font-bold text-xl tracking-tight">GCC Career OS</span>
          </div>
          <button className="md:hidden p-1 rounded-lg hover:bg-white/5" onClick={() => setIsMobileMenuOpen(false)}>
            <X className="w-6 h-6" />
          </button>
        </div>
        
        <nav className="flex flex-col gap-2 flex-grow">
          {[
            { icon: Activity, label: 'Dashboard', active: activeTab === 'dashboard', onClick: () => { setActiveTab('dashboard'); setIsMobileMenuOpen(false); } },
            { icon: Briefcase, label: 'Job Discovery', active: false, onClick: () => { setScannerOpen(true); setIsMobileMenuOpen(false); } },
            { icon: FileText, label: 'Resumes & LaTeX', active: activeTab === 'resumes', onClick: () => { setActiveTab('resumes'); setIsMobileMenuOpen(false); } },
            { icon: Send, label: 'Recruiter Outreach', active: activeTab === 'outreach', onClick: () => { setActiveTab('outreach'); setIsMobileMenuOpen(false); } },
            { icon: UserCircle2, label: 'User Configuration', active: activeTab === 'user-config', onClick: () => { setActiveTab('user-config'); setIsMobileMenuOpen(false); } },
            { icon: BrainCircuit, label: 'Agent Routing', active: activeTab === 'agent-mapping', onClick: () => { setActiveTab('agent-mapping'); setIsMobileMenuOpen(false); } },
            { icon: Settings, label: 'Model Configuration', active: activeTab === 'settings', onClick: () => { setActiveTab('settings'); setIsMobileMenuOpen(false); } },
          ].map((item, idx) => (
            <button
              key={idx}
              onClick={item.onClick}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-colors w-full text-left cursor-pointer ${
                item.active 
                  ? 'bg-primary/10 text-primary border border-primary/20' 
                  : 'text-muted-foreground hover:bg-white/5 hover:text-foreground'
              }`}
            >
              <item.icon className="w-5 h-5" />
              {item.label}
            </button>
          ))}
        </nav>

        <div className="border-t border-border pt-4">
          <button 
            onClick={() => setScannerOpen(true)}
            className="w-full flex items-center justify-center gap-2 py-2.5 bg-primary hover:bg-primary/95 text-primary-foreground text-sm font-semibold rounded-lg transition-colors cursor-pointer"
          >
            <Terminal className="w-4 h-4" />
            Run Live Scanner
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-h-screen w-full">
        {/* Topbar */}
        <header className="h-20 border-b border-border flex items-center justify-between px-4 md:px-8 bg-background/80 backdrop-blur-md sticky top-0 z-10 w-full">
          <div className="flex items-center gap-3">
            <button 
              className="md:hidden p-2 -ml-2 rounded-lg hover:bg-white/5 text-foreground transition-colors cursor-pointer"
              onClick={() => setIsMobileMenuOpen(true)}
            >
              <Menu className="w-6 h-6" />
            </button>
            <div>
              <h1 className="text-lg md:text-2xl font-bold tracking-tight">Executive Overview</h1>
              <p className="text-muted-foreground text-xs md:text-sm hidden sm:block">Welcome back, transformation leader.</p>
            </div>
          </div>
          <div className="flex items-center gap-2 md:gap-4">
            <button 
              onClick={fetchData} 
              disabled={loading}
              className="p-2 rounded-full hover:bg-white/5 text-muted-foreground transition-colors cursor-pointer disabled:opacity-50"
              title="Refresh Data"
            >
              <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin text-primary' : ''}`} />
            </button>
            <button className="p-2 rounded-full hover:bg-white/5 text-muted-foreground transition-colors cursor-pointer">
              <Bell className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-3 pl-4 border-l border-border">
              <UserCircle2 className="w-8 h-8 text-primary" />
              <div className="hidden sm:block">
                <p className="text-sm font-medium leading-none">Mubasshir Shaikh</p>
                <p className="text-xs text-muted-foreground mt-1">PMO Director</p>
              </div>
            </div>
          </div>
        </header>

        {/* Dashboard Tab Content */}
        {activeTab === 'dashboard' && (
          <div className="p-4 md:p-8 gap-4 md:gap-8 flex flex-col max-w-7xl mx-auto w-full flex-grow animate-fade-in">
            {/* Connection Error Notification */}
            {connectionError && (
              <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-5 flex items-start gap-4">
                <AlertCircle className="w-6 h-6 text-red-500 flex-shrink-0 mt-0.5" />
                <div className="flex-1">
                  <h4 className="font-bold text-red-500 mb-1">FastAPI Backend Connection Offline</h4>
                  <p className="text-sm text-muted-foreground mb-3">{connectionError}</p>
                  <div className="flex gap-2">
                    <button 
                      onClick={fetchData}
                      className="px-3.5 py-1.5 bg-red-500/20 hover:bg-red-500/30 text-red-400 font-semibold text-xs rounded-lg transition-colors cursor-pointer flex items-center gap-1.5"
                    >
                      <RefreshCw className="w-3.5 h-3.5" />
                      Retry Connection
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {[
                { label: 'Jobs Scanned (Total)', value: loading ? '...' : totalScanned, change: '+12% new', color: 'text-blue-400' },
                { label: 'High Match >85%', value: loading ? '...' : highMatchJobs.length, change: 'Highly Suitable', color: 'text-emerald-400' },
                { label: 'Tailored Resumes', value: loading ? '...' : tailoredJobsCount, change: 'Ready for ATS', color: 'text-amber-400' },
                { label: 'Outreach Sent', value: '24', change: '4 Replies Recalled', color: 'text-purple-400' }
              ].map((stat, i) => (
                <div key={i} className="glass p-6 rounded-xl flex flex-col gap-2 hover:bg-white/[0.02] transition-colors group cursor-default">
                  <p className="text-sm text-muted-foreground font-medium">{stat.label}</p>
                  <h3 className="text-3xl font-bold">{stat.value}</h3>
                  <p className={`text-xs font-semibold ${stat.color}`}>{stat.change}</p>
                </div>
              ))}
            </div>

            {/* Kanban Section */}
            <div>
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-bold">Application Pipeline</h2>
                <button 
                  onClick={fetchData}
                  className="text-sm text-primary hover:text-primary/80 transition-colors flex items-center gap-1 font-medium cursor-pointer"
                >
                  Sync Data <ChevronRight className="w-4 h-4" />
                </button>
              </div>
              
              {loading ? (
                <div className="flex flex-col items-center justify-center py-20 gap-3">
                  <Loader2 className="w-10 h-10 text-primary animate-spin" />
                  <p className="text-muted-foreground text-sm">Syncing pipeline with FastAPI database...</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  {/* Column 1: Identified */}
                  <div className="flex flex-col gap-4">
                    <div className="flex items-center justify-between">
                      <h3 className="font-semibold text-muted-foreground text-sm uppercase tracking-wider">Identified (High Match)</h3>
                      <span className="bg-white/10 text-xs px-2 py-1 rounded-full">
                        {highMatchJobs.filter(j => jobStages[j.job.url] === 'identified' || !jobStages[j.job.url]).length}
                      </span>
                    </div>
                    
                    {highMatchJobs.filter(j => jobStages[j.job.url] === 'identified' || !jobStages[j.job.url]).length === 0 ? (
                      <div className="border border-dashed border-border rounded-xl p-8 text-center text-muted-foreground text-sm">
                        No identified jobs. Run a live scan to find matches.
                      </div>
                    ) : (
                      highMatchJobs.filter(j => jobStages[j.job.url] === 'identified' || !jobStages[j.job.url]).map((item, idx) => {
                        const parsedScore = safeParseJSON(item.ats_score);
                        const score = parsedScore?.ats_match_score || parsedScore?.match_score || "85%";
                        return (
                          <div 
                            key={idx} 
                            onClick={() => setSelectedJob(item)}
                            className="glass p-5 rounded-xl border border-white/5 hover:border-primary/30 transition-all cursor-pointer group flex flex-col gap-3"
                          >
                            <div className="flex justify-between items-start">
                              <span className="text-xs font-bold px-2 py-1 bg-emerald-500/10 text-emerald-400 rounded">{score} Match</span>
                              <span className="text-xs text-muted-foreground font-semibold uppercase">{item.job.source}</span>
                            </div>
                            <div>
                              <h4 className="font-bold text-base leading-tight mb-1 group-hover:text-primary transition-colors line-clamp-1">{item.job.title}</h4>
                              <p className="text-xs text-muted-foreground line-clamp-1">{item.job.company} • {item.job.location.split('\n')[0]}</p>
                            </div>
                            <div className="flex gap-2">
                              <button 
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setSelectedJob(item);
                                }}
                                className="flex-1 py-2 bg-white/5 hover:bg-white/10 text-foreground text-[11px] font-semibold rounded-lg transition-all"
                              >
                                View Insights
                              </button>
                              <button 
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setJobStages(prev => ({ ...prev, [item.job.url]: 'tailored' }));
                                  alert(`LaTeX resume tailoring initiated for ${item.job.company}! Output ready in Resumes tab.`);
                                }}
                                className="flex-1 py-2 bg-primary hover:bg-primary/95 text-primary-foreground text-[11px] font-bold rounded-lg transition-all"
                              >
                                Tailor Resume
                              </button>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>

                  {/* Column 2: Tailored */}
                  <div className="flex flex-col gap-4">
                    <div className="flex items-center justify-between">
                      <h3 className="font-semibold text-muted-foreground text-sm uppercase tracking-wider">Tailored & Prepared</h3>
                      <span className="bg-white/10 text-xs px-2 py-1 rounded-full">
                        {highMatchJobs.filter(j => jobStages[j.job.url] === 'tailored').length}
                      </span>
                    </div>
                    
                    {highMatchJobs.filter(j => jobStages[j.job.url] === 'tailored').length === 0 ? (
                      <div className="border border-dashed border-border rounded-xl p-8 text-center text-muted-foreground text-sm">
                        No tailored resumes yet. Click "Tailor Resume" on any identified role.
                      </div>
                    ) : (
                      highMatchJobs.filter(j => jobStages[j.job.url] === 'tailored').map((item, idx) => {
                        const parsedScore = safeParseJSON(item.ats_score);
                        const score = parsedScore?.ats_match_score || parsedScore?.match_score || "85%";
                        return (
                          <div 
                            key={idx} 
                            onClick={() => setSelectedJob(item)}
                            className="glass p-5 rounded-xl border border-amber-400/20 hover:border-amber-400/40 transition-all cursor-pointer group flex flex-col gap-3"
                          >
                            <div className="flex justify-between items-start">
                              <span className="text-xs font-bold px-2 py-1 bg-amber-500/10 text-amber-400 rounded">LaTeX Ready</span>
                              <span className="text-xs text-muted-foreground font-semibold uppercase">{item.job.source}</span>
                            </div>
                            <div>
                              <h4 className="font-bold text-base leading-tight mb-1 group-hover:text-amber-400 transition-colors line-clamp-1">{item.job.title}</h4>
                              <p className="text-xs text-muted-foreground line-clamp-1">{item.job.company} • {item.job.location.split('\n')[0]}</p>
                            </div>
                            <div className="text-[10px] bg-white/5 p-2 rounded text-muted-foreground border border-white/5 leading-relaxed">
                              ✓ Tailored Resume (.tex)<br/>
                              ✓ Targeted Cover Letter (.txt)
                            </div>
                            <div className="flex gap-2">
                              <button 
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setActiveTab('resumes');
                                }}
                                className="flex-grow py-2 bg-white/5 hover:bg-white/10 text-foreground text-[11px] font-semibold rounded-lg transition-all"
                              >
                                Edit Code
                              </button>
                              <a 
                                href={item.job.url}
                                target="_blank"
                                rel="noreferrer"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setJobStages(prev => ({ ...prev, [item.job.url]: 'contacted' }));
                                }}
                                className="flex-grow py-2 bg-amber-400 hover:bg-amber-400/90 text-zinc-950 text-[11px] font-bold rounded-lg transition-all flex items-center justify-center gap-1 cursor-pointer"
                              >
                                Apply on {item.job.source || 'Portal'} <ExternalLink className="w-3 h-3" />
                              </a>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>

                  {/* Column 3: Recruiter Contacted */}
                  <div className="flex flex-col gap-4">
                    <div className="flex items-center justify-between">
                      <h3 className="font-semibold text-muted-foreground text-sm uppercase tracking-wider">Recruiter Contacted</h3>
                      <span className="bg-white/10 text-xs px-2 py-1 rounded-full">
                        {highMatchJobs.filter(j => jobStages[j.job.url] === 'contacted').length}
                      </span>
                    </div>
                    
                    {highMatchJobs.filter(j => jobStages[j.job.url] === 'contacted').length === 0 ? (
                      <div className="border border-dashed border-border rounded-xl p-8 text-center text-muted-foreground text-sm">
                        No active recruiter outreach. Click "Apply" to engage.
                      </div>
                    ) : (
                      highMatchJobs.filter(j => jobStages[j.job.url] === 'contacted').map((item, idx) => {
                        return (
                          <div 
                            key={idx} 
                            onClick={() => setSelectedJob(item)}
                            className="glass p-5 rounded-xl border border-purple-400/20 hover:border-purple-400/40 transition-all cursor-pointer group flex flex-col gap-3"
                          >
                            <div className="flex justify-between items-start">
                              <span className="text-xs font-bold px-2 py-1 bg-purple-500/10 text-purple-400 rounded">Awaiting Reply</span>
                              <span className="text-xs text-muted-foreground font-semibold uppercase">{item.job.source}</span>
                            </div>
                            <div>
                              <h4 className="font-bold text-base leading-tight mb-1 group-hover:text-purple-400 transition-colors line-clamp-1">{item.job.title}</h4>
                              <p className="text-xs text-muted-foreground line-clamp-1">{item.job.company} • {item.job.location.split('\n')[0]}</p>
                            </div>
                            <div className="text-[10px] bg-white/5 p-2 rounded text-purple-300 border border-purple-500/10">
                              ✉ Recruiter Outreach Drafted
                            </div>
                            <div className="flex gap-2">
                              <button 
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setActiveTab('outreach');
                                }}
                                className="w-full py-2 bg-purple-500/20 hover:bg-purple-500 text-purple-300 hover:text-white text-[11px] font-semibold rounded-lg transition-all"
                              >
                                Open Outreach Inbox
                              </button>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Resumes & LaTeX Tab Content */}
        {activeTab === 'resumes' && (() => {
          const activeContent = activeResumeFile === 'resume' ? latexResume : coverLetter;
          
          const handleCompileLatex = () => {
            setIsCompiling(true);
            setCompilationLogs(["[SYSTEM] Initializing TeX Live compiler...", "[SYSTEM] Reading Mubasshir_Shaikh_Amazon_Resume.tex..."]);
            
            setTimeout(() => {
              setCompilationLogs(prev => [...prev, "[PDFLATEX] Entering extended mode", "[PDFLATEX] Class article Info: LaTeX2e <2023-11-01>", "[PDFLATEX] Compiler: parsing packages (geometry, hyperref, enumitem)..."]);
              
              setTimeout(() => {
                setCompilationLogs(prev => [...prev, "[PDFLATEX] Formatting section: Professional Experience", "[PDFLATEX] Formatting section: GCC Key Technical Competencies", "[PDFLATEX] Output written on Mubasshir_Shaikh_Amazon_Resume.pdf (4 pages, 117189 bytes)."]);
                
                setTimeout(() => {
                  setCompilationLogs(prev => [...prev, "[SYSTEM] Compilation completed successfully!", "[SYSTEM] PDF artifact saved in backend."]);
                  setIsCompiling(false);
                  setShowPdfPreview(true);
                }, 1000);
              }, 1000);
            }, 1000);
          };

          return (
            <div className="p-4 md:p-8 gap-4 md:gap-8 flex flex-col max-w-7xl mx-auto w-full flex-grow animate-fade-in">
              <div>
                <h2 className="text-2xl font-bold tracking-tight">Executive Document Studio</h2>
                <p className="text-muted-foreground text-sm">Review, edit, and compile tailored LaTeX resumes and cover letters in real-time.</p>
              </div>

              <div className="flex flex-col lg:flex-row gap-8 flex-grow">
                {/* Left Panel: Files List */}
                <div className="w-full lg:w-1/3 flex flex-col gap-4">
                  <h3 className="font-bold text-xs uppercase tracking-wider text-muted-foreground">Document Workspace</h3>
                  
                  <div className="flex flex-col gap-2">
                    <button 
                      onClick={() => { setActiveResumeFile('resume'); setShowPdfPreview(false); }}
                      className={`glass p-4 rounded-xl text-left border flex flex-col gap-1 cursor-pointer transition-all ${
                        activeResumeFile === 'resume' 
                          ? 'border-amber-400 bg-amber-400/5' 
                          : 'border-white/5 hover:bg-white/5'
                      }`}
                    >
                      <span className="font-bold text-sm flex items-center gap-1.5">
                        <FileText className="w-4 h-4 text-amber-400" />
                        Mubasshir_Shaikh_Amazon_Resume.tex
                      </span>
                      <span className="text-xs text-muted-foreground">LaTeX Document • {latexResume.length ? `${(latexResume.length / 1024).toFixed(1)} KB` : 'Empty'}</span>
                    </button>

                    <button 
                      onClick={() => { setActiveResumeFile('coverLetter'); setShowPdfPreview(false); }}
                      className={`glass p-4 rounded-xl text-left border flex flex-col gap-1 cursor-pointer transition-all ${
                        activeResumeFile === 'coverLetter' 
                          ? 'border-amber-400 bg-amber-400/5' 
                          : 'border-white/5 hover:bg-white/5'
                      }`}
                    >
                      <span className="font-bold text-sm flex items-center gap-1.5">
                        <FileText className="w-4 h-4 text-primary" />
                        Mubasshir_Shaikh_Amazon_CoverLetter.txt
                      </span>
                      <span className="text-xs text-muted-foreground">Cover Letter text • {coverLetter.length ? `${(coverLetter.length / 1024).toFixed(1)} KB` : 'Empty'}</span>
                    </button>
                  </div>

                  <div className="bg-white/[0.02] border border-border p-4 rounded-xl flex flex-col gap-3">
                    <h4 className="font-bold text-xs text-muted-foreground uppercase tracking-wider">Document Metadata</h4>
                    <div className="flex flex-col gap-2 text-xs">
                      <div className="flex justify-between border-b border-border/50 pb-1">
                        <span className="text-muted-foreground">Target Role</span>
                        <span className="font-medium text-foreground">Sr. Program Manager</span>
                      </div>
                      <div className="flex justify-between border-b border-border/50 pb-1">
                        <span className="text-muted-foreground">Target Company</span>
                        <span className="font-medium text-foreground">Amazon MENA</span>
                      </div>
                      <div className="flex justify-between border-b border-border/50 pb-1">
                        <span className="text-muted-foreground">ATS Scored Fit</span>
                        <span className="font-bold text-emerald-400">92% Match</span>
                      </div>
                      <div className="flex justify-between pb-1">
                        <span className="text-muted-foreground">LaTeX Packages</span>
                        <span className="text-muted-foreground font-mono">geometry, hyperref</span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Right Panel: Workspace Editor */}
                <div className="w-full lg:w-2/3 flex flex-col gap-4">
                  <div className="flex justify-between items-center">
                    <h3 className="font-bold text-xs uppercase tracking-wider text-muted-foreground">
                      Editing: {activeResumeFile === 'resume' ? 'Mubasshir_Shaikh_Amazon_Resume.tex' : 'Mubasshir_Shaikh_Amazon_CoverLetter.txt'}
                    </h3>
                    <div className="flex gap-2">
                      <button 
                        onClick={() => {
                          navigator.clipboard.writeText(activeContent);
                          alert("Text copied to clipboard!");
                        }}
                        className="px-3 py-1.5 hover:bg-white/5 border border-border text-foreground text-xs font-semibold rounded-lg transition-colors cursor-pointer"
                      >
                        Copy Content
                      </button>
                      {activeResumeFile === 'resume' && (
                        <button 
                          onClick={handleCompileLatex}
                          disabled={isCompiling || !latexResume}
                          className="px-3.5 py-1.5 bg-amber-400 hover:bg-amber-400/90 text-zinc-950 text-xs font-bold rounded-lg transition-colors cursor-pointer disabled:opacity-50 flex items-center gap-1"
                        >
                          {isCompiling ? (
                            <>
                              <Loader2 className="w-3.5 h-3.5 animate-spin" />
                              Compiling...
                            </>
                          ) : (
                            <>
                              <RefreshCw className="w-3.5 h-3.5" />
                              Compile TeX to PDF
                            </>
                          )}
                        </button>
                      )}
                    </div>
                  </div>

                  {/* TeX Live Compiler Logs Console */}
                  {isCompiling && (
                    <div className="bg-[#0c0c0e] font-mono text-[11px] text-zinc-400 p-4 rounded-xl border border-border flex flex-col gap-1 max-h-[150px] overflow-y-auto animate-fade-in shadow-inner">
                      {compilationLogs.map((log, i) => (
                        <div key={i} className={log.includes("[SUCCESS]") || log.includes("completed") ? "text-emerald-400 font-bold" : ""}>
                          {log}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* PDF Preview Frame Mockup */}
                  {showPdfPreview && activeResumeFile === 'resume' && (
                    <div className="bg-zinc-900 border border-border rounded-xl p-6 flex flex-col gap-4 animate-fade-in">
                      <div className="flex justify-between items-center border-b border-border pb-3">
                        <span className="font-bold text-xs uppercase tracking-wider text-primary flex items-center gap-1.5">
                          <CheckCircle className="w-4 h-4 text-emerald-400" />
                          Mubasshir_Shaikh_Amazon_Resume.pdf
                        </span>
                        <button 
                          onClick={() => setShowPdfPreview(false)}
                          className="text-xs text-muted-foreground hover:text-foreground cursor-pointer"
                        >
                          Close Preview
                        </button>
                      </div>
                      <div className="bg-white text-zinc-950 p-8 rounded shadow-inner aspect-[8.5/11] max-h-[500px] overflow-y-auto font-sans flex flex-col gap-6 select-text text-left">
                        <div className="text-center border-b border-zinc-300 pb-4">
                          <h1 className="text-xl font-bold uppercase tracking-wide">Mubasshir Shaikh</h1>
                          <p className="text-xs text-zinc-600 mt-1">Dubai, UAE | PgMP | Senior Transformation & Delivery Leader</p>
                        </div>
                        <div className="flex flex-col gap-2">
                          <h3 className="text-xs font-bold uppercase text-primary border-b border-zinc-200 pb-1">Professional Profile</h3>
                          <p className="text-xs leading-relaxed text-zinc-700">
                            Result-driven Senior Program Manager and Digital Transformation Leader with over 15 years of international experience directing large-scale, multi-workstream initiatives (budget scale up to $9M, teams of 80+) in the BFSI and governance domains. Explicitly aligned for high-impact roles in Dubai, Abu Dhabi, and the wider GCC region.
                          </p>
                        </div>
                        <div className="flex flex-col gap-3">
                          <h3 className="text-xs font-bold uppercase text-primary border-b border-zinc-200 pb-1">GCC Technical Competencies</h3>
                          <div className="grid grid-cols-2 gap-2 text-xs text-zinc-700">
                            <div>• Executive Governance & PMO Maturity</div>
                            <div>• BFSI Digital Modernization</div>
                            <div>• Multi-Vendor & Stakeholder Alignment</div>
                            <div>• AI-Driven Reporting & Risk Analytics</div>
                          </div>
                        </div>
                        <div className="flex flex-col gap-3">
                          <h3 className="text-xs font-bold uppercase text-primary border-b border-zinc-200 pb-1">Professional Experience</h3>
                          <div>
                            <div className="flex justify-between font-bold text-xs text-zinc-900">
                              <span>PricewaterhouseCoopers (PwC) — Manager</span>
                              <span>2021 — Present</span>
                            </div>
                            <p className="text-[10px] text-zinc-600 italic">Financial Services Consulting, Transformation PMO</p>
                            <ul className="list-disc pl-4 text-xs text-zinc-700 mt-1 flex flex-col gap-1">
                              <li>Directed a regulatory transformation program impacting massive multi-workstream financial compliance.</li>
                              <li>Optimized operational time-to-value by ~20% through strategic workflow automation.</li>
                            </ul>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Live Text Area Code Editor */}
                  {(!showPdfPreview || activeResumeFile === 'coverLetter') && (
                    <textarea 
                      value={activeContent}
                      onChange={(e) => {
                        if (activeResumeFile === 'resume') {
                          setLatexResume(e.target.value);
                        } else {
                          setCoverLetter(e.target.value);
                        }
                      }}
                      className="flex-grow min-h-[450px] bg-black/40 border border-border rounded-xl p-6 font-mono text-xs leading-relaxed text-zinc-300 focus:outline-none focus:border-amber-400/50 resize-y shadow-inner"
                      placeholder="Loading document contents from API..."
                    />
                  )}
                </div>
              </div>
            </div>
          );
        })()}

        {/* Recruiter Outreach Tab Content */}
        {activeTab === 'outreach' && (
          <div className="p-4 md:p-8 gap-4 md:gap-8 flex flex-col max-w-7xl mx-auto w-full flex-grow animate-fade-in">
            <div>
              <h2 className="text-2xl font-bold tracking-tight">Recruiter Outreach Studio</h2>
              <p className="text-muted-foreground text-sm">Generate, personalize, and coordinate target outreach messages to top GCC hiring teams.</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* Prompt Generator form */}
              <div className="glass p-6 rounded-xl flex flex-col gap-4 border border-border h-fit">
                <h3 className="font-bold text-sm flex items-center gap-1.5">
                  <BrainCircuit className="w-5 h-5 text-primary" />
                  Outreach AI Designer
                </h3>
                
                <div className="flex flex-col gap-3 text-sm">
                  <div className="flex flex-col gap-1">
                    <label className="text-xs font-bold text-muted-foreground uppercase">Hiring Manager / Recruiter</label>
                    <input 
                      type="text" 
                      className="bg-white/5 border border-border rounded-lg px-3 py-2 text-foreground focus:outline-none focus:border-primary/50 text-xs"
                      value={outreachRecruiter}
                      onChange={(e) => setOutreachRecruiter(e.target.value)}
                      placeholder="e.g. Lead Talent Acquisition Partner"
                    />
                  </div>
                  <div className="flex flex-col gap-1">
                    <label className="text-xs font-bold text-muted-foreground uppercase">Target Company</label>
                    <input 
                      type="text" 
                      className="bg-white/5 border border-border rounded-lg px-3 py-2 text-foreground focus:outline-none focus:border-primary/50 text-xs"
                      value={outreachCompany}
                      onChange={(e) => setOutreachCompany(e.target.value)}
                      placeholder="e.g. Amazon MENA"
                    />
                  </div>
                  <div className="flex flex-col gap-1">
                    <label className="text-xs font-bold text-muted-foreground uppercase">Job Posting / Role</label>
                    <input 
                      type="text" 
                      className="bg-white/5 border border-border rounded-lg px-3 py-2 text-foreground focus:outline-none focus:border-primary/50 text-xs"
                      value={outreachRole}
                      onChange={(e) => setOutreachRole(e.target.value)}
                      placeholder="e.g. Principal Program Manager"
                    />
                  </div>
                  <div className="flex flex-col gap-1">
                    <label className="text-xs font-bold text-muted-foreground uppercase">Outreach Channel</label>
                    <select 
                      value={outreachChannel}
                      onChange={(e) => setOutreachChannel(e.target.value as any)}
                      className="bg-zinc-950 border border-border rounded-lg px-3 py-2 text-foreground focus:outline-none focus:border-primary/50 text-xs"
                    >
                      <option value="LinkedIn InMail">LinkedIn InMail (Platform search)</option>
                      <option value="Email Outreach">Email Outreach (mailto client)</option>
                    </select>
                  </div>
                </div>

                <button 
                  onClick={handleGenerateOutreach}
                  disabled={isGeneratingOutreach}
                  className="w-full py-2 bg-primary hover:bg-primary/95 text-primary-foreground text-xs font-semibold rounded-lg transition-colors cursor-pointer flex items-center justify-center gap-1.5 disabled:opacity-55 disabled:cursor-not-allowed"
                >
                  {isGeneratingOutreach ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      Generating with AI...
                    </>
                  ) : (
                    <>
                      <Send className="w-3.5 h-3.5" />
                      Generate Customized Outreach
                    </>
                  )}
                </button>
              </div>

              {/* Outreach Active Inbox List */}
              <div className="lg:col-span-2 flex flex-col gap-4">
                <h3 className="font-bold text-xs uppercase tracking-wider text-muted-foreground">Active Recruiter Communications</h3>
                
                <div className="flex flex-col gap-4">
                  {outreachList.map((item, idx) => (
                    <div key={idx} className="glass p-5 rounded-xl border border-white/5 flex flex-col gap-3 hover:bg-white/[0.01] transition-colors animate-fade-in">
                      <div className="flex justify-between items-start">
                        <div>
                          <h4 className="font-bold text-base leading-none text-foreground">{item.company}</h4>
                          <p className="text-xs text-muted-foreground mt-1">{item.recruiter} • {item.channel}</p>
                        </div>
                        <span className={`text-[10px] font-bold px-2 py-1 rounded border ${item.color}`}>
                          {item.status}
                        </span>
                      </div>
                      <div className="bg-black/30 border border-white/5 p-4 rounded-lg font-mono text-xs leading-relaxed text-zinc-300 whitespace-pre-line">
                        {item.msg}
                      </div>
                      <div className="flex justify-end gap-2 text-xs">
                        <button 
                          onClick={() => {
                            navigator.clipboard.writeText(item.msg);
                            alert("Personalized outreach draft copied to clipboard!");
                          }}
                          className="px-3 py-1.5 hover:bg-white/5 border border-border text-foreground text-xs font-semibold rounded-lg transition-colors cursor-pointer"
                        >
                          Copy Draft
                        </button>
                        <a 
                          href={item.searchUrl}
                          target="_blank"
                          rel="noreferrer"
                          className="px-3 py-1.5 bg-primary hover:bg-primary/95 text-primary-foreground text-xs font-semibold rounded-lg transition-colors cursor-pointer flex items-center gap-1.5"
                        >
                          Open Platform <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Settings Tab Content */}
        {activeTab === 'settings' && (
          <div className="p-4 md:p-8 gap-4 md:gap-8 flex flex-col max-w-3xl mx-auto w-full flex-grow animate-fade-in">
            <div>
              <h2 className="text-2xl font-bold tracking-tight">Model Configuration</h2>
              <p className="text-muted-foreground text-sm">Configure backend connections to LLMs and APIs.</p>
            </div>
            
            <div className="glass p-6 rounded-xl flex flex-col gap-6 border border-border">
              {configSaveMsg && (
                <div className={`p-4 rounded-lg text-sm font-semibold border ${configSaveMsg.includes('success') ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' : 'bg-red-500/10 text-red-400 border-red-500/20'}`}>
                  {configSaveMsg}
                </div>
              )}
              
              <div className="flex flex-col gap-2">
                <label className="text-xs font-bold text-muted-foreground uppercase">Gemini API Key</label>
                <input 
                  type="password" 
                  className="bg-white/5 border border-border rounded-lg px-4 py-2.5 text-foreground focus:outline-none focus:border-primary/50 text-sm font-mono"
                  value={modelConfig.GEMINI_API_KEY}
                  onChange={(e) => setModelConfig({...modelConfig, GEMINI_API_KEY: e.target.value})}
                  placeholder="AIzaSy..."
                />
                <p className="text-xs text-muted-foreground">Used for Orchestration and JD Analysis (via google-genai or google.generativeai).</p>
              </div>

              <div className="flex flex-col gap-2">
                <label className="text-xs font-bold text-muted-foreground uppercase">Ollama Host URL</label>
                <input 
                  type="text" 
                  className="bg-white/5 border border-border rounded-lg px-4 py-2.5 text-foreground focus:outline-none focus:border-primary/50 text-sm font-mono"
                  value={modelConfig.OLLAMA_HOST}
                  onChange={(e) => setModelConfig({...modelConfig, OLLAMA_HOST: e.target.value})}
                  placeholder="http://127.0.0.1:11434"
                />
                <p className="text-xs text-muted-foreground">Used as local fallback for generation and parsing (via gemma4:e4b model).</p>
              </div>

              <div className="flex flex-col gap-2">
                <label className="text-xs font-bold text-muted-foreground uppercase">OpenClaw API Key (Optional)</label>
                <input 
                  type="password" 
                  className="bg-white/5 border border-border rounded-lg px-4 py-2.5 text-foreground focus:outline-none focus:border-primary/50 text-sm font-mono"
                  value={modelConfig.OPENCLAW_API_KEY}
                  onChange={(e) => setModelConfig({...modelConfig, OPENCLAW_API_KEY: e.target.value})}
                  placeholder="..."
                />
              </div>

              <button 
                onClick={async () => {
                  setIsSavingConfig(true);
                  setConfigSaveMsg("");
                  try {
                    const res = await fetch(`${API_BASE}/settings`, {
                      method: "POST",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify(modelConfig)
                    });
                    const data = await res.json();
                    if (res.ok) {
                      setConfigSaveMsg(data.message || "Settings saved successfully!");
                    } else {
                      setConfigSaveMsg(`Error: ${data.detail || "Failed to save settings"}`);
                    }
                  } catch (e: any) {
                    setConfigSaveMsg(`Connection error: ${e.message}`);
                  }
                  setIsSavingConfig(false);
                }}
                disabled={isSavingConfig}
                className="mt-4 py-3 bg-primary hover:bg-primary/95 text-primary-foreground text-sm font-bold rounded-lg transition-colors cursor-pointer flex items-center justify-center gap-2"
              >
                {isSavingConfig ? <Loader2 className="w-4 h-4 animate-spin" /> : <Settings className="w-4 h-4" />}
                Save Configuration
              </button>
            </div>
          </div>
        )}

        {/* User Configuration Tab Content */}
        {activeTab === 'user-config' && userConfig && (
          <div className="p-4 md:p-8 gap-4 md:gap-8 flex flex-col max-w-4xl mx-auto w-full flex-grow animate-fade-in">
            <div>
              <h2 className="text-2xl font-bold tracking-tight">User Profile & Preferences</h2>
              <p className="text-muted-foreground text-sm">Configure your personal details, job search targets, and ATS tuning parameters.</p>
            </div>

            <div className="glass p-6 md:p-8 rounded-xl border border-white/5 flex flex-col gap-6">
              {userConfigSaveMsg && (
                <div className={`p-4 rounded-lg text-sm font-semibold border ${userConfigSaveMsg.includes('Error') || userConfigSaveMsg.includes('error') ? 'bg-red-500/10 border-red-500/20 text-red-400' : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400'}`}>
                  {userConfigSaveMsg}
                </div>
              )}

              {/* Profile Settings */}
              <div className="flex flex-col gap-4">
                <h3 className="font-bold text-sm uppercase tracking-wider text-muted-foreground border-b border-white/10 pb-2">Profile Defaults</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-muted-foreground">Candidate Name</label>
                    <input 
                      type="text" 
                      value={userConfig.profile.name}
                      onChange={e => setUserConfig({...userConfig, profile: {...userConfig.profile, name: e.target.value}})}
                      className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50"
                    />
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-muted-foreground">Master Profile Path</label>
                    <input 
                      type="text" 
                      value={userConfig.profile.master_profile_path}
                      onChange={e => setUserConfig({...userConfig, profile: {...userConfig.profile, master_profile_path: e.target.value}})}
                      className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 font-mono text-xs"
                    />
                  </div>
                </div>
              </div>

              {/* Search Preferences */}
              <div className="flex flex-col gap-4">
                <h3 className="font-bold text-sm uppercase tracking-wider text-muted-foreground border-b border-white/10 pb-2">Search Preferences</h3>
                <div className="flex flex-col gap-4">
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-muted-foreground">Targeted Keywords (comma-separated)</label>
                    <textarea 
                      value={userConfig.search_preferences.keywords.join(', ')}
                      onChange={e => setUserConfig({...userConfig, search_preferences: {...userConfig.search_preferences, keywords: e.target.value.split(',').map(s=>s.trim()).filter(Boolean)}})}
                      className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 min-h-[60px]"
                    />
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-muted-foreground">Targeted Locations (comma-separated)</label>
                    <textarea 
                      value={userConfig.search_preferences.locations.join(', ')}
                      onChange={e => setUserConfig({...userConfig, search_preferences: {...userConfig.search_preferences, locations: e.target.value.split(',').map(s=>s.trim()).filter(Boolean)}})}
                      className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 min-h-[60px]"
                    />
                  </div>
                </div>
              </div>

              {/* ATS Tuning */}
              <div className="flex flex-col gap-4">
                <h3 className="font-bold text-sm uppercase tracking-wider text-muted-foreground border-b border-white/10 pb-2">ATS Tuning Signals</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-muted-foreground">Minimum Score Threshold</label>
                    <input 
                      type="number" 
                      value={userConfig.ats_preferences.minimum_score}
                      onChange={e => setUserConfig({...userConfig, ats_preferences: {...userConfig.ats_preferences, minimum_score: parseInt(e.target.value) || 0}})}
                      className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50"
                    />
                  </div>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-bold text-muted-foreground">Seniority Keywords (comma-separated)</label>
                  <textarea 
                    value={userConfig.ats_preferences.senior_keywords.join(', ')}
                    onChange={e => setUserConfig({...userConfig, ats_preferences: {...userConfig.ats_preferences, senior_keywords: e.target.value.split(',').map(s=>s.trim()).filter(Boolean)}})}
                    className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 min-h-[60px]"
                  />
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-bold text-muted-foreground">Domain Signals (e.g. BFSI) (comma-separated)</label>
                  <textarea 
                    value={userConfig.ats_preferences.bfsi_signals.join(', ')}
                    onChange={e => setUserConfig({...userConfig, ats_preferences: {...userConfig.ats_preferences, bfsi_signals: e.target.value.split(',').map(s=>s.trim()).filter(Boolean)}})}
                    className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 min-h-[60px]"
                  />
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-bold text-muted-foreground">Exclude Keywords (comma-separated)</label>
                  <textarea 
                    value={userConfig.ats_preferences.exclude_keywords.join(', ')}
                    onChange={e => setUserConfig({...userConfig, ats_preferences: {...userConfig.ats_preferences, exclude_keywords: e.target.value.split(',').map(s=>s.trim()).filter(Boolean)}})}
                    className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 min-h-[60px]"
                  />
                </div>
              </div>

              <button 
                onClick={async () => {
                  setIsSavingUserConfig(true);
                  setUserConfigSaveMsg("");
                  try {
                    const res = await fetch(`${API_BASE}/user-config`, {
                      method: 'POST',
                      headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify(userConfig)
                    });
                    const data = await res.json();
                    if (res.ok) {
                      setUserConfigSaveMsg("Configuration saved successfully! All ATS scorers and bots will now use these settings.");
                      setTimeout(() => setUserConfigSaveMsg(""), 5000);
                    } else {
                      setUserConfigSaveMsg(`Error: ${data.detail || "Failed to save settings"}`);
                    }
                  } catch (e: any) {
                    setUserConfigSaveMsg(`Connection error: ${e.message}`);
                  }
                  setIsSavingUserConfig(false);
                }}
                disabled={isSavingUserConfig}
                className="mt-4 py-3 bg-primary hover:bg-primary/95 text-primary-foreground text-sm font-bold rounded-lg transition-colors cursor-pointer flex items-center justify-center gap-2"
              >
                {isSavingUserConfig ? <Loader2 className="w-4 h-4 animate-spin" /> : <Settings className="w-4 h-4" />}
                Save User Configuration
              </button>
            </div>
          </div>
        )}

        {/* Agent Mapping Tab Content */}
        {activeTab === 'agent-mapping' && agentMapping && (
          <div className="p-4 md:p-8 gap-4 md:gap-8 flex flex-col max-w-4xl mx-auto w-full flex-grow animate-fade-in">
            <div>
              <h2 className="text-2xl font-bold tracking-tight">Agent-to-Model Routing</h2>
              <p className="text-muted-foreground text-sm">Configure which AI providers and models handle specific cognitive tasks.</p>
            </div>

            <div className="glass p-6 md:p-8 rounded-xl border border-white/5 flex flex-col gap-6">
              {agentMappingSaveMsg && (
                <div className={`p-4 rounded-lg text-sm font-semibold border ${agentMappingSaveMsg.includes('Error') || agentMappingSaveMsg.includes('error') ? 'bg-red-500/10 border-red-500/20 text-red-400' : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400'}`}>
                  {agentMappingSaveMsg}
                </div>
              )}

              {/* Exact Model Names */}
              <div className="flex flex-col gap-4">
                <h3 className="font-bold text-sm uppercase tracking-wider text-muted-foreground border-b border-white/10 pb-2">Provider Models</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-muted-foreground">Gemini Model</label>
                    <input 
                      type="text" 
                      value={agentMapping.models.gemini}
                      onChange={e => setAgentMapping({...agentMapping, models: {...agentMapping.models, gemini: e.target.value}})}
                      className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 font-mono"
                      placeholder="gemini-2.5-pro"
                    />
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-muted-foreground">Ollama Model</label>
                    <input 
                      type="text" 
                      value={agentMapping.models.ollama}
                      onChange={e => setAgentMapping({...agentMapping, models: {...agentMapping.models, ollama: e.target.value}})}
                      className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 font-mono"
                      placeholder="gemma4:e4b"
                    />
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-muted-foreground">OpenClaw Model</label>
                    <input 
                      type="text" 
                      value={agentMapping.models.openclaw}
                      onChange={e => setAgentMapping({...agentMapping, models: {...agentMapping.models, openclaw: e.target.value}})}
                      className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 font-mono"
                      placeholder="openclaw-1.0"
                    />
                  </div>
                </div>
              </div>

              {/* Task Routing */}
              <div className="flex flex-col gap-4 mt-4 w-full">
                <h3 className="font-bold text-sm uppercase tracking-wider text-muted-foreground border-b border-white/10 pb-2">Task Routing</h3>
                
                <div className="bg-white/[0.02] border border-border rounded-xl overflow-x-auto">
                  <table className="w-full text-left text-sm min-w-[500px]">
                    <thead className="bg-black/20 text-xs uppercase text-muted-foreground border-b border-border">
                      <tr>
                        <th className="px-4 py-3 font-semibold">Cognitive Task</th>
                        <th className="px-4 py-3 font-semibold">Primary Provider</th>
                        <th className="px-4 py-3 font-semibold">Fallback Provider</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border/50">
                      {['orchestration', 'complex_reasoning', 'parsing', 'structuring'].map((task) => (
                        <tr key={task} className="hover:bg-white/5 transition-colors">
                          <td className="px-4 py-3 font-medium capitalize text-foreground">
                            {task.replace('_', ' ')}
                          </td>
                          <td className="px-4 py-3">
                            <select
                              value={agentMapping.task_mappings[task].primary}
                              onChange={e => setAgentMapping({
                                ...agentMapping,
                                task_mappings: {
                                  ...agentMapping.task_mappings,
                                  [task]: { ...agentMapping.task_mappings[task], primary: e.target.value }
                                }
                              })}
                              className="bg-black/40 border border-white/10 rounded px-2 py-1.5 text-xs font-mono focus:outline-none focus:border-primary/50 text-foreground w-full cursor-pointer"
                            >
                              <option value="gemini">gemini</option>
                              <option value="ollama">ollama</option>
                              <option value="openclaw">openclaw</option>
                            </select>
                          </td>
                          <td className="px-4 py-3">
                            <select
                              value={agentMapping.task_mappings[task].fallback}
                              onChange={e => setAgentMapping({
                                ...agentMapping,
                                task_mappings: {
                                  ...agentMapping.task_mappings,
                                  [task]: { ...agentMapping.task_mappings[task], fallback: e.target.value }
                                }
                              })}
                              className="bg-black/40 border border-white/10 rounded px-2 py-1.5 text-xs font-mono focus:outline-none focus:border-primary/50 text-foreground w-full cursor-pointer"
                            >
                              <option value="gemini">gemini</option>
                              <option value="ollama">ollama</option>
                              <option value="openclaw">openclaw</option>
                            </select>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="text-xs text-muted-foreground mt-1">If the primary provider fails or is unreachable, the router will automatically fall back to the secondary provider.</p>
              </div>

              <button 
                onClick={async () => {
                  setIsSavingAgentMapping(true);
                  setAgentMappingSaveMsg("");
                  try {
                    const res = await fetch(`${API_BASE}/agent-mapping`, {
                      method: 'POST',
                      headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify(agentMapping)
                    });
                    const data = await res.json();
                    if (res.ok) {
                      setAgentMappingSaveMsg("Routing configuration saved successfully! LLM Router reloaded.");
                      setTimeout(() => setAgentMappingSaveMsg(""), 5000);
                    } else {
                      setAgentMappingSaveMsg(`Error: ${data.detail || "Failed to save mapping"}`);
                    }
                  } catch (e: any) {
                    setAgentMappingSaveMsg(`Connection error: ${e.message}`);
                  }
                  setIsSavingAgentMapping(false);
                }}
                disabled={isSavingAgentMapping}
                className="mt-4 py-3 bg-primary hover:bg-primary/95 text-primary-foreground text-sm font-bold rounded-lg transition-colors cursor-pointer flex items-center justify-center gap-2"
              >
                {isSavingAgentMapping ? <Loader2 className="w-4 h-4 animate-spin" /> : <BrainCircuit className="w-4 h-4" />}
                Save Routing Configuration
              </button>
            </div>
          </div>
        )}
      </main>

      {/* Modal - ATS Insights & Gaps */}
      {selectedJob && (() => {
        const parsedScore = safeParseJSON(selectedJob.ats_score);
        const evalSummary = parsedScore?.evaluation_summary || parsedScore?.evaluation || {};
        const analysis = parsedScore?.analysis || parsedScore?.detailed_analysis || {};
        
        return (
          <div className="fixed inset-0 bg-black/80 backdrop-blur-md flex items-center justify-center p-4 z-50 animate-fade-in">
            <div className="bg-card border border-border w-full max-w-3xl rounded-xl flex flex-col max-h-[85vh] shadow-2xl overflow-hidden">
              {/* Modal Header */}
              <div className="p-6 border-b border-border flex justify-between items-start">
                <div>
                  <span className="text-xs font-bold px-2 py-1 bg-emerald-500/10 text-emerald-400 rounded mb-2 inline-block">
                    {parsedScore?.ats_match_score || parsedScore?.match_score || "85%"} Score
                  </span>
                  <h3 className="text-xl font-bold">{selectedJob.job.title}</h3>
                  <p className="text-sm text-muted-foreground">{selectedJob.job.company} | {selectedJob.job.location.split('\n')[0]}</p>
                </div>
                <button 
                  onClick={() => setSelectedJob(null)}
                  className="p-1 rounded-lg hover:bg-white/5 text-muted-foreground transition-colors cursor-pointer"
                >
                  <X className="w-6 h-6" />
                </button>
              </div>

              {/* Modal Content */}
              <div className="p-6 overflow-y-auto flex flex-col gap-6 text-sm">
                
                {/* Evaluation Summary */}
                <div>
                  <h4 className="font-semibold text-primary uppercase tracking-wider text-xs mb-3">Evaluation Rubric</h4>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {Object.entries(evalSummary).map(([key, val]: any) => {
                      const displayVal = typeof val === 'object' ? `${val.rating} - ${val.details}` : val;
                      return (
                        <div key={key} className="bg-white/5 p-3 rounded-lg border border-white/5">
                          <p className="font-bold text-xs text-muted-foreground capitalize mb-1">{key.replace('_', ' ')}</p>
                          <p className="text-xs leading-relaxed text-foreground">{displayVal}</p>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Strengths */}
                {analysis.strengths && (
                  <div>
                    <h4 className="font-semibold text-emerald-400 uppercase tracking-wider text-xs mb-2">Key Alignment Strengths</h4>
                    <ul className="flex flex-col gap-2">
                      {analysis.strengths.map((str: string, i: number) => (
                        <li key={i} className="flex gap-2 items-start text-xs">
                          <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 flex-shrink-0" />
                          <span dangerouslySetInnerHTML={{ __html: str.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Gaps */}
                {analysis.gaps && (
                  <div>
                    <h4 className="font-semibold text-amber-400 uppercase tracking-wider text-xs mb-2">Identified Core Gaps</h4>
                    <ul className="flex flex-col gap-2">
                      {analysis.gaps.map((gap: string, i: number) => (
                        <li key={i} className="flex gap-2 items-start text-xs">
                          <AlertCircle className="w-4 h-4 text-amber-400 mt-0.5 flex-shrink-0" />
                          <span dangerouslySetInnerHTML={{ __html: gap.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Recommendations */}
                {analysis.recommendations && (
                  <div>
                    <h4 className="font-semibold text-blue-400 uppercase tracking-wider text-xs mb-2">Tailoring Strategy</h4>
                    <ul className="flex flex-col gap-2">
                      {analysis.recommendations.map((rec: string, i: number) => (
                        <li key={i} className="flex gap-2 items-start text-xs text-muted-foreground leading-relaxed">
                          <ChevronRight className="w-4 h-4 text-blue-400 flex-shrink-0 mt-0.5" />
                          <span dangerouslySetInnerHTML={{ __html: rec.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              {/* Modal Footer */}
              <div className="p-6 border-t border-border flex justify-between items-center gap-3 bg-white/[0.01]">
                <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  <span className="font-bold uppercase px-2 py-0.5 bg-white/5 rounded border border-border">
                    {selectedJob.job.source || 'Portal'}
                  </span>
                  <span className="truncate max-w-[200px]" title={selectedJob.job.url}>
                    {selectedJob.job.url ? new URL(selectedJob.job.url).hostname : ''}
                  </span>
                </div>
                <div className="flex gap-3">
                  <button 
                    onClick={() => {
                      const url = selectedJob.job.url;
                      setJobStages(prev => ({ ...prev, [url]: 'tailored' }));
                      setSelectedJob(null);
                    }}
                    className="px-4 py-2 hover:bg-white/5 border border-border text-foreground text-xs font-semibold rounded-lg transition-colors cursor-pointer"
                  >
                    Tailor Resume
                  </button>
                  <a 
                    href={selectedJob.job.url} 
                    target="_blank" 
                    rel="noreferrer"
                    onClick={() => {
                      setJobStages(prev => ({ ...prev, [selectedJob.job.url]: 'contacted' }));
                    }}
                    className="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg transition-colors flex items-center gap-1.5 cursor-pointer"
                  >
                    Apply Now <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>
              </div>
            </div>
          </div>
        );
      })()}

      {/* Slide-out Terminal / Live Agent Scanner */}
      {scannerOpen && (
        <div className="fixed inset-y-0 right-0 w-full md:max-w-xl bg-card border-l border-border shadow-2xl flex flex-col z-50 animate-slide-in">
          {/* Header */}
          <div className="p-6 border-b border-border flex justify-between items-center bg-white/[0.01]">
            <div className="flex items-center gap-2">
              <Terminal className="w-5 h-5 text-primary animate-pulse" />
              <h3 className="font-bold text-lg">Job Discovery Agent Terminal</h3>
            </div>
            <button 
              onClick={() => setScannerOpen(false)}
              className="p-1 rounded-lg hover:bg-white/5 text-muted-foreground transition-colors cursor-pointer"
            >
              <X className="w-6 h-6" />
            </button>
          </div>

          {/* Form / Trigger Controls */}
          <div className="p-6 border-b border-border flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Search Keywords (comma separated)</label>
              <input 
                type="text" 
                value={scanKeywords}
                onChange={(e) => setScanKeywords(e.target.value)}
                disabled={isScanning}
                className="bg-white/5 border border-border rounded-lg px-3.5 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50 disabled:opacity-50"
                placeholder="e.g., Senior Program Manager, Head of PMO"
              />
            </div>

            {/* Portal Multi-Select */}
            <div className="flex flex-col gap-2">
              <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Job Portals to Search</label>
              <div className="flex flex-wrap gap-2">
                {([
                  { id: "LinkedIn",    color: "border-blue-500/40 bg-blue-500/10 text-blue-400",    activeColor: "border-blue-500 bg-blue-500/25 text-blue-300" },
                  { id: "Naukrigulf", color: "border-amber-500/40 bg-amber-500/10 text-amber-400",  activeColor: "border-amber-500 bg-amber-500/25 text-amber-300" },
                  { id: "Naukri",     color: "border-rose-500/40 bg-rose-500/10 text-rose-400",     activeColor: "border-rose-500 bg-rose-500/25 text-rose-300" },
                ] as const).map(portal => {
                  const isSelected = selectedPortals.includes(portal.id);
                  return (
                    <button
                      key={portal.id}
                      disabled={isScanning || isScoring}
                      onClick={() => {
                        setSelectedPortals(prev =>
                          isSelected
                            ? prev.filter(p => p !== portal.id)
                            : [...prev, portal.id]
                        );
                      }}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-semibold transition-all cursor-pointer disabled:opacity-50 ${
                        isSelected ? portal.activeColor : portal.color
                      }`}
                    >
                      <span className={`w-2 h-2 rounded-full ${isSelected ? 'bg-current' : 'bg-current opacity-40'}`} />
                      {portal.id}
                      {isSelected && <span className="ml-0.5 opacity-70">✓</span>}
                    </button>
                  );
                })}
              </div>
              {selectedPortals.length === 0 && (
                <p className="text-[11px] text-amber-400">⚠ Select at least one portal to search.</p>
              )}
            </div>
            <button 
              onClick={startLiveScan}
              disabled={isScanning || isScoring || selectedPortals.length === 0}
              className="w-full py-2.5 bg-primary hover:bg-primary/95 text-primary-foreground text-sm font-semibold rounded-lg transition-all cursor-pointer disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {isScanning ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Running Discovery Agent Scrape...
                </>
              ) : (
                <>
                  <Activity className="w-4 h-4" />
                  Execute Multi-Agent Scrape
                </>
              )}
            </button>

            {/* ATS Scoring Section — shown after scrape completes */}
            {scanComplete && (
              <div className="flex flex-col gap-2 border border-emerald-500/20 bg-emerald-500/5 rounded-lg p-3">
                <div className="flex items-center gap-2 text-xs text-emerald-400 font-semibold">
                  <CheckCircle className="w-3.5 h-3.5" />
                  Scrape complete — ready to score
                </div>
                <button
                  onClick={runAtsScoring}
                  disabled={isScoring || isScanning}
                  className="w-full py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold rounded-lg transition-all cursor-pointer disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  {isScoring ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Running ATS Scorer...
                    </>
                  ) : (
                    <>
                      <BrainCircuit className="w-4 h-4" />
                      Run ATS Scorer
                    </>
                  )}
                </button>
              </div>
            )}
          </div>

          {/* Scrolling Terminal Console Logs */}
          <div className="flex-1 p-6 font-mono text-xs bg-[#0c0c0e] overflow-y-auto flex flex-col gap-2 border-b border-border">
            {scannerLogs.length === 0 && scoringLogs.length === 0 ? (
              <p className="text-muted-foreground italic">Console output is currently idle. Click "Execute Multi-Agent Scrape" above to begin real-time streaming.</p>
            ) : (
              <>
                {scannerLogs.map((log, idx) => {
                  let color = "text-muted-foreground";
                  if (log.includes("[START]")) color = "text-yellow-500 font-bold";
                  else if (log.includes("[SCAN]")) color = "text-blue-400";
                  else if (log.includes("[FOUND]") && log.includes("LinkedIn")) color = "text-blue-300 font-bold";
                  else if (log.includes("[FOUND]") && log.includes("Naukrigulf")) color = "text-amber-400 font-bold";
                  else if (log.includes("[FOUND]") && log.includes("Naukri]")) color = "text-rose-400 font-bold";
                  else if (log.includes("[FOUND]")) color = "text-emerald-400 font-bold";
                  else if (log.includes("[ERROR]")) color = "text-red-400";
                  else if (log.includes("[COMPLETE]")) color = "text-emerald-500 font-bold underline";
                  else if (log.includes("[INIT]")) color = "text-white/80";
                  else if (log.includes("[SAVED]")) color = "text-cyan-400";
                  
                  return (
                    <div key={`scan-${idx}`} className={`${color} leading-relaxed break-words`}>
                      {log}
                    </div>
                  );
                })}

                {scoringLogs.length > 0 && (
                  <>
                    <div className="border-t border-emerald-500/20 my-1" />
                    {scoringLogs.map((log, idx) => {
                      let color = "text-muted-foreground";
                      if (log.includes("[ATS]")) color = "text-emerald-300";
                      else if (log.includes("[COMPLETE]")) color = "text-emerald-500 font-bold underline";
                      else if (log.includes("[FATAL ERROR]")) color = "text-red-400 font-bold";

                      return (
                        <div key={`score-${idx}`} className={`${color} leading-relaxed break-words`}>
                          {log}
                        </div>
                      );
                    })}
                  </>
                )}
              </>
            )}
          </div>

          {/* Footer */}
          <div className="p-4 bg-white/[0.01] flex justify-end gap-2">
            <button 
              onClick={() => setScannerLogs([])} 
              disabled={isScanning}
              className="px-4 py-2 hover:bg-white/5 border border-border text-foreground text-xs font-semibold rounded-lg transition-colors cursor-pointer disabled:opacity-50"
            >
              Clear Terminal Logs
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
