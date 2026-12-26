import React from 'react';

const STATUS_STYLES = {
  VERIFIED: 'border-emerald-700/70 bg-emerald-950/50 text-emerald-300',
  VERIFIED_RECORDED: 'border-emerald-700/70 bg-emerald-950/50 text-emerald-300',
  JUDICIALLY_VERIFIED_AND_SEALED: 'border-emerald-700/70 bg-emerald-950/50 text-emerald-300',
  GROUNDED: 'border-emerald-700/70 bg-emerald-950/50 text-emerald-300',
  OCR_VERIFIED: 'border-emerald-700/70 bg-emerald-950/50 text-emerald-300',
  READY: 'border-emerald-700/70 bg-emerald-950/50 text-emerald-300',
  SUPPORTED: 'border-emerald-700/70 bg-emerald-950/50 text-emerald-300',
  EMBEDDING_EXTRACTED: 'border-emerald-700/70 bg-emerald-950/50 text-emerald-300',
  SIMULATED: 'border-amber-700/70 bg-amber-950/50 text-amber-300',
  LOW_CONFIDENCE: 'border-amber-700/70 bg-amber-950/50 text-amber-300',
  CONFLICTING_EVIDENCE: 'border-amber-600/80 bg-amber-950/60 text-amber-200',
  DEGRADED_DETECT_ONLY: 'border-amber-700/70 bg-amber-950/50 text-amber-300',
  DETECTED_NO_EMBEDDING: 'border-amber-700/70 bg-amber-950/50 text-amber-300',
  ENROLLED_DETECT_ONLY: 'border-amber-700/70 bg-amber-950/50 text-amber-300',
  REQUIRES_HUMAN_VERIFICATION: 'border-amber-600/80 bg-amber-950/60 text-amber-200',
  TAMPER_DETECTED: 'border-red-700/80 bg-red-950/60 text-red-300',
  QUALITY_FAILED: 'border-red-700/70 bg-red-950/50 text-red-300',
  ERROR: 'border-red-700/70 bg-red-950/50 text-red-300',
  INSUFFICIENT_EVIDENCE: 'border-rose-700/70 bg-rose-950/50 text-rose-200',
  UNAVAILABLE: 'border-zinc-600 bg-zinc-900 text-zinc-300',
  OCR_UNAVAILABLE: 'border-zinc-600 bg-zinc-900 text-zinc-300',
  NO_FACE_DETECTED: 'border-zinc-600 bg-zinc-900 text-zinc-300',
};

export default function StatusBadge({ status, label, className = '' }) {
  const key = String(status || 'UNAVAILABLE').toUpperCase();
  const tone = STATUS_STYLES[key] || STATUS_STYLES.UNAVAILABLE;
  return (
    <span
      className={`inline-flex items-center px-1.5 py-0.5 rounded-sm border font-mono text-[10px] font-bold tracking-wider uppercase whitespace-nowrap tabular-nums ${tone} ${className}`}
    >
      {label || key.replace(/_/g, ' ')}
    </span>
  );
}
