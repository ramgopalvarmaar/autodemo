"use client";

import { useEffect, useRef } from "react";
import WaveSurfer from "wavesurfer.js";
import RegionsPlugin from "wavesurfer.js/dist/plugins/regions.esm.js";

export type Region = { id: string; start: number; end: number; color?: string };

export default function Waveform({ url, regions, onRegionUpdate, enableCreation = false, onRegionCreate, onRegionClick, onSeek }: { url: string; regions: Region[]; onRegionUpdate?: (regions: Region[]) => void; enableCreation?: boolean; onRegionCreate?: (region: Region) => void; onRegionClick?: (region: Region) => void; onSeek?: (timeSeconds: number) => void }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WaveSurfer | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    const ws = WaveSurfer.create({
      container: containerRef.current,
      waveColor: '#8ab4f8',
      progressColor: '#3b82f6',
      height: 100,
      cursorColor: '#fff',
    });
    const regionsPlugin = ws.registerPlugin(RegionsPlugin.create({ dragSelection: enableCreation ? { slop: 5 } : false }));

    ws.load(url);

    ws.on('ready', () => {
      regions.forEach(r => regionsPlugin.addRegion({ id: r.id, start: r.start, end: r.end, color: r.color || 'rgba(59,130,246,0.2)' }));
    });

    regionsPlugin.on('region-updated', () => {
      const updated = Object.values(regionsPlugin.regions).map((reg: any) => ({ id: reg.id, start: reg.start, end: reg.end }));
      onRegionUpdate?.(updated as Region[]);
    });

    regionsPlugin.on('region-created', (reg: any) => {
      const r = { id: String(reg.id || Math.random()), start: reg.start, end: reg.end } as Region;
      onRegionCreate?.(r);
    });

    regionsPlugin.on('region-clicked', (reg: any) => {
      const r = { id: String(reg.id || ''), start: reg.start, end: reg.end } as Region;
      onRegionClick?.(r);
    });

    ws.on('interaction' as any, (progress: number) => {
      const dur = ws.getDuration?.() || 0;
      onSeek?.(progress * dur);
    });

    wsRef.current = ws;
    return () => { 
      try {
        if (ws && typeof ws.destroy === 'function') {
          ws.destroy();
        }
      } catch (e) {
        // Ignore cleanup errors
      }
    };
  }, [url, enableCreation]);

  return <div ref={containerRef} className="w-full" />;
}
