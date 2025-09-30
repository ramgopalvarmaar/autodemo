"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import dynamic from "next/dynamic";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { NewDemoButton } from "@/components/NewDemoButton";
import { Pencil, Save, ChevronLeft, ChevronRight, FileText, MessageSquare } from "lucide-react";
const Waveform = dynamic(() => import('../../Waveform'), { ssr: false });

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type Step = { name: string; start_ms: number; end_ms: number };
type Subtitle = { text: string; start_ms: number; end_ms: number };

export default function EditorPage() {
  const params = useParams();
  const router = useRouter();
  const jobId = params?.jobId as string;
  const [rows, setRows] = useState<Step[]>([]);
  const [subtitles, setSubtitles] = useState<Subtitle[]>([]);
  const [cropStart, setCropStart] = useState<number | "">("");
  const [cropEnd, setCropEnd] = useState<number | "">("");
  const [videoUrl, setVideoUrl] = useState<string>("");
  const [audioUrl, setAudioUrl] = useState<string>("");
  const vidRef = useRef<HTMLVideoElement>(null);
  
  // Editing mode state
  const [editMode, setEditMode] = useState<'steps' | 'subtitles'>('steps');
  const [isEditingCaptions, setIsEditingCaptions] = useState(false);
  const [currentMs, setCurrentMs] = useState<number>(0);
  const [activeCaptionIndex, setActiveCaptionIndex] = useState<number>(-1);

  useEffect(() => {
    (async () => {
      // Load steps
      const stepsRes = await fetch(`${API_BASE}/jobs/${jobId}/steps.json`);
      const stepsData = await stepsRes.json();
      setRows(stepsData.timeline || []);
      
      // Load subtitles from captions.srt
      try {
        const srtRes = await fetch(`${API_BASE}/jobs/${jobId}/captions.srt`);
        const srtText = await srtRes.text();
        const parsedSubtitles = parseSRT(srtText);
        setSubtitles(parsedSubtitles);
      } catch (e) {
        console.warn('Could not load subtitles:', e);
      }
      
      // Use aligned video for editing - processed but without burned-in subtitles
      setVideoUrl(`${API_BASE}/jobs/${jobId}/aligned.mp4?t=${Date.now()}`);
      setAudioUrl(`${API_BASE}/jobs/${jobId}/narration.wav?t=${Date.now()}`);
    })();
  }, [jobId]);

  // SRT parser function
  function parseSRT(srtText: string): Subtitle[] {
    const blocks = srtText.trim().split('\n\n');
    return blocks.map(block => {
      const lines = block.split('\n');
      if (lines.length >= 3) {
        const timeLine = lines[1];
        const textLines = lines.slice(2);
        const [startTime, endTime] = timeLine.split(' --> ');
        return {
          text: textLines.join('\n'),
          start_ms: timeToMs(startTime),
          end_ms: timeToMs(endTime)
        };
      }
      return { text: '', start_ms: 0, end_ms: 0 };
    }).filter(sub => sub.text);
  }

  function timeToMs(timeStr: string): number {
    const [time, ms] = timeStr.split(',');
    const [h, m, s] = time.split(':').map(Number);
    return (h * 3600 + m * 60 + s) * 1000 + Number(ms);
  }

  // Keep active caption in sync with current video time
  useEffect(() => {
    const currentData = editMode === 'steps' ? rows : subtitles;
    if (!currentData.length) {
      setActiveCaptionIndex(-1);
      return;
    }
    const idx = currentData.findIndex(r => currentMs >= r.start_ms && currentMs < r.end_ms);
    setActiveCaptionIndex(idx);
  }, [currentMs, rows, subtitles, editMode]);

  function updateRow(i: number, field: keyof Step, value: string) {
    setRows(prev => prev.map((r, idx) => idx === i ? { ...r, [field]: field === 'name' ? value : Number(value || 0) } : r));
  }

  function updateSubtitle(i: number, field: keyof Subtitle, value: string) {
    setSubtitles(prev => prev.map((r, idx) => idx === i ? { ...r, [field]: field === 'text' ? value : Number(value || 0) } : r));
  }

  function handleVideoTimeUpdate(e: React.SyntheticEvent<HTMLVideoElement>) {
    if (isEditingCaptions) return; // freeze while editing to prevent caret jumps
    const t = (e.currentTarget.currentTime || 0) * 1000;
    setCurrentMs(Math.floor(t));
  }

  function updateActiveCaptionText(text: string) {
    if (editMode === 'steps') {
      setRows(prev => {
        if (activeCaptionIndex < 0 || activeCaptionIndex >= prev.length) return prev;
        const next = [...prev];
        next[activeCaptionIndex] = { ...next[activeCaptionIndex], name: text };
        return next;
      });
    } else {
      setSubtitles(prev => {
        if (activeCaptionIndex < 0 || activeCaptionIndex >= prev.length) return prev;
        const next = [...prev];
        next[activeCaptionIndex] = { ...next[activeCaptionIndex], text: text };
        return next;
      });
    }
  }

  function handleOverlayClick() {
    if (activeCaptionIndex >= 0) {
      setIsEditingCaptions(true);
      if (vidRef.current) {
        vidRef.current.pause();
      }
    }
  }

  function goToCaption(newIdx: number) {
    const currentData = editMode === 'steps' ? rows : subtitles;
    if (newIdx < 0 || newIdx >= currentData.length) return;
    setActiveCaptionIndex(newIdx);
    if (vidRef.current) {
      vidRef.current.currentTime = (currentData[newIdx].start_ms || 0) / 1000;
      vidRef.current.play().catch(() => {});
    }
  }

  function gotoPrevCaption() {
    if (activeCaptionIndex <= 0) return;
    goToCaption(activeCaptionIndex - 1);
  }

  function gotoNextCaption() {
    const currentData = editMode === 'steps' ? rows : subtitles;
    if (activeCaptionIndex < 0) return;
    if (activeCaptionIndex >= currentData.length - 1) return;
    goToCaption(activeCaptionIndex + 1);
  }

  async function renderEdited() {
    const payload = {
      job_id: jobId,
      captions: rows.map(r => ({ name: r.name, start_ms: r.start_ms, end_ms: r.end_ms })),
      crop_start_ms: cropStart === "" ? null : Number(cropStart),
      crop_end_ms: cropEnd === "" ? null : Number(cropEnd),
    };
    const res = await fetch(`${API_BASE}/api/render`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (data.video_url) {
      // After rendering, show the rendered video with subtitles
      setVideoUrl(`${API_BASE}${data.video_url}?t=${Date.now()}`);
    } else {
      alert(data.error || 'Render failed');
    }
  }

  function handleNewDemo() {
    router.push('/');
  }

  return (
    <main className="container mx-auto p-6 space-y-8">
      <div className="text-center animate-fade-in">
        <h1 className="text-4xl font-extrabold tracking-tight lg:text-5xl">
          Editor
        </h1>
        <p className="mt-4 text-lg text-muted-foreground">
          Edit your demo to perfection
        </p>
      </div>
      <div className="grid md:grid-cols-2 gap-8">
        <Card className="animate-fade-in">
          <CardContent className="p-4 space-y-4">
            <div className="relative">
              <video ref={vidRef} onTimeUpdate={handleVideoTimeUpdate} controls src={videoUrl} className="w-full rounded-xl bg-black/50 aspect-video" />
              {((editMode === 'steps' && rows.length > 0) || (editMode === 'subtitles' && subtitles.length > 0)) && (
                <div className={`absolute inset-0 flex items-end justify-center p-6 ${isEditingCaptions ? '' : ''}`} style={{ pointerEvents: isEditingCaptions ? 'auto' : 'none' }}>
                  <div
                    className={`max-w-[80%] w-full text-center text-white ${editMode === 'steps' ? 'text-xl md:text-2xl' : 'text-sm md:text-base'} leading-snug drop-shadow-[0_2px_8px_rgba(0,0,0,0.8)] ${isEditingCaptions ? 'bg-black/40 rounded-md p-3 outline outline-1 outline-white/30' : ''}`}
                    contentEditable={isEditingCaptions}
                    suppressContentEditableWarning
                    onInput={(e) => updateActiveCaptionText((e.currentTarget as HTMLDivElement).innerText || '')}
                    onClick={handleOverlayClick}
                  >
                    {activeCaptionIndex >= 0 ? (
                      editMode === 'steps' 
                        ? rows[activeCaptionIndex]?.name 
                        : subtitles[activeCaptionIndex]?.text
                    ) : ''}
                  </div>
                </div>
              )}
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              <div className="flex items-center gap-1">
                <Button
                  variant={editMode === 'steps' ? "secondary" : "ghost"}
                  size="sm"
                  onClick={() => setEditMode('steps')}
                >
                  <MessageSquare className="h-4 w-4 mr-1" /> Steps
                </Button>
                <Button
                  variant={editMode === 'subtitles' ? "secondary" : "ghost"}
                  size="sm"
                  onClick={() => setEditMode('subtitles')}
                >
                  <FileText className="h-4 w-4 mr-1" /> Subtitles
                </Button>
              </div>
              <Button
                variant={isEditingCaptions ? "secondary" : "ghost"}
                size="sm"
                onClick={() => setIsEditingCaptions(v => !v)}
              >
                {isEditingCaptions ? (
                  <span className="inline-flex items-center gap-2"><Save className="h-4 w-4" /> Done editing</span>
                ) : (
                  <span className="inline-flex items-center gap-2"><Pencil className="h-4 w-4" /> Edit inline</span>
                )}
              </Button>
              {isEditingCaptions && ((editMode === 'steps' && rows.length > 0) || (editMode === 'subtitles' && subtitles.length > 0)) && (
                <div className="flex items-center gap-2">
                  <Button size="icon" variant="outline" onClick={gotoPrevCaption}><ChevronLeft className="h-4 w-4" /></Button>
                  <div className="text-xs tabular-nums">
                    {activeCaptionIndex >= 0 ? activeCaptionIndex + 1 : 0}/{editMode === 'steps' ? rows.length : subtitles.length}
                  </div>
                  <Button size="icon" variant="outline" onClick={gotoNextCaption}><ChevronRight className="h-4 w-4" /></Button>
                </div>
              )}
            </div>
            {audioUrl && (
              <Waveform url={audioUrl} regions={rows.map((r,i)=>({ id: String(i), start: r.start_ms/1000, end: r.end_ms/1000 }))} onRegionUpdate={(regs)=>{
                // update rows with dragged region timings (seconds -> ms)
                setRows(prev => prev.map((r,i)=>{
                  const reg = regs.find(x => x.id === String(i));
                  if (!reg) return r;
                  return { ...r, start_ms: Math.round(reg.start*1000), end_ms: Math.round(reg.end*1000) };
                }))
              }} />
            )}
          </CardContent>
        </Card>
        <Card className="animate-fade-in [animation-delay:120ms]">
          <CardContent className="p-4 space-y-3">
            <div className="flex gap-3 flex-wrap items-end">
              <div className="space-y-1">
                <label className="text-sm font-medium">Crop start (ms)</label>
                <Input value={cropStart} onChange={(e)=>setCropStart(e.target.value === '' ? '' : Number(e.target.value))} />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Crop end (ms)</label>
                <Input value={cropEnd} onChange={(e)=>setCropEnd(e.target.value === '' ? '' : Number(e.target.value))} />
              </div>
              <Button onClick={renderEdited}>Render</Button>
            </div>
            <div className="overflow-auto max-h-[60vh] border rounded-md">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Text</TableHead>
                    <TableHead>Start (ms)</TableHead>
                    <TableHead>End (ms)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                {editMode === 'steps' ? (
                  rows.map((r, i) => (
                    <TableRow key={i}>
                      <TableCell><Input value={r.name} onChange={(e)=>updateRow(i,'name',e.target.value)} /></TableCell>
                      <TableCell><Input value={r.start_ms} onChange={(e)=>updateRow(i,'start_ms',e.target.value)} /></TableCell>
                      <TableCell><Input value={r.end_ms} onChange={(e)=>updateRow(i,'end_ms',e.target.value)} /></TableCell>
                    </TableRow>
                  ))
                ) : (
                  subtitles.map((r, i) => (
                    <TableRow key={i}>
                      <TableCell><textarea className="w-full min-h-[60px] p-2 border rounded" value={r.text} onChange={(e)=>updateSubtitle(i,'text',e.target.value)} /></TableCell>
                      <TableCell><Input value={r.start_ms} onChange={(e)=>updateSubtitle(i,'start_ms',e.target.value)} /></TableCell>
                      <TableCell><Input value={r.end_ms} onChange={(e)=>updateSubtitle(i,'end_ms',e.target.value)} /></TableCell>
                    </TableRow>
                  ))
                )}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      </div>

      <NewDemoButton onClick={handleNewDemo} />
    </main>
  )
}
