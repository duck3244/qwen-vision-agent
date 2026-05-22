// 백엔드 API 클라이언트 — 상태 조회 및 SSE 분석 스트리밍.

export type Step = 'caption' | 'keywords' | 'search' | 'summary'

export const STEPS: Step[] = ['caption', 'keywords', 'search', 'summary']

export const STEP_LABELS: Record<Step, string> = {
  caption: '이미지 캡션',
  keywords: '키워드 추출',
  search: '웹 검색',
  summary: '요약 생성',
}

export interface SearchResult {
  title: string
  url: string
  snippet: string
}

export interface AnalyzeResult {
  caption: string | null
  keywords: string[] | null
  search_results: SearchResult[] | null
  summary: string | null
  error: string | null
}

export interface GpuInfo {
  available: boolean
  device?: string
  allocated_gb?: number
  reserved_gb?: number
  total_gb?: number
  free_gb?: number
}

export interface StatusResponse {
  ready: boolean
  load_error: string | null
  gpu: GpuInfo
}

// SSE로 수신하는 파이프라인 이벤트.
export type PipelineEvent =
  | { type: 'step_start'; step: Step }
  | { type: 'step_done'; step: Step; data: unknown }
  | { type: 'step_skipped'; step: Step }
  | { type: 'step_error'; step: Step; message: string }
  | { type: 'queued'; message: string }
  | { type: 'done'; result: AnalyzeResult }
  | { type: 'fatal'; message: string }

export async function fetchStatus(): Promise<StatusResponse> {
  const res = await fetch('/api/status')
  if (!res.ok) throw new Error(`상태 조회 실패 (HTTP ${res.status})`)
  return res.json()
}

/**
 * 이미지/텍스트를 분석하고 진행 이벤트를 비동기 제너레이터로 스트리밍한다.
 *
 * EventSource는 GET만 지원하므로, multipart POST + ReadableStream으로
 * `text/event-stream` 응답을 직접 파싱한다.
 */
export async function* analyzeStream(
  image: File | null,
  text: string,
): AsyncGenerator<PipelineEvent> {
  const form = new FormData()
  if (image) form.append('image', image)
  if (text.trim()) form.append('text', text.trim())

  const res = await fetch('/api/analyze', { method: 'POST', body: form })

  if (!res.ok || !res.body) {
    let message = `요청 실패 (HTTP ${res.status})`
    try {
      const body = await res.json()
      if (body?.detail) message = body.detail
    } catch {
      // JSON이 아니면 기본 메시지 사용
    }
    throw new Error(message)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    // sse-starlette는 \r\n을 쓰므로 \n으로 정규화
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n')

    let sep: number
    // 이벤트는 빈 줄(\n\n)로 구분
    while ((sep = buffer.indexOf('\n\n')) !== -1) {
      const chunk = buffer.slice(0, sep)
      buffer = buffer.slice(sep + 2)

      const dataLines = chunk
        .split('\n')
        .filter((line) => line.startsWith('data:'))
      if (dataLines.length === 0) continue // 주석(": ping") 등은 무시

      const payload = dataLines
        .map((line) => line.slice(5).replace(/^ /, ''))
        .join('\n')
      try {
        yield JSON.parse(payload) as PipelineEvent
      } catch {
        // 파싱 불가 페이로드는 건너뜀
      }
    }
  }
}
