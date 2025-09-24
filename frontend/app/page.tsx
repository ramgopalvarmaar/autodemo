"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type UploadResponse = {
  job_id: string;
  video_url: string;
  steps_url: string;
  captions_url: string;
  audio_url: string;
};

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
  const [model, setModel] = useState("gemini-2.5-pro");
  const [title, setTitle] = useState("");
  const videoRef = useRef<HTMLVideoElement>(null);
  const resultRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream;
      videoRef.current.play().catch(() => {});
    }
  }, [stream]);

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
    try {
      const form = new FormData();
      form.append('video', file);
      form.append('voice', voice);
      form.append('model', model);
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
    }
  }

  async function onFilePick(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (f) await uploadFile(f);
  }

  return (
    <main className="container mx-auto p-6 space-y-6">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Autodemo</h1>
      </header>

      <section className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Record your screen</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-3 items-center">
              {!mediaRecorder && <Button onClick={startRecording} disabled={busy}>Start</Button>}
              {mediaRecorder && <Button onClick={stopRecording} variant="destructive">Stop</Button>}
              <Input placeholder="Product name (intro title)" value={title} onChange={(e) => setTitle(e.target.value)} />
              <Select value={voice} onValueChange={setVoice}>
                <SelectTrigger className="w-[180px]">
                  <SelectValue placeholder="Select a voice" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Algenib">Algenib (Gemini TTS)</SelectItem>
                  <SelectItem value="Kore">Kore (Gemini TTS)</SelectItem>
                  <SelectItem value="Charon">Charon (Gemini TTS)</SelectItem>
                  <SelectItem value="Zephyr">Zephyr (Gemini TTS)</SelectItem>
                </SelectContent>
              </Select>
              <Select value={model} onValueChange={setModel}>
                <SelectTrigger className="w-[180px]">
                  <SelectValue placeholder="Select a model" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="gemini-2.5-pro">gemini-2.5-pro</SelectItem>
                  <SelectItem value="gemini-2.5-flash">gemini-2.5-flash</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <video ref={videoRef} muted playsInline className="w-full rounded-xl bg-black/50 aspect-video" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Upload a video</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Input type="file" accept="video/*" onChange={onFilePick} />
            <p className="text-sm text-muted-foreground">Subtitles are derived from narration and synced.</p>
          </CardContent>
        </Card>
      </section>

      <section>
        <Card>
          <CardHeader>
            <CardTitle>Result</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {stage && (
              <div className="space-y-2">
                <div className="text-sm text-muted-foreground">{stage}… {progress}%</div>
                <Progress value={progress} className="w-full" />
              </div>
            )}
            <video ref={resultRef} controls className="w-full rounded-xl bg-black/50 aspect-video" />
            {result && (
              <div className="flex flex-wrap gap-3 text-sm">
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
      </section>
    </main>
  );
}
