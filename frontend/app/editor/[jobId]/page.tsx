"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import dynamic from "next/dynamic";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
const Waveform = dynamic(() => import('./Waveform'), { ssr: false });

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type Step = { name: string; start_ms: number; end_ms: number };

export default function EditorPage() {
  const params = useParams();
  const jobId = params?.jobId as string;
  const [rows, setRows] = useState<Step[]>([]);
  const [cropStart, setCropStart] = useState<number | "">("");
  const [cropEnd, setCropEnd] = useState<number | "">("");
  const [videoUrl, setVideoUrl] = useState<string>("");
  const [audioUrl, setAudioUrl] = useState<string>("");
  const vidRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    (async () => {
      const res = await fetch(`${API_BASE}/jobs/${jobId}/steps.json`);
      const data = await res.json();
      setRows(data.timeline || []);
      setVideoUrl(`${API_BASE}/api/video/${jobId}?t=${Date.now()}`);
      setAudioUrl(`${API_BASE}/jobs/${jobId}/narration.wav?t=${Date.now()}`);
    })();
  }, [jobId]);

  function updateRow(i: number, field: keyof Step, value: string) {
    setRows(prev => prev.map((r, idx) => idx === i ? { ...r, [field]: field === 'name' ? value : Number(value || 0) } : r));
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
      setVideoUrl(`${API_BASE}${data.video_url}?t=${Date.now()}`);
    } else {
      alert(data.error || 'Render failed');
    }
  }

  return (
    <main className="container mx-auto p-6 space-y-6">
      <h1 className="text-xl font-semibold">Editor</h1>
      <section className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardContent className="p-4 space-y-4">
            <video ref={vidRef} controls src={videoUrl} className="w-full rounded-xl bg-black/50 aspect-video" />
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
        <Card>
          <CardContent className="p-4 space-y-3">
            <div className="flex gap-3 flex-wrap">
              <div className="space-y-1">
                <label className="text-sm">Crop start (ms)</label>
                <Input value={cropStart} onChange={(e)=>setCropStart(e.target.value === '' ? '' : Number(e.target.value))} />
              </div>
              <div className="space-y-1">
                <label className="text-sm">Crop end (ms)</label>
                <Input value={cropEnd} onChange={(e)=>setCropEnd(e.target.value === '' ? '' : Number(e.target.value))} />
              </div>
              <Button onClick={renderEdited}>Render</Button>
            </div>
            <div className="overflow-auto max-h-[60vh]">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Text</TableHead>
                    <TableHead>Start (ms)</TableHead>
                    <TableHead>End (ms)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                {rows.map((r, i) => (
                  <TableRow key={i}>
                    <TableCell><Input value={r.name} onChange={(e)=>updateRow(i,'name',e.target.value)} /></TableCell>
                    <TableCell><Input value={r.start_ms} onChange={(e)=>updateRow(i,'start_ms',e.target.value)} /></TableCell>
                    <TableCell><Input value={r.end_ms} onChange={(e)=>updateRow(i,'end_ms',e.target.value)} /></TableCell>
                  </TableRow>
                ))}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      </section>
    </main>
  )
}
