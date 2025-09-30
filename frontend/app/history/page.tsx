"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { 
  Play, 
  Trash2, 
  Edit3, 
  MoreVertical, 
  History, 
  Check, 
  X, 
  Loader2,
  Film,
  Clock,
  FileVideo
} from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type Job = {
  job_id: string;
  status: string;
  progress: number;
  product_name: string;
  has_demo: boolean;
  has_input: boolean;
  created_at: number;
  updated_at: number;
};

export default function HistoryPage() {
  const router = useRouter();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [deletingIds, setDeletingIds] = useState<Set<string>>(new Set());
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [savingId, setSavingId] = useState<string | null>(null);
  const [activeMenuId, setActiveMenuId] = useState<string | null>(null);

  useEffect(() => {
    loadJobs();
  }, []);

  // Auto-refresh for jobs in progress
  useEffect(() => {
    const hasProcessingJobs = jobs.some(
      job => job.status !== "completed" && job.status !== "error" && job.progress < 100
    );

    if (hasProcessingJobs) {
      const interval = setInterval(() => {
        loadJobs();
      }, 3000); // Refresh every 3 seconds
      
      return () => clearInterval(interval);
    }
  }, [jobs]);

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      const target = event.target as HTMLElement;
      // Don't close if clicking inside a dropdown menu
      if (target.closest('.dropdown-menu')) {
        return;
      }
      if (activeMenuId) {
        setActiveMenuId(null);
      }
    }
    
    if (activeMenuId) {
      document.addEventListener('mousedown', handleClickOutside);
      return () => document.removeEventListener('mousedown', handleClickOutside);
    }
  }, [activeMenuId]);

  async function loadJobs() {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/jobs`);
      const data = await res.json();
      setJobs(data.jobs || []);
    } catch (e) {
      console.error("Failed to load jobs:", e);
    } finally {
      setLoading(false);
    }
  }

  async function deleteJob(jobId: string) {
    if (!confirm("Are you sure you want to delete this job? This action cannot be undone.")) {
      return;
    }

    setDeletingIds(prev => new Set(prev).add(jobId));
    setActiveMenuId(null);
    
    try {
      const res = await fetch(`${API_BASE}/api/jobs/${jobId}`, {
        method: "DELETE",
      });
      
      if (res.ok) {
        // Remove from UI with animation
        setJobs(prev => prev.filter(j => j.job_id !== jobId));
      } else {
        const data = await res.json();
        alert(data.error || "Failed to delete job");
      }
    } catch (e) {
      console.error("Failed to delete job:", e);
      alert("Failed to delete job");
    } finally {
      setDeletingIds(prev => {
        const next = new Set(prev);
        next.delete(jobId);
        return next;
      });
    }
  }

  function startEdit(job: Job) {
    setEditingId(job.job_id);
    setEditName(job.product_name);
    setActiveMenuId(null);
  }

  async function saveEdit(jobId: string) {
    setSavingId(jobId);
    
    try {
      const res = await fetch(`${API_BASE}/api/jobs/${jobId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ product_name: editName }),
      });
      
      if (res.ok) {
        setJobs(prev => prev.map(j => 
          j.job_id === jobId ? { ...j, product_name: editName } : j
        ));
        setEditingId(null);
      } else {
        const data = await res.json();
        alert(data.error || "Failed to update job");
      }
    } catch (e) {
      console.error("Failed to update job:", e);
      alert("Failed to update job");
    } finally {
      setSavingId(null);
    }
  }

  function cancelEdit() {
    setEditingId(null);
    setEditName("");
  }

  function formatDate(timestamp: number): string {
    const date = new Date(timestamp * 1000);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (minutes < 1) return "Just now";
    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    if (days < 7) return `${days}d ago`;
    
    return date.toLocaleDateString();
  }

  function getStatusBadge(status: string, progress: number) {
    const statusConfig: Record<string, { color: string; label: string; icon?: React.ReactElement }> = {
      completed: { 
        color: "bg-green-500/20 text-green-400 border-green-500/30", 
        label: "Completed",
        icon: <Check className="h-3 w-3" />
      },
      error: { 
        color: "bg-red-500/20 text-red-400 border-red-500/30", 
        label: "Error",
        icon: <X className="h-3 w-3" />
      },
      received: { 
        color: "bg-blue-500/20 text-blue-400 border-blue-500/30", 
        label: "Processing...",
        icon: <Loader2 className="h-3 w-3 animate-spin" />
      },
      unknown: { 
        color: "bg-gray-500/20 text-gray-400 border-gray-500/30", 
        label: "Unknown" 
      },
    };

    const config = statusConfig[status] || statusConfig.unknown;
    
    // If it's processing, show progress
    if (status !== "completed" && status !== "error" && status !== "unknown" && progress < 100) {
      return (
        <div className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium border ${config.color}`}>
          <Loader2 className="h-3 w-3 animate-spin" />
          <span>{progress}%</span>
        </div>
      );
    }

    return (
      <div className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium border ${config.color}`}>
        {config.icon}
        <span>{config.label}</span>
      </div>
    );
  }

  function toggleMenu(jobId: string) {
    setActiveMenuId(activeMenuId === jobId ? null : jobId);
  }

  return (
    <main className="container mx-auto p-6 space-y-8">
      <div className="text-center animate-fade-in">
        <div className="inline-flex items-center justify-center gap-3 mb-4">
          <div className="relative">
            <History className="h-12 w-12 text-primary" />
            <div className="absolute inset-0 bg-primary/20 blur-xl animate-soft-pulse" />
          </div>
        </div>
        <h1 className="text-4xl font-extrabold tracking-tight lg:text-5xl">
          Job History
        </h1>
        <p className="mt-4 text-lg text-muted-foreground">
          View and manage all your demo projects
        </p>
      </div>

      {/* Action Bar */}
      {!loading && jobs.length > 0 && (
        <div className="flex justify-between items-center animate-fade-in" style={{ animationDelay: "100ms" }}>
          <div className="text-sm text-muted-foreground">
            {jobs.length} {jobs.length === 1 ? 'project' : 'projects'}
          </div>
          <Button 
            variant="outline" 
            size="sm"
            onClick={loadJobs}
            className="gap-2"
          >
            <History className="h-4 w-4" />
            Refresh
          </Button>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-20 animate-fade-in">
          <div className="text-center space-y-4">
            <Loader2 className="h-12 w-12 animate-spin text-primary mx-auto" />
            <p className="text-muted-foreground">Loading your jobs...</p>
          </div>
        </div>
      ) : jobs.length === 0 ? (
        <Card className="animate-fade-in">
          <CardContent className="flex flex-col items-center justify-center py-20 text-center">
            <Film className="h-16 w-16 text-muted-foreground mb-4" />
            <h3 className="text-xl font-semibold mb-2">No jobs yet</h3>
            <p className="text-muted-foreground mb-6">
              Start by creating your first demo video
            </p>
            <Button onClick={() => router.push("/")}>
              Create New Demo
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {jobs.map((job, index) => (
            <Card 
              key={job.job_id} 
              className={`animate-fade-in overflow-hidden group hover:shadow-lg transition-all duration-300 ${
                deletingIds.has(job.job_id) ? 'opacity-50 scale-95' : ''
              }`}
              style={{ animationDelay: `${index * 60}ms` }}
            >
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    {editingId === job.job_id ? (
                      <div className="flex items-center gap-2">
                        <Input
                          value={editName}
                          onChange={(e) => setEditName(e.target.value)}
                          className="h-8"
                          autoFocus
                          onKeyDown={(e) => {
                            if (e.key === "Enter") saveEdit(job.job_id);
                            if (e.key === "Escape") cancelEdit();
                          }}
                        />
                        <Button
                          size="icon"
                          variant="ghost"
                          className="h-8 w-8 shrink-0"
                          onClick={() => saveEdit(job.job_id)}
                          disabled={savingId === job.job_id}
                        >
                          {savingId === job.job_id ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : (
                            <Check className="h-4 w-4 text-green-500" />
                          )}
                        </Button>
                        <Button
                          size="icon"
                          variant="ghost"
                          className="h-8 w-8 shrink-0"
                          onClick={cancelEdit}
                        >
                          <X className="h-4 w-4 text-red-500" />
                        </Button>
                      </div>
                    ) : (
                      <CardTitle className="text-lg truncate">
                        {job.product_name}
                      </CardTitle>
                    )}
                  </div>
                  
                  {editingId !== job.job_id && (
                    <div className="relative">
                      <Button
                        size="icon"
                        variant="ghost"
                        className="h-8 w-8"
                        onClick={() => toggleMenu(job.job_id)}
                      >
                        <MoreVertical className="h-4 w-4" />
                      </Button>
                      
                      {activeMenuId === job.job_id && (
                        <div className="dropdown-menu absolute right-0 mt-2 w-48 rounded-md border bg-popover shadow-lg z-10 animate-fade-in">
                          <div className="py-1">
                            <button
                              onClick={() => startEdit(job)}
                              className="flex items-center gap-2 w-full px-4 py-2 text-sm hover:bg-accent transition-colors"
                            >
                              <Edit3 className="h-4 w-4" />
                              Rename
                            </button>
                            {job.has_demo && (
                              <button
                                onClick={() => {
                                  router.push(`/editor/${job.job_id}`);
                                  setActiveMenuId(null);
                                }}
                                className="flex items-center gap-2 w-full px-4 py-2 text-sm hover:bg-accent transition-colors"
                              >
                                <Play className="h-4 w-4" />
                                Open Editor
                              </button>
                            )}
                            <button
                              onClick={() => deleteJob(job.job_id)}
                              className="flex items-center gap-2 w-full px-4 py-2 text-sm hover:bg-destructive/10 text-destructive transition-colors"
                            >
                              <Trash2 className="h-4 w-4" />
                              Delete
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </CardHeader>
              
              <CardContent className="space-y-4">
                {/* Video Thumbnail/Preview */}
                <div className="relative aspect-video bg-muted rounded-lg overflow-hidden group-hover:ring-2 ring-primary/50 transition-all">
                  {job.has_demo ? (
                    <div className="relative w-full h-full">
                      <video 
                        src={`${API_BASE}/api/video/${job.job_id}`}
                        className="w-full h-full object-cover"
                        preload="metadata"
                      />
                      <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                        <Button
                          size="lg"
                          variant="secondary"
                          className="gap-2"
                          onClick={() => router.push(`/editor/${job.job_id}`)}
                        >
                          <Play className="h-5 w-5" />
                          Open
                        </Button>
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-center justify-center h-full">
                      <FileVideo className="h-12 w-12 text-muted-foreground" />
                    </div>
                  )}
                </div>
                
                {/* Status and Info */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    {getStatusBadge(job.status, job.progress)}
                    <div className="flex items-center gap-1 text-xs text-muted-foreground">
                      <Clock className="h-3 w-3" />
                      {formatDate(job.updated_at)}
                    </div>
                  </div>
                  
                  <div className="text-xs text-muted-foreground truncate">
                    ID: {job.job_id}
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <div className="flex justify-center animate-fade-in" style={{ animationDelay: "400ms" }}>
        <Button 
          variant="outline" 
          onClick={() => router.push("/")}
          className="gap-2"
        >
          <Film className="h-4 w-4" />
          Create New Demo
        </Button>
      </div>
    </main>
  );
}
