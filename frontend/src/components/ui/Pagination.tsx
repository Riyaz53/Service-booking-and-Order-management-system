// "Previous  Page 2 of 5  Next" under every list.

import Button from "./Button";

type Props = { page: number; pages: number; total: number; onChange: (page: number) => void };

export default function Pagination({ page, pages, total, onChange }: Props) {
  if (pages <= 1) return null; // nothing to page through

  return (
    <div className="mt-6 flex items-center justify-between text-sm text-slate-600">
      <span>{total} results</span>
      <div className="flex items-center gap-3">
        <Button variant="secondary" disabled={page <= 1} onClick={() => onChange(page - 1)}>
          Previous
        </Button>
        <span>
          Page {page} of {pages}
        </span>
        <Button variant="secondary" disabled={page >= pages} onClick={() => onChange(page + 1)}>
          Next
        </Button>
      </div>
    </div>
  );
}
