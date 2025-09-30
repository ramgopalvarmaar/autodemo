"use client";

import { useEffect, useRef } from "react";
import WaveSurfer from "wavesurfer.js";
import RegionsPlugin from "wavesurfer.js/dist/plugins/regions.esm.js";

export type Region = { id: string; start: number; end: number; color?: string };

export default function Waveform({ 
  url, 
  regions, 
  onRegionUpdate, 
  enableCreation = false, 
  onRegionCreate, 
  onRegionClick, 
  onSeek 
}: { 
  url: string; 
  regions: Region[]; 
  onRegionUpdate?: (regions: Region[]) => void; 
  enableCreation?: boolean; 
  onRegionCreate?: (region: Region) => void; 
  onRegionClick?: (region: Region) => void; 
  onSeek?: (timeSeconds: number) => void 
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WaveSurfer | null>(null);
  const regionsPluginRef = useRef<any>(null);

  useEffect(() => {
    if (!containerRef.current || !url) return;
    
    let ws: WaveSurfer | null = null;
    let regionsPlugin: any = null;
    let mounted = true;

    const initWaveform = async () => {
      try {
        if (!mounted || !containerRef.current) return;

        ws = WaveSurfer.create({
          container: containerRef.current,
          waveColor: '#8ab4f8',
          progressColor: '#3b82f6',
          height: 100,
          cursorColor: '#fff',
        });
        
        if (!mounted) {
          ws.destroy();
          return;
        }

        regionsPlugin = ws.registerPlugin(RegionsPlugin.create({ 
          dragSelection: enableCreation ? { slop: 5 } : false 
        }));

        if (!mounted) {
          regionsPlugin.destroy();
          ws.destroy();
          return;
        }

        await ws.load(url);

        if (!mounted) {
          regionsPlugin.destroy();
          ws.destroy();
          return;
        }

        ws.on('ready', () => {
          try {
            if (!mounted) return;
            regions.forEach(r => {
              regionsPlugin.addRegion({ 
                id: r.id, 
                start: r.start, 
                end: r.end, 
                color: r.color || 'rgba(59,130,246,0.2)' 
              });
            });
          } catch (e) {
            console.warn('Error adding regions:', e);
          }
        });

        regionsPlugin.on('region-updated', () => {
          try {
            if (!mounted) return;
            const updated = Object.values(regionsPlugin.regions).map((reg: any) => ({ 
              id: reg.id, 
              start: reg.start, 
              end: reg.end 
            }));
            onRegionUpdate?.(updated as Region[]);
          } catch (e) {
            console.warn('Error updating regions:', e);
          }
        });

        regionsPlugin.on('region-created', (reg: any) => {
          try {
            if (!mounted) return;
            const r = { 
              id: String(reg.id || Math.random()), 
              start: reg.start, 
              end: reg.end 
            } as Region;
            onRegionCreate?.(r);
          } catch (e) {
            console.warn('Error creating region:', e);
          }
        });

        regionsPlugin.on('region-clicked', (reg: any) => {
          try {
            if (!mounted) return;
            const r = { 
              id: String(reg.id || ''), 
              start: reg.start, 
              end: reg.end 
            } as Region;
            onRegionClick?.(r);
          } catch (e) {
            console.warn('Error clicking region:', e);
          }
        });

        ws.on('interaction' as any, (progress: number) => {
          try {
            if (!mounted) return;
            const dur = ws?.getDuration?.() || 0;
            onSeek?.(progress * dur);
          } catch (e) {
            console.warn('Error seeking:', e);
          }
        });

        wsRef.current = ws;
        regionsPluginRef.current = regionsPlugin;
      } catch (e) {
        console.warn('Error initializing WaveSurfer:', e);
        if (regionsPlugin) {
          try { regionsPlugin.destroy(); } catch {}
        }
        if (ws) {
          try { ws.destroy(); } catch {}
        }
      }
    };

    initWaveform();

    return () => { 
      mounted = false;
      try {
        if (regionsPluginRef.current && typeof regionsPluginRef.current.destroy === 'function') {
          regionsPluginRef.current.destroy();
        }
        if (wsRef.current && typeof wsRef.current.destroy === 'function') {
          wsRef.current.destroy();
        }
      } catch (e) {
        // Ignore cleanup errors
        console.warn('Error during cleanup:', e);
      }
    };
  }, [url, enableCreation]);

  return <div ref={containerRef} className="w-full" />;
}
