import type { Cell } from '../types'
import { formatCell, isNumber, prettyColumn } from '../lib/format'

interface RowsTableProps {
  columns: string[]
  rows: Cell[][]
}

export function RowsTable({ columns, rows }: RowsTableProps) {
  // A column is right-aligned when its values are numbers, like in a spreadsheet.
  const numeric = columns.map((_, index) => rows.some((row) => isNumber(row[index])))

  return (
    <div className="max-h-96 overflow-auto rounded-xl border border-line">
      <table className="w-full border-collapse text-sm">
        <thead className="sticky top-0 bg-subtle">
          <tr>
            {columns.map((column, index) => (
              <th
                key={column}
                scope="col"
                title={column}
                className={`border-b border-line px-4 py-2.5 text-xs font-medium whitespace-nowrap text-muted ${
                  numeric[index] ? 'text-right' : 'text-left'
                }`}
              >
                {prettyColumn(column)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr
              key={rowIndex}
              className="animate-rise border-b border-line last:border-0 hover:bg-subtle/60"
              style={{ animationDelay: `${Math.min(rowIndex, 12) * 40}ms` }}
            >
              {row.map((cell, index) => (
                <td
                  key={index}
                  className={`px-4 py-2.5 whitespace-nowrap ${numeric[index] ? 'text-right font-mono text-[13px] tabular-nums' : ''}`}
                >
                  {formatCell(cell)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
