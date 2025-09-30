"use client";

import Link from "next/link";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { NewDemoButton } from "@/components/NewDemoButton";
import { FileUpload } from "@/components/FileUpload";
import { Mic2, Cpu, Play, Pause, Check, Square, Pencil, Save, ChevronLeft, ChevronRight, History as HistoryIcon } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type UploadResponse = {
  job_id: string;
  video_url: string;
  steps_url: string;
  captions_url: string;
  audio_url: string;
};

type Step = { name: string; start_ms: number; end_ms: number };

const Waveform = dynamic(() => import('../Waveform'), { ssr: false });

export default function Home() {
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [mediaRecorder, setMediaRecorder] = useState<MediaRecorder | null>(null);
  const [chunks, setChunks] = useState<Blob[]>([]);
  const [busy, setBusy] = useState(false);
  const [jobId, setJobId] = useState<string | null>(null);
  const [progress, setProgress] = useState<number>(0);
  const [stage, setStage] = useState<string>("");
  const [result, setResult] = useState<UploadResponse | null>(null);
  const [voice, setVoice] = useState("Algenib");
  const [model, setModel] = useState("gemini-flash-latest");
  const [ttsModel, setTtsModel] = useState("gemini-2.5-flash-preview-tts");
  const [geminiApiKey, setGeminiApiKey] = useState("");
  const [title, setTitle] = useState("");
  const [voiceDropdownOpen, setVoiceDropdownOpen] = useState(false);
  const [playingVoice, setPlayingVoice] = useState<string | null>(null);
  const [elapsedTime, setElapsedTime] = useState<number>(0);
  const [isProcessing, setIsProcessing] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const resultRef = useRef<HTMLVideoElement>(null);
  const voiceButtonRef = useRef<HTMLButtonElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const [retryingJobs, setRetryingJobs] = useState(new Set());

  // Inline caption editing state for Result panel
  const [captions, setCaptions] = useState<Step[]>([]);
  const [isEditingCaptions, setIsEditingCaptions] = useState(false);
  const [currentMs, setCurrentMs] = useState<number>(0);
  const [activeCaptionIndex, setActiveCaptionIndex] = useState<number>(-1);
  const [renderingEdited, setRenderingEdited] = useState(false);
  const [bgColor, setBgColor] = useState<string>("#000000");
  const [canvasW, setCanvasW] = useState<number>(1280);
  const [canvasH, setCanvasH] = useState<number>(720);
  const [overlays, setOverlays] = useState<any[]>([]);
  const [segments, setSegments] = useState<{ id: string; start_ms: number; end_ms: number }[]>([]);
  const [segmentMode, setSegmentMode] = useState<boolean>(false);
  const [trimStart, setTrimStart] = useState<number | "">("");
  const [trimEnd, setTrimEnd] = useState<number | "">("");

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream;
      videoRef.current.play().catch(() => {});
    }
  }, [stream]);

  // Timer effect for processing time
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (isProcessing) {
      interval = setInterval(() => {
        setElapsedTime(prev => prev + 0.1);
      }, 100);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [isProcessing]);

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (
        dropdownRef.current && 
        !dropdownRef.current.contains(event.target as Node) &&
        voiceButtonRef.current &&
        !voiceButtonRef.current.contains(event.target as Node)
      ) {
        setVoiceDropdownOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Load steps (captions) when a result is available
  useEffect(() => {
    const j = result?.job_id || jobId;
    if (!j) return;
    (async () => {
      try {
        const res = await fetch(`${API_BASE}/jobs/${j}/steps.json`);
        const data = await res.json();
        setCaptions(data.timeline || []);
      } catch (e) {
        // no-op
      }
    })();
  }, [result?.job_id, jobId]);

  // Keep active caption in sync with current video time (disabled while editing to avoid cursor jumps)
  useEffect(() => {
    if (!captions.length) {
      setActiveCaptionIndex(-1);
      return;
    }
    const idx = captions.findIndex(r => currentMs >= r.start_ms && currentMs < r.end_ms);
    setActiveCaptionIndex(idx);
  }, [currentMs, captions]);

  async function startRecording() {
    const s = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true });
    setStream(s);
    const mr = new MediaRecorder(s, { mimeType: 'video/webm;codecs=vp9,opus' });
    const localChunks: Blob[] = [];
    mr.ondataavailable = (e) => { if (e.data && e.data.size > 0) localChunks.push(e.data); };
    mr.onstop = async () => {
      setChunks(localChunks);
      s.getTracks().forEach(t => t.stop());
      setStream(null);
      await uploadFile(new File(localChunks, 'recording.webm', { type: 'video/webm' }));
    };
    setMediaRecorder(mr);
    mr.start(250);
  }

  function stopRecording() {
    mediaRecorder?.stop();
    setMediaRecorder(null);
  }

  async function uploadFile(file: File) {
    setBusy(true);
    setIsProcessing(true);
    setElapsedTime(0);
    try {
      const form = new FormData();
      form.append('video', file);
      form.append('voice', voice);
      form.append('model', model);
      form.append('tts_model', ttsModel);
      if (geminiApiKey) {
        form.append('api_key', geminiApiKey);
      }
      form.append('title', title);
      const res = await fetch(`${API_BASE}/api/upload`, { method: 'POST', body: form });
      const data = await res.json();
      if (data.status_url && data.job_id) {
        setJobId(data.job_id);
        // poll status until completed
        const poll = async () => {
          const r = await fetch(`${API_BASE}${data.status_url}`);
          const st = await r.json();
          if (st.progress) setProgress(st.progress);
          if (st.stage) setStage(st.stage);
          if (st.stage === 'completed' && st.video_url) {
            setResult(st);
            if (resultRef.current) resultRef.current.src = `${API_BASE}${st.video_url}?t=${Date.now()}`;
          } else if (st.stage === 'error') {
            alert(st.error || 'Processing error');
          } else {
            setTimeout(poll, 1000);
          }
        };
        poll();
      } else if (data.video_url) {
        // legacy path
        setResult(data);
        if (resultRef.current) resultRef.current.src = `${API_BASE}${data.video_url}?t=${Date.now()}`;
      } else {
        alert(data.error || 'Upload failed');
      }
    } finally {
      setBusy(false);
      setIsProcessing(false);
    }
  }


  function handleNewDemo() {
    setStream(null);
    setMediaRecorder(null);
    setChunks([]);
    setBusy(false);
    setIsProcessing(false);
    setElapsedTime(0);
    setJobId(null);
    setProgress(0);
    setStage("");
    setResult(null);
    setTitle("");
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    if (resultRef.current) {
      resultRef.current.src = "";
    }
  }

  async function playVoicePreview(voiceName: string) {
    if (playingVoice === voiceName) {
      // Stop current playback
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
      setPlayingVoice(null);
      return;
    }

    // Stop any current playback
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    
    setPlayingVoice(voiceName);
    
    try {
      // Use GET request to fetch pre-generated voice file
      const response = await fetch(`${API_BASE}/api/preview-voice/${voiceName}`, {
        method: 'GET',
      });
      
      if (!response.ok) {
        const error = await response.json();
        console.error('Voice preview not available:', error);
        throw new Error(error.error || 'Failed to load preview');
      }
      
      const blob = await response.blob();
      const audioUrl = URL.createObjectURL(blob);
      
      const audio = new Audio(audioUrl);
      audioRef.current = audio;
      
      audio.onended = () => {
        setPlayingVoice(null);
        URL.revokeObjectURL(audioUrl);
      };
      
      await audio.play();
    } catch (error) {
      console.error('Error playing voice preview:', error);
      // More user-friendly error handling
      if (voiceName === "Fenrir") {
        alert(`Voice preview for ${voiceName} is not available yet. You can generate it with: python generate_single_voice.py ${voiceName}`);
      } else {
        alert(`Unable to play voice preview. Please check if the server is running.`);
      }
      setPlayingVoice(null);
    }
  }

  const voiceOptions = [
    { value: "Zephyr", label: "Zephyr", description: "Bright, Higher pitch" },
    { value: "Puck", label: "Puck", description: "Upbeat, Middle pitch" },
    { value: "Charon", label: "Charon", description: "Informative, Lower pitch" },
    { value: "Kore", label: "Kore", description: "Firm, Middle pitch" },
    // { value: "Fenrir", label: "Fenrir", description: "Excitable, Lower middle" }, // Uncomment when fenrir_preview.wav is generated
    { value: "Algenib", label: "Algenib", description: "Bright, Energetic" },
  ];

  // retry flow removed (unused)

  const handleEditorRedirect = (jobId) => {
    window.location.href = `/editor/${jobId}`;
  };

  function handleResultTimeUpdate(e: React.SyntheticEvent<HTMLVideoElement>) {
    if (isEditingCaptions) return; // freeze while editing to prevent caret jumps
    const t = (e.currentTarget.currentTime || 0) * 1000;
    setCurrentMs(Math.floor(t));
  }

  function updateActiveCaptionText(text: string) {
    setCaptions(prev => {
      if (activeCaptionIndex < 0 || activeCaptionIndex >= prev.length) return prev;
      const next = [...prev];
      next[activeCaptionIndex] = { ...next[activeCaptionIndex], name: text };
      return next;
    });
  }

  // Click-to-jump: clicking overlay enters editing and seeks to that caption
  function handleOverlayClick() {
    if (activeCaptionIndex >= 0) {
      setIsEditingCaptions(true);
      if (resultRef.current) {
        resultRef.current.pause();
      }
    }
  }

  function goToCaption(newIdx: number) {
    if (newIdx < 0 || newIdx >= captions.length) return;
    setActiveCaptionIndex(newIdx);
    if (resultRef.current) {
      resultRef.current.currentTime = (captions[newIdx].start_ms || 0) / 1000;
      resultRef.current.play().catch(() => {});
    }
  }

  function gotoPrevCaption() {
    if (activeCaptionIndex <= 0) return;
    goToCaption(activeCaptionIndex - 1);
  }

  function gotoNextCaption() {
    if (activeCaptionIndex < 0) return;
    if (activeCaptionIndex >= captions.length - 1) return;
    goToCaption(activeCaptionIndex + 1);
  }

  // Waveform helpers for caption retime
  function onCaptionRegionUpdate(regs: any[]) {
    setCaptions(prev => {
      const next = [...prev];
      regs.forEach((r: any) => {
        const i = Number(r.id);
        if (!Number.isNaN(i) && i >= 0 && i < next.length) {
          next[i] = { ...next[i], start_ms: Math.round(r.start * 1000), end_ms: Math.round(r.end * 1000) };
        }
      });
      return next;
    });
  }

  function onCaptionRegionClick(r: any) {
    const i = Number(r.id);
    if (!Number.isNaN(i) && i >= 0 && i < captions.length) {
      setActiveCaptionIndex(i);
      if (resultRef.current) {
        resultRef.current.currentTime = (captions[i].start_ms || 0) / 1000;
      }
    }
  }

  // Waveform helpers for segment stitching
  function onSegmentsRegionCreate(r: any) {
    setSegments(prev => [...prev, { id: r.id, start_ms: Math.round(r.start * 1000), end_ms: Math.round(r.end * 1000) }]);
  }

  function onSegmentsRegionUpdate(regs: any[]) {
    setSegments(prev => {
      const map = new Map(prev.map(p => [p.id, p]));
      regs.forEach((r: any) => {
        const cur = map.get(r.id);
        if (cur) {
          cur.start_ms = Math.round(r.start * 1000);
          cur.end_ms = Math.round(r.end * 1000);
        }
      });
      return Array.from(map.values());
    });
  }

  function onSegmentsRegionClick(r: any) {
    if (resultRef.current) {
      resultRef.current.currentTime = r.start;
    }
  }

  function clearSegments() {
    setSegments([]);
  }

  async function renderEditedVideo() {
    const j = result?.job_id || jobId;
    if (!j || !captions.length) return;
    setRenderingEdited(true);
    try {
      const payload = {
        job_id: j,
        captions: captions.map(r => ({ name: r.name, start_ms: r.start_ms, end_ms: r.end_ms })),
        crop_start_ms: null,
        crop_end_ms: null,
        background_color: bgColor,
        canvas_width: canvasW,
        canvas_height: canvasH,
        overlays,
        segments,
      };
      const res = await fetch(`${API_BASE}/api/render`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (data.video_url && resultRef.current) {
        resultRef.current.src = `${API_BASE}${data.video_url}?t=${Date.now()}`;
      } else if (data.error) {
        alert(data.error || 'Render failed');
      }
    } catch (e) {
      // best-effort UX
    } finally {
      setRenderingEdited(false);
    }
  }

  return (
    <main className="container mx-auto p-6 space-y-8">
      <div className="text-center animate-fade-in">
        <h1 className="text-4xl font-extrabold tracking-tight lg:text-5xl">
          AutoDemo
        </h1>
        <p className="mt-4 text-lg text-muted-foreground">
          Generate polished demos automatically
        </p>
        <div className="mt-4">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/history" className="gap-2">
              <HistoryIcon className="h-4 w-4" />
              View History
            </Link>
          </Button>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        <Card className="animate-fade-in">
          <CardHeader>
            <CardTitle>Record your screen</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <div className="flex flex-wrap gap-3 items-center">
              {!mediaRecorder && (
                <div className="relative">
                  <div className="absolute inset-0 -z-10 rounded-lg bg-gradient-to-tr from-foreground/15 via-foreground/10 to-transparent blur-2xl" />
                  {isProcessing ? (
                    <div className="flex items-center gap-3 px-4 py-3 bg-gray-800/90 border border-gray-600/50 text-white rounded-lg backdrop-blur-md">
                      <div className="relative w-5 h-5">
                        <div className="absolute inset-0 rounded-full border-2 border-gray-400"></div>
                        <div className="absolute inset-0 rounded-full border-2 border-white border-t-transparent animate-spin"></div>
                        <div className="absolute inset-1 rounded-full bg-white"></div>
                      </div>
                      <span className="text-sm font-medium">
                        Running {elapsedTime.toFixed(1)}s
                      </span>
                    </div>
                  ) : (
                    <Button 
                      onClick={startRecording} 
                      disabled={busy} 
                      className="rounded-lg px-6 py-3 bg-white/5 border border-white/10 text-white backdrop-blur-md hover:bg-white/10 hover:border-white/20 shadow-lg transition animate-soft-pulse"
                    >
                      Start
                    </Button>
                  )}
                </div>
              )}
              {mediaRecorder && <Button onClick={stopRecording} variant="destructive">Stop</Button>}
              <Input placeholder="Product name (intro title)" value={title} onChange={(e) => setTitle(e.target.value)} />
              
              {/* Custom Voice Selector */}
              <div className="relative">
                <button
                  ref={voiceButtonRef}
                  type="button"
                  onClick={() => setVoiceDropdownOpen(!voiceDropdownOpen)}
                  className="flex h-10 w-[230px] items-center justify-between rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <div className="flex items-center gap-2">
                    <Mic2 className="h-4 w-4 opacity-70" />
                    <span>{voice}</span>
                  </div>
                  <svg className="h-4 w-4 opacity-50" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clipRule="evenodd" />
                  </svg>
                </button>
                
                {voiceDropdownOpen && (
                  <div 
                    ref={dropdownRef}
                    className="absolute z-50 mt-1 w-[280px] rounded-md border bg-popover p-1 shadow-lg"
                  >
                    {voiceOptions.map((option) => (
                      <div
                        key={option.value}
                        className="flex items-center justify-between rounded-sm px-2 py-2 hover:bg-accent hover:text-accent-foreground cursor-pointer"
                      >
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            playVoicePreview(option.value);
                          }}
                          className="p-1.5 rounded-full hover:bg-accent-foreground/10 transition-colors"
                        >
                          {playingVoice === option.value ? (
                            <Pause className="h-4 w-4" />
                          ) : (
                            <Play className="h-4 w-4" />
                          )}
                        </button>
                        
                        <div 
                          className="flex-1 ml-2 text-left"
                          onClick={() => {
                            setVoice(option.value);
                            setVoiceDropdownOpen(false);
                          }}
                        >
                          <div className="flex items-center justify-between">
                            <div>
                              <div className="font-medium">{option.label}</div>
                              <div className="text-xs text-muted-foreground">{option.description}</div>
                            </div>
                            {voice === option.value && (
                              <Check className="h-4 w-4 ml-2" />
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
              <Select value={model} onValueChange={setModel}>
                <SelectTrigger className="w-[200px]">
                  <div className="flex items-center gap-2">
                    <Cpu className="h-4 w-4 opacity-70" />
                    <SelectValue placeholder="Select a model" />
                  </div>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="gemini-flash-latest">gemini-flash-latest</SelectItem>
                  <SelectItem value="gemini-2.5-flash">gemini-2.5-flash</SelectItem>
                  <SelectItem value="gemini-2.5-pro">gemini-2.5-pro</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">TTS Model</label>
              <Select value={ttsModel} onValueChange={setTtsModel}>
                <SelectTrigger className="w-full">
                  <div className="flex items-center gap-2">
                    <Mic2 className="h-4 w-4 opacity-70" />
                    <SelectValue placeholder="Select TTS model" />
                  </div>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="gemini-2.5-flash-preview-tts">gemini-2.5-flash-preview-tts</SelectItem>
                  <SelectItem value="gemini-2.5-pro-preview-tts">gemini-2.5-pro-preview-tts</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Gemini API Key (optional)</label>
              <Input 
                type="password" 
                placeholder="Enter your Gemini API key" 
                value={geminiApiKey} 
                onChange={(e) => setGeminiApiKey(e.target.value)}
                className="font-mono text-xs"
              />
              <p className="text-xs text-muted-foreground">Leave empty to use server's default key</p>
            </div>
            <video ref={videoRef} muted playsInline className="w-full rounded-xl bg-black/50 aspect-video" />
          </CardContent>
        </Card>
        <Card className="animate-fade-in [animation-delay:120ms]">
          <CardHeader>
            <CardTitle>Upload a screen recording</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <FileUpload 
              onFileSelect={uploadFile}
              accept="video/*"
              maxSize={100}
            />
            <p className="text-sm text-muted-foreground">Subtitles are derived from narration and synced.</p>
          </CardContent>
        </Card>
      </div>

      {(result || stage) && (
        <Card className="animate-fade-in [animation-delay:200ms]">
          <CardHeader>
            <CardTitle>Result</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {stage && (
              <div className="space-y-2">
                <div className="text-sm text-muted-foreground flex items-center gap-2">
                  <span className="capitalize font-medium">{stage}</span>
                  <span className="text-xs opacity-70">•</span>
                  <span className="tabular-nums">{progress}%</span>
                  {progress < 100 && (
                    <span className="inline-flex gap-1 ml-2">
                      <span className="w-1 h-1 bg-primary rounded-full animate-bounce [animation-delay:0ms]"></span>
                      <span className="w-1 h-1 bg-primary rounded-full animate-bounce [animation-delay:150ms]"></span>
                      <span className="w-1 h-1 bg-primary rounded-full animate-bounce [animation-delay:300ms]"></span>
                    </span>
                  )}
                </div>
                <div className="relative">
                  <Progress value={progress} className="w-full transition-all duration-300 ease-out" />
                  {progress < 100 && (
                    <div className="absolute inset-0 overflow-hidden rounded-full">
                      <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent animate-shimmer"></div>
                    </div>
                  )}
                </div>
              </div>
            )}
            <div className="relative">
              <video ref={resultRef} onTimeUpdate={handleResultTimeUpdate} controls className="w-full rounded-md border bg-muted" />
              {captions.length > 0 && (
                <div className={`absolute inset-0 flex items-end justify-center p-6 ${isEditingCaptions ? '' : ''}`} style={{ pointerEvents: isEditingCaptions ? 'auto' : 'none' }}>
                  <div
                    className={`max-w-[80%] w-full text-center text-white text-xl md:text-2xl leading-snug drop-shadow-[0_2px_8px_rgba(0,0,0,0.8)] ${isEditingCaptions ? 'bg-black/40 rounded-md p-3 outline outline-1 outline-white/30' : ''}`}
                    contentEditable={isEditingCaptions}
                    suppressContentEditableWarning
                    onInput={(e) => updateActiveCaptionText((e.currentTarget as HTMLDivElement).innerText || '')}
                    onClick={handleOverlayClick}
                  >
                    {activeCaptionIndex >= 0 ? captions[activeCaptionIndex]?.name : ''}
                  </div>
                </div>
              )}
            </div>
            {result && result?.audio_url && captions.length > 0 && (
              <div className="mt-3 space-y-2">
                <div className="text-xs text-muted-foreground">Caption timeline (drag to retime, click to jump)</div>
                {/* @ts-ignore */}
                <Waveform
                  url={`${API_BASE}${result.audio_url}`}
                  regions={captions.map((r, i) => ({ id: String(i), start: r.start_ms/1000, end: r.end_ms/1000 }))}
                  onRegionUpdate={onCaptionRegionUpdate}
                  onRegionClick={onCaptionRegionClick}
                />
                <div className="flex items-center gap-2 mt-2">
                  <label className="text-xs">Stitch mode</label>
                  <input type="checkbox" checked={segmentMode} onChange={(e)=>setSegmentMode(e.target.checked)} />
                  <Button size="sm" variant="outline" onClick={clearSegments}>Clear segments</Button>
                </div>
                {segmentMode && (
                  <div className="space-y-1">
                    <div className="text-xs text-muted-foreground">Drag to create segments to stitch</div>
                    {/* @ts-ignore */}
                    <Waveform
                      url={`${API_BASE}${result.audio_url}`}
                      regions={segments.map((s) => ({ id: s.id, start: s.start_ms/1000, end: s.end_ms/1000, color: 'rgba(16,185,129,0.25)' }))}
                      enableCreation
                      onRegionCreate={onSegmentsRegionCreate}
                      onRegionUpdate={onSegmentsRegionUpdate}
                      onRegionClick={onSegmentsRegionClick}
                    />
                  </div>
                )}
              </div>
            )}
            {result && (
              <div className="flex flex-wrap gap-3 text-sm items-center">
                <Button
                  variant={isEditingCaptions ? "secondary" : "ghost"}
                  onClick={() => setIsEditingCaptions(v => !v)}
                >
                  {isEditingCaptions ? (
                    <span className="inline-flex items-center gap-2"><Save className="h-4 w-4" /> Done editing</span>
                  ) : (
                    <span className="inline-flex items-center gap-2"><Pencil className="h-4 w-4" /> Edit captions inline</span>
                  )}
                </Button>
                {isEditingCaptions && captions.length > 0 && (
                  <div className="flex items-center gap-2">
                    <Button size="icon" variant="outline" onClick={gotoPrevCaption}><ChevronLeft className="h-4 w-4" /></Button>
                    <div className="text-xs tabular-nums">{activeCaptionIndex >= 0 ? activeCaptionIndex + 1 : 0}/{captions.length}</div>
                    <Button size="icon" variant="outline" onClick={gotoNextCaption}><ChevronRight className="h-4 w-4" /></Button>
                  </div>
                )}
                {isEditingCaptions && (
                  <div className="flex flex-wrap items-center gap-2">
                    <label className="text-xs">Canvas</label>
                    <Input className="w-20" value={canvasW} onChange={(e)=>setCanvasW(Number(e.target.value)||1280)} />
                    <span className="text-xs">x</span>
                    <Input className="w-20" value={canvasH} onChange={(e)=>setCanvasH(Number(e.target.value)||720)} />
                    <label className="text-xs ml-2">Background</label>
                    <Input type="color" className="w-10 h-8 p-1" value={bgColor} onChange={(e)=>setBgColor(e.target.value)} />
                    <label className="text-xs ml-2">Trim</label>
                    <Input placeholder="start (ms)" className="w-24" value={trimStart} onChange={(e)=>setTrimStart(e.target.value === '' ? '' : Number(e.target.value))} />
                    <Input placeholder="end (ms)" className="w-24" value={trimEnd} onChange={(e)=>setTrimEnd(e.target.value === '' ? '' : Number(e.target.value))} />
                  </div>
                )}
                {isEditingCaptions && (
                  <div className="flex flex-wrap items-center gap-2">
                    <Button size="sm" variant="outline" onClick={()=>{
                      const now = activeCaptionIndex>=0 ? captions[activeCaptionIndex] : null;
                      const baseStart = now ? now.start_ms : currentMs;
                      const baseEnd = now ? now.end_ms : currentMs+2000;
                      setOverlays(prev => [...prev, { type: 'text', text: 'New text', start_ms: baseStart, end_ms: baseEnd, x: 100, y: 100, fontsize: 32, color: '#FFFFFF' }]);
                    }}>Add text</Button>
                    <Button size="sm" variant="outline" onClick={()=>{
                      const now = activeCaptionIndex>=0 ? captions[activeCaptionIndex] : null;
                      const baseStart = now ? now.start_ms : currentMs;
                      const baseEnd = now ? now.end_ms : currentMs+2000;
                      setOverlays(prev => [...prev, { type: 'arrow', direction: 'right', start_ms: baseStart, end_ms: baseEnd, x: 120, y: 140, fontsize: 48, color: '#FFCC00' }]);
                    }}>Add arrow</Button>
                    <Button size="sm" variant="outline" onClick={()=>{
                      const now = activeCaptionIndex>=0 ? captions[activeCaptionIndex] : null;
                      const baseStart = now ? now.start_ms : currentMs;
                      const baseEnd = now ? now.end_ms : currentMs+2000;
                      setOverlays(prev => [...prev, { type: 'box', start_ms: baseStart, end_ms: baseEnd, x: 200, y: 200, w: 300, h: 120, thickness: 4, color: '#FF0000' }]);
                    }}>Add box</Button>
                  </div>
                )}
                <Button onClick={renderEditedVideo} disabled={!captions.length || renderingEdited}>
                  {renderingEdited ? 'Rendering…' : 'Render edited video'}
                </Button>
                <Button variant="link" asChild>
                  <Link href={`${API_BASE}${result.steps_url}`} target="_blank">steps.json</Link>
                </Button>
                <Button variant="link" asChild>
                  <Link href={`${API_BASE}${result.captions_url}`} target="_blank">subtitles.srt</Link>
                </Button>
                <Button variant="link" asChild>
                  <Link href={`${API_BASE}${result.audio_url}`} target="_blank">narration.wav</Link>
                </Button>
                <Button variant="link" asChild>
                  <Link href={`/editor/${result.job_id}`}>Open editor</Link>
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      <NewDemoButton onClick={handleNewDemo} />
    </main>
  );
}
