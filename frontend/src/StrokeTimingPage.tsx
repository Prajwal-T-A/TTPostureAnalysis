import { useEffect, useRef, useState, type FormEvent } from 'react';
import { ArrowLeft, Clock3, Film, TriangleAlert } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card';

type Hand = 'left' | 'right';

interface MovementMetrics {
  peak_wrist_speed_body_lengths_per_second: number;
  elbow_angle_range_degrees: number | null;
  shoulder_angle_range_degrees: number | null;
}

interface StrokeInterval {
  start_seconds: number;
  end_seconds: number;
  duration_seconds: number;
}

interface StrokePhase extends StrokeInterval {
  name: string;
  metrics: MovementMetrics;
}

interface StrokeTimingResult {
  quality: 'estimated' | 'low';
  phases: StrokePhase[];
  start_seconds: number | null;
  end_seconds: number | null;
  duration_seconds: number | null;
  metrics: MovementMetrics | null;
  warnings: string[];
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL?.trim() || 'http://localhost:5001').replace(/\/+$/, '');
const MAX_VIDEO_BYTES = 50_000_000;
const PHASE_COLORS: Record<string, string> = {
  Preparation: 'bg-sky-500',
  Backswing: 'bg-indigo-500',
  'Forward swing': 'bg-amber-500',
  'Follow-through': 'bg-emerald-500',
  Recovery: 'bg-teal-600',
};
const MOVEMENT_METRICS = [
  { key: 'peak_wrist_speed_body_lengths_per_second', label: 'Peak wrist speed', unit: 'body lengths/s' },
  { key: 'elbow_angle_range_degrees', label: 'Elbow angle change', unit: '°' },
  { key: 'shoulder_angle_range_degrees', label: 'Shoulder angle change', unit: '°' },
] as const;
const PHASE_NAMES = Object.keys(PHASE_COLORS);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function isNonNegativeNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0;
}

function sameTime(first: number, second: number) {
  return Math.abs(first - second) < 0.000001;
}

function hasInterval(value: Record<string, unknown>): value is Record<string, unknown> & StrokeInterval {
  const { start_seconds: start, end_seconds: end, duration_seconds: duration } = value;
  return isNonNegativeNumber(start) && isNonNegativeNumber(end)
    && isNonNegativeNumber(duration) && end > start && duration > 0
    && sameTime(end - start, duration);
}

function hasMovementMetrics(value: unknown) {
  return isRecord(value) && isNonNegativeNumber(value.peak_wrist_speed_body_lengths_per_second)
    && (value.elbow_angle_range_degrees === null || isNonNegativeNumber(value.elbow_angle_range_degrees))
    && (value.shoulder_angle_range_degrees === null || isNonNegativeNumber(value.shoulder_angle_range_degrees));
}

function isStrokeTimingResult(value: unknown): value is StrokeTimingResult {
  if (!isRecord(value) || !Array.isArray(value.phases) || !Array.isArray(value.warnings)
    || !value.warnings.every((warning) => typeof warning === 'string')) {
    return false;
  }
  if (value.quality === 'low') {
    return value.phases.length === 0 && value.start_seconds === null && value.end_seconds === null
      && value.duration_seconds === null && value.metrics === null;
  }
  if (value.quality !== 'estimated' || !hasInterval(value) || !hasMovementMetrics(value.metrics)
    || value.phases.length !== PHASE_NAMES.length) {
    return false;
  }

  let previousEnd = value.start_seconds;
  for (const [index, phase] of value.phases.entries()) {
    if (!isRecord(phase) || phase.name !== PHASE_NAMES[index] || !hasInterval(phase)
      || !hasMovementMetrics(phase.metrics) || !sameTime(previousEnd, phase.start_seconds)) {
      return false;
    }
    previousEnd = phase.end_seconds;
  }
  return sameTime(previousEnd, value.end_seconds);
}

function seconds(value: number) {
  return value.toFixed(2) + ' s';
}

function measurement(value: number | null, unit: string) {
  return value === null ? '—' : value.toFixed(1) + (unit === '°' ? unit : ' ' + unit);
}

function StrokeTimeline({ result }: { result: StrokeTimingResult }) {
  const { phases, metrics, start_seconds: start, end_seconds: end, duration_seconds: duration } = result;

  if (result.quality !== 'estimated' || start === null || end === null || duration === null || duration <= 0) {
    return null;
  }

  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader>
        <h2 className="text-xl font-semibold">Stroke timeline</h2>
        <CardDescription>Phase boundaries are estimated from body movement.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <div className="rounded-lg bg-slate-100 p-3">
            <dt className="text-sm text-slate-600">Total duration</dt>
            <dd className="mt-1 text-lg font-semibold tabular-nums">{seconds(duration)}</dd>
          </div>
          {metrics && MOVEMENT_METRICS.map(({ key, label, unit }) => (
            <div key={key} className="rounded-lg bg-slate-100 p-3">
              <dt className="text-sm text-slate-600">{label}</dt>
              <dd className="mt-1 text-lg font-semibold tabular-nums">{measurement(metrics[key], unit)}</dd>
            </div>
          ))}
        </dl>
        <div>
          <div className="flex h-5 overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
            {phases.map((phase) => (
              <div
                key={phase.name}
                className={PHASE_COLORS[phase.name] ?? 'bg-slate-500'}
                style={{ width: (100 * phase.duration_seconds / duration) + '%' }}
                title={phase.name + ' · ' + seconds(phase.duration_seconds)}
              />
            ))}
          </div>
          <div className="mt-2 flex justify-between text-xs tabular-nums text-slate-600" aria-hidden="true">
            <span>{seconds(start)}</span>
            <span>{seconds(end)}</span>
          </div>
        </div>
        <div role="region" aria-label="Detailed phase results" tabIndex={0} className="overflow-x-auto">
          <table className="w-full min-w-[44rem] text-left text-sm">
            <caption className="sr-only">Stroke phase timings and movement measurements</caption>
            <thead className="border-b border-slate-200 text-slate-600">
              <tr>
                <th scope="col" className="pb-3 pr-4 font-medium">Phase</th>
                <th scope="col" className="pb-3 pr-4 font-medium">Start</th>
                <th scope="col" className="pb-3 pr-4 font-medium">End</th>
                <th scope="col" className="pb-3 pr-4 font-medium">Duration</th>
                {MOVEMENT_METRICS.map(({ key, label }) => (
                  <th key={key} scope="col" className="pb-3 pr-4 font-medium">{label}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 tabular-nums">
              {phases.map((phase) => (
                <tr key={phase.name}>
                  <th scope="row" className="whitespace-nowrap py-3 pr-4 font-medium">
                    <span aria-hidden="true" className={'mr-2 inline-block h-2.5 w-2.5 rounded-full ' + (PHASE_COLORS[phase.name] ?? 'bg-slate-500')} />
                    {phase.name}
                  </th>
                  <td className="whitespace-nowrap py-3 pr-4">{seconds(phase.start_seconds)}</td>
                  <td className="whitespace-nowrap py-3 pr-4">{seconds(phase.end_seconds)}</td>
                  <td className="whitespace-nowrap py-3 pr-4">{seconds(phase.duration_seconds)}</td>
                  {MOVEMENT_METRICS.map(({ key, unit }) => (
                    <td key={key} className="whitespace-nowrap py-3 pr-4">{measurement(phase.metrics[key], unit)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}

export default function StrokeTimingPage() {
  const [file, setFile] = useState<File | null>(null);
  const [hand, setHand] = useState<Hand>('right');
  const [result, setResult] = useState<StrokeTimingResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const pending = useRef<AbortController | null>(null);

  useEffect(() => () => pending.current?.abort(), []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || pending.current) return;
    setResult(null);
    setError(null);
    if (!/\.(mp4|mov|webm|avi)$/i.test(file.name)) {
      setError('Choose an MP4, MOV, WebM, or AVI video.');
      return;
    }
    if (file.size === 0 || file.size > MAX_VIDEO_BYTES) {
      setError(file.size === 0 ? 'The selected video is empty.' : 'Choose a video of 50 MB or smaller.');
      return;
    }

    const request = new AbortController();
    pending.current = request;
    setBusy(true);
    const form = new FormData();
    form.set('video', file);
    form.set('dominant_hand', hand);

    try {
      const response = await fetch(API_BASE_URL + '/stroke-timing/analyze', {
        method: 'POST',
        body: form,
        signal: request.signal,
      });
      const json: unknown = await response.json().catch(() => null);
      const payload = isRecord(json) ? json : null;
      if (!response.ok || payload?.success !== true) {
        setError(typeof payload?.error === 'string' ? payload.error : 'The server could not analyze this video.');
        return;
      }
      if (!isStrokeTimingResult(payload.data)) {
        setError('The analysis server returned an unexpected result. Please try again.');
        return;
      }
      setResult(payload.data);
    } catch {
      if (!request.signal.aborted) {
        setError('Could not reach the analysis server. Check the connection and try again.');
      }
    } finally {
      pending.current = null;
      if (!request.signal.aborted) setBusy(false);
    }
  }

  return (
    <main className="fixed inset-0 overflow-y-auto bg-slate-50 text-slate-900 [color-scheme:light]">
      <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6 sm:py-12">
        <header className="space-y-3">
          <Link to="/" className="inline-flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900">
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            All analyses
          </Link>
          <div className="flex items-center gap-3">
            <Clock3 className="h-7 w-7 shrink-0 text-amber-600" aria-hidden="true" />
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Stroke Timing Analyzer</h1>
          </div>
          <p className="text-slate-600">Upload a clip showing one complete stroke, from preparation through recovery.</p>
        </header>

        <Card className="border-slate-200 shadow-sm">
          <CardHeader>
            <h2 className="flex items-center gap-2 text-xl font-semibold">
              <Film className="h-5 w-5 text-slate-500" aria-hidden="true" />
              Stroke video
            </h2>
          </CardHeader>
          <CardContent>
            <form className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_10rem_auto] sm:items-end" onSubmit={handleSubmit}>
              <div className="min-w-0 space-y-1.5">
                <label htmlFor="stroke-video" className="block text-sm font-medium">Video file</label>
                <input
                  id="stroke-video"
                  type="file"
                  accept=".mp4,.mov,.webm,.avi"
                  disabled={busy}
                  aria-describedby="stroke-formats"
                  onChange={(event) => {
                    setFile(event.currentTarget.files?.[0] ?? null);
                    setResult(null);
                    setError(null);
                  }}
                  className="block w-full rounded-md border border-slate-300 bg-white text-sm file:mr-3 file:cursor-pointer file:border-0 file:bg-slate-100 file:px-3 file:py-2.5 file:font-medium disabled:opacity-60"
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="stroke-hand" className="block text-sm font-medium">Dominant hand</label>
                <select
                  id="stroke-hand"
                  value={hand}
                  disabled={busy}
                  onChange={(event) => {
                    setHand(event.currentTarget.value === 'left' ? 'left' : 'right');
                    setResult(null);
                    setError(null);
                  }}
                  className="h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm disabled:opacity-60"
                >
                  <option value="right">Right</option>
                  <option value="left">Left</option>
                </select>
              </div>
              <Button type="submit" size="lg" disabled={!file || busy} className="bg-slate-900 text-white hover:bg-slate-700">
                {busy ? 'Analyzing…' : 'Analyze stroke'}
              </Button>
            </form>
            <p id="stroke-formats" className="mt-2 text-xs text-slate-600">MP4, MOV, WebM, or AVI · Up to 50 MB and 3,600 frames</p>
            {busy && <p role="status" className="mt-4 text-sm text-slate-700">Extracting landmarks and estimating phases…</p>}
            {error && <p role="alert" className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-900">{error}</p>}
          </CardContent>
        </Card>

        <section aria-label="Analysis results" aria-live="polite" aria-busy={busy} className="space-y-4">
          {result && (result.quality === 'low' || result.warnings.length > 0) && (
            <div className="flex gap-3 rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950">
              <TriangleAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
              <div>
                <h2 className="font-semibold">{result.quality === 'low' ? 'Low detection quality' : 'Analysis warnings'}</h2>
                {result.warnings.length > 0 && (
                  <ul className="mt-1 list-disc space-y-1 pl-4">
                    {result.warnings.map((warning) => <li key={warning}>{warning}</li>)}
                  </ul>
                )}
              </div>
            </div>
          )}
          {result && <StrokeTimeline result={result} />}
        </section>
      </div>
    </main>
  );
}
