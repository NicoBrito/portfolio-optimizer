import { useRef, useState } from "react";

/** A button that opens the selected CSV in a popup. */
export function CsvPreview({ file }: { file: File }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [rows, setRows] = useState<string[][]>([]);

  async function open() {
    const lines = (await file.text()).trim().split(/\r?\n/);
    setRows(lines.map((line) => line.split(",")));
    dialog.current?.showModal();
  }

  const [header = [], ...days] = rows;

  return (
    <>
      <button
        type="button"
        onClick={open}
        aria-label="View file"
        title="View file"
        className="cursor-pointer text-accent hover:text-accent-dark"
      >
        <EyeIcon />
      </button>

      <dialog
        ref={dialog}
        aria-label={file.name}
        className="m-auto max-w-[90vw] rounded-3xl p-6 text-ink backdrop:bg-ink/40"
      >
        <div className="mb-4 flex items-center justify-between gap-6">
          <h2 className="text-xl font-medium">
            {file.name} <span className="text-sm text-muted">{days.length} rows</span>
          </h2>
          <button
            type="button"
            onClick={() => dialog.current?.close()}
            aria-label="Close"
            className="cursor-pointer px-2 text-3xl leading-none text-muted hover:text-ink"
          >
            ×
          </button>
        </div>

        <div className="max-h-[70vh] overflow-auto">
          <table className="text-right text-sm whitespace-nowrap tabular-nums">
            <thead className="sticky top-0 bg-surface">
              <tr>
                {header.map((name, column) => (
                  <th key={column} className="px-3 py-2 font-medium">
                    {name || "Date"}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {days.map(([date, ...returns], row) => (
                <tr key={row} className="border-b border-line">
                  <td className="px-3 py-1.5 text-muted">{date}</td>
                  {returns.map((value, column) => (
                    <td key={column} className="px-3 py-1.5">
                      {value && Number(value).toFixed(4)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </dialog>
    </>
  );
}

function EyeIcon() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      className="size-5 fill-none stroke-current stroke-2"
    >
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  );
}
