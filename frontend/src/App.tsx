import { useCallback, useEffect, useState } from 'react'
import {
  analyzeStream,
  fetchStatus,
  STEPS,
  STEP_LABELS,
  type AnalyzeResult,
  type PipelineEvent,
  type SearchResult,
  type Step,
  type StatusResponse,
} from './api'

type StepState = 'pending' | 'running' | 'done' | 'skipped' | 'error'

const EMPTY_RESULT: AnalyzeResult = {
  caption: null,
  keywords: null,
  search_results: null,
  summary: null,
  error: null,
}

const initialSteps = (): Record<Step, StepState> => ({
  caption: 'pending',
  keywords: 'pending',
  search: 'pending',
  summary: 'pending',
})

export default function App() {
  const [status, setStatus] = useState<StatusResponse | null>(null)
  const [imageFile, setImageFile] = useState<File | null>(null)
  const [imagePreview, setImagePreview] = useState<string | null>(null)
  const [text, setText] = useState('')
  const [running, setRunning] = useState(false)
  const [steps, setSteps] = useState<Record<Step, StepState>>(initialSteps)
  const [result, setResult] = useState<AnalyzeResult>(EMPTY_RESULT)
  const [notice, setNotice] = useState<string | null>(null)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  // 모델 준비 여부 / GPU 상태를 주기적으로 폴링
  useEffect(() => {
    let active = true
    const poll = async () => {
      try {
        const s = await fetchStatus()
        if (active) setStatus(s)
      } catch {
        if (active) setStatus(null)
      }
    }
    poll()
    const id = setInterval(poll, 3000)
    return () => {
      active = false
      clearInterval(id)
    }
  }, [])

  const onPickImage = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null
    setImageFile(file)
    setImagePreview((prev) => {
      if (prev) URL.revokeObjectURL(prev)
      return file ? URL.createObjectURL(file) : null
    })
  }

  const clearImage = () => {
    setImageFile(null)
    setImagePreview((prev) => {
      if (prev) URL.revokeObjectURL(prev)
      return null
    })
  }

  const handleEvent = useCallback((ev: PipelineEvent) => {
    switch (ev.type) {
      case 'step_start':
        setSteps((s) => ({ ...s, [ev.step]: 'running' }))
        break
      case 'step_skipped':
        setSteps((s) => ({ ...s, [ev.step]: 'skipped' }))
        break
      case 'step_error':
        setSteps((s) => ({ ...s, [ev.step]: 'error' }))
        break
      case 'step_done':
        setSteps((s) => ({ ...s, [ev.step]: 'done' }))
        setResult((r) => {
          if (ev.step === 'caption') return { ...r, caption: ev.data as string }
          if (ev.step === 'keywords') return { ...r, keywords: ev.data as string[] }
          if (ev.step === 'search')
            return { ...r, search_results: ev.data as SearchResult[] }
          if (ev.step === 'summary') return { ...r, summary: ev.data as string }
          return r
        })
        break
      case 'queued':
        setNotice(ev.message)
        break
      case 'done':
        setResult(ev.result)
        break
      case 'fatal':
        setErrorMsg(ev.message)
        break
    }
  }, [])

  const handleSubmit = async () => {
    if (running) return
    setRunning(true)
    setNotice(null)
    setErrorMsg(null)
    setResult(EMPTY_RESULT)
    setSteps(initialSteps())
    try {
      for await (const ev of analyzeStream(imageFile, text)) {
        handleEvent(ev)
      }
    } catch (e) {
      setErrorMsg(e instanceof Error ? e.message : String(e))
    } finally {
      setRunning(false)
    }
  }

  const ready = status?.ready ?? false
  const canSubmit = ready && !running && (imageFile !== null || text.trim() !== '')

  return (
    <div className="min-h-screen bg-slate-100 text-slate-800">
      <div className="mx-auto max-w-5xl px-4 py-8">
        <Header status={status} />

        {status && !ready && (
          <Banner kind="info">
            {status.load_error
              ? `모델 로딩 실패: ${status.load_error}`
              : '모델을 로딩 중입니다… 준비되면 분석을 시작할 수 있습니다.'}
          </Banner>
        )}
        {!status && (
          <Banner kind="warn">백엔드 서버에 연결할 수 없습니다 (localhost:8000).</Banner>
        )}

        <div className="mt-6 grid gap-6 md:grid-cols-2">
          {/* 입력 패널 */}
          <section className="rounded-xl bg-white p-5 shadow-sm">
            <h2 className="mb-4 text-lg font-semibold">입력</h2>

            <label className="mb-2 block text-sm font-medium text-slate-600">
              이미지 (선택)
            </label>
            {imagePreview ? (
              <div className="relative mb-4">
                <img
                  src={imagePreview}
                  alt="업로드 미리보기"
                  className="max-h-64 w-full rounded-lg object-contain ring-1 ring-slate-200"
                />
                <button
                  onClick={clearImage}
                  className="absolute right-2 top-2 rounded-md bg-slate-900/70 px-2 py-1 text-xs text-white hover:bg-slate-900"
                >
                  제거
                </button>
              </div>
            ) : (
              <label className="mb-4 flex h-32 cursor-pointer items-center justify-center rounded-lg border-2 border-dashed border-slate-300 text-sm text-slate-400 hover:border-indigo-400 hover:text-indigo-500">
                클릭하여 이미지 업로드
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={onPickImage}
                />
              </label>
            )}

            <label className="mb-2 block text-sm font-medium text-slate-600">
              텍스트 (선택)
            </label>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={4}
              placeholder="질문이나 설명을 입력하세요…"
              className="mb-4 w-full resize-y rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
            />

            <button
              onClick={handleSubmit}
              disabled={!canSubmit}
              className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 font-medium text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              {running ? '분석 중…' : '분석 시작'}
            </button>

            {notice && <p className="mt-3 text-sm text-amber-600">{notice}</p>}
            {errorMsg && (
              <Banner kind="error" className="mt-3">
                {errorMsg}
              </Banner>
            )}

            <StepList steps={steps} />
          </section>

          {/* 결과 패널 */}
          <section className="space-y-4">
            <ResultCard title="1. 이미지 캡션">
              <TextBlock value={result.caption} placeholder="(이미지 없음)" />
            </ResultCard>

            <ResultCard title="2. 추출된 키워드">
              {result.keywords && result.keywords.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {result.keywords.map((kw, i) => (
                    <span
                      key={i}
                      className="rounded-full bg-indigo-50 px-3 py-1 text-sm text-indigo-700"
                    >
                      {kw}
                    </span>
                  ))}
                </div>
              ) : (
                <Placeholder>(대기 중)</Placeholder>
              )}
            </ResultCard>

            <ResultCard title="3. 검색 결과">
              {result.search_results && result.search_results.length > 0 ? (
                <ul className="space-y-3">
                  {result.search_results.map((r, i) => (
                    <li key={i} className="border-l-2 border-indigo-200 pl-3">
                      <a
                        href={r.url}
                        target="_blank"
                        rel="noreferrer"
                        className="font-medium text-indigo-600 hover:underline"
                      >
                        {r.title}
                      </a>
                      <p className="mt-0.5 text-sm text-slate-500">{r.snippet}</p>
                    </li>
                  ))}
                </ul>
              ) : result.search_results ? (
                <Placeholder>(검색 결과 없음)</Placeholder>
              ) : (
                <Placeholder>(대기 중)</Placeholder>
              )}
            </ResultCard>

            <ResultCard title="4. 최종 요약">
              <TextBlock value={result.summary} placeholder="(대기 중)" />
              {result.error && (
                <p className="mt-2 text-sm text-amber-600">⚠ {result.error}</p>
              )}
            </ResultCard>
          </section>
        </div>
      </div>
    </div>
  )
}

/* ----------------------------- 하위 컴포넌트 ----------------------------- */

function Header({ status }: { status: StatusResponse | null }) {
  const gpu = status?.gpu
  return (
    <header className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Qwen Vision Agent</h1>
        <p className="text-sm text-slate-500">
          이미지·텍스트를 분석해 웹 검색으로 관련 정보를 찾아 요약합니다.
        </p>
      </div>
      <div className="text-right text-xs text-slate-500">
        <div>
          <span
            className={
              status?.ready
                ? 'font-medium text-emerald-600'
                : 'font-medium text-amber-600'
            }
          >
            ● {status ? (status.ready ? '모델 준비됨' : '모델 로딩 중') : '연결 끊김'}
          </span>
        </div>
        {gpu?.available && (
          <div className="mt-0.5">
            {gpu.device} · VRAM {gpu.allocated_gb?.toFixed(1)}/{gpu.total_gb?.toFixed(1)} GB
          </div>
        )}
      </div>
    </header>
  )
}

function StepList({ steps }: { steps: Record<Step, StepState> }) {
  const icon: Record<StepState, string> = {
    pending: '○',
    running: '◐',
    done: '✓',
    skipped: '—',
    error: '✕',
  }
  const color: Record<StepState, string> = {
    pending: 'text-slate-300',
    running: 'text-indigo-600',
    done: 'text-emerald-600',
    skipped: 'text-slate-400',
    error: 'text-red-500',
  }
  return (
    <ol className="mt-5 space-y-1.5">
      {STEPS.map((step) => {
        const st = steps[step]
        return (
          <li key={step} className="flex items-center gap-2 text-sm">
            <span
              className={`${color[st]} ${st === 'running' ? 'animate-spin' : ''} inline-block w-4 text-center`}
            >
              {icon[st]}
            </span>
            <span className={st === 'pending' ? 'text-slate-400' : 'text-slate-700'}>
              {STEP_LABELS[step]}
            </span>
          </li>
        )
      })}
    </ol>
  )
}

function ResultCard({
  title,
  children,
}: {
  title: string
  children: React.ReactNode
}) {
  return (
    <div className="rounded-xl bg-white p-5 shadow-sm">
      <h3 className="mb-2 text-sm font-semibold text-slate-700">{title}</h3>
      {children}
    </div>
  )
}

function TextBlock({
  value,
  placeholder,
}: {
  value: string | null
  placeholder: string
}) {
  if (!value) return <Placeholder>{placeholder}</Placeholder>
  return (
    <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700">
      {value}
    </p>
  )
}

function Placeholder({ children }: { children: React.ReactNode }) {
  return <p className="text-sm text-slate-400">{children}</p>
}

function Banner({
  kind,
  children,
  className = '',
}: {
  kind: 'info' | 'warn' | 'error'
  children: React.ReactNode
  className?: string
}) {
  const styles = {
    info: 'bg-indigo-50 text-indigo-700',
    warn: 'bg-amber-50 text-amber-700',
    error: 'bg-red-50 text-red-700',
  }
  return (
    <div className={`mt-4 rounded-lg px-4 py-2.5 text-sm ${styles[kind]} ${className}`}>
      {children}
    </div>
  )
}
