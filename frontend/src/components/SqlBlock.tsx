import { useState, type ReactNode } from 'react'

// Strings in quotes, or SQL keywords. Used only to style the text, never to change it.
const TOKEN =
  /('(?:[^']|'')*')|\b(SELECT|FROM|WHERE|GROUP BY|ORDER BY|LEFT JOIN|JOIN|ON|AS|WITH|AND|OR|NOT|IN|IS|NULL|CASE|WHEN|THEN|ELSE|END|SUM|ROUND|COUNT|MAX|MIN|AVG|CAST|COALESCE|FILTER|HAVING|USING|DISTINCT|DESC|ASC|LIMIT|UNION ALL|UNION|BETWEEN|DATE|OVER|PARTITION BY|NULLS LAST)\b/gi

// Main clauses that start a new line when the SQL arrives on one line.
const CLAUSE = /\s+(?=\b(?:FROM|WHERE|GROUP BY|ORDER BY|HAVING|LIMIT|LEFT JOIN|JOIN|UNION ALL|UNION)\b)/gi

/** Display only: puts each main clause on its own line if the query has no line breaks. */
function layout(sql: string): string {
  return sql.includes('\n') ? sql : sql.replace(CLAUSE, '\n')
}

function highlight(sql: string): ReactNode[] {
  const parts: ReactNode[] = []
  let last = 0
  for (const match of sql.matchAll(TOKEN)) {
    const start = match.index ?? 0
    if (start > last) parts.push(sql.slice(last, start))
    const isString = match[1] !== undefined
    parts.push(
      <span key={start} className={isString ? 'text-neutral-300' : 'text-white'}>
        {match[0]}
      </span>,
    )
    last = start + match[0].length
  }
  parts.push(sql.slice(last))
  return parts
}

export function SqlBlock({ sql, compact = false }: { sql: string; compact?: boolean }) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    await navigator.clipboard.writeText(sql)
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  return (
    <div className="relative overflow-hidden rounded-xl bg-ink">
      {!compact && (
        <button
          type="button"
          onClick={copy}
          className="absolute top-3 right-3 rounded-md border border-white/10 px-2 py-1 text-xs text-neutral-400 transition hover:border-white/25 hover:text-white"
        >
          {copied ? 'Copied' : 'Copy'}
        </button>
      )}
      <pre
        className={`overflow-x-auto font-mono leading-relaxed whitespace-pre-wrap text-neutral-500 ${
          compact ? 'max-h-40 p-3.5 text-xs' : 'p-5 pr-20 text-[13px]'
        }`}
      >
        <code>{highlight(layout(sql))}</code>
      </pre>
    </div>
  )
}
