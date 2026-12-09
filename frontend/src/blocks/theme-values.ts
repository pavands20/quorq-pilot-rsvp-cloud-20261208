import type { SlotTheme } from "./types";

export const slotTheme: SlotTheme = {
  AuthForm: {
    error: "text-xs text-red-600",
    field: "flex flex-col gap-1",
    form: "flex flex-col gap-4",
    input:
      "h-9 w-full px-2 text-sm bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] placeholder:text-[var(--brand-fg-muted)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    label: "text-xs font-semibold uppercase tracking-widest text-[var(--brand-fg-muted)]",
    link: "text-xs underline underline-offset-2 text-[var(--brand-fg)] hover:text-[var(--brand-accent)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    notice:
      "mt-3 px-2 py-1.5 text-xs text-[var(--brand-fg-muted)] border-2 border-[var(--brand-border)] rounded-[var(--brand-radius)]",
    root: "w-full max-w-sm mx-auto p-6 bg-[var(--brand-bg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    sso: "flex flex-col gap-2 mt-4 pt-4 border-t-2 border-[var(--brand-primary)]",
    ssoButton:
      "h-9 w-full px-4 text-xs font-semibold uppercase tracking-widest bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    submit:
      "h-9 w-full px-4 text-xs font-semibold uppercase tracking-widest bg-[var(--brand-primary)] text-[var(--brand-bg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] hover:bg-[var(--brand-hover)] hover:text-[var(--brand-fg)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)] focus-visible:ring-offset-2",
    title:
      "text-xl font-bold tracking-tight uppercase text-[var(--brand-fg)] font-[family-name:var(--brand-font-heading)] mb-5",
  },
  DataForm: {
    actions: "flex items-center justify-end gap-2 pt-4 border-t-2 border-[var(--brand-primary)]",
    checkbox:
      "h-4 w-4 accent-[var(--brand-primary)] bg-[var(--brand-surface)] border-2 border-[var(--brand-primary)] rounded-none hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    error: "text-xs text-red-600",
    field: "flex flex-col gap-1",
    input:
      "h-9 w-full px-2 text-sm bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] placeholder:text-[var(--brand-fg-muted)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    label: "text-xs font-semibold uppercase tracking-widest text-[var(--brand-fg-muted)]",
    notice:
      "px-2 py-1.5 text-xs text-[var(--brand-fg-muted)] border-2 border-[var(--brand-border)] rounded-[var(--brand-radius)]",
    root: "w-full bg-[var(--brand-bg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] p-5 flex flex-col gap-4 font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    select:
      "h-9 w-full px-2 text-sm bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    submit:
      "h-9 px-5 text-xs font-semibold uppercase tracking-widest bg-[var(--brand-primary)] text-[var(--brand-bg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] hover:bg-[var(--brand-hover)] hover:text-[var(--brand-fg)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)] focus-visible:ring-offset-2",
    textarea:
      "w-full min-h-24 px-2 py-1.5 text-sm bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] placeholder:text-[var(--brand-fg-muted)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
  },
  DataList: {
    action:
      "h-7 px-2 text-xs uppercase tracking-wider bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    badge:
      "px-1.5 py-0.5 text-xs font-semibold uppercase tracking-widest text-[var(--brand-accent)] border-2 border-[var(--brand-accent)] rounded-[var(--brand-radius)]",
    empty: "px-3 py-10 text-center text-sm uppercase tracking-wider text-[var(--brand-fg-muted)]",
    error: "px-3 py-4 text-sm text-red-600 border-t-2 border-[var(--brand-primary)]",
    image:
      "h-9 w-9 object-cover border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)]",
    item: "flex items-center gap-3 px-3 py-2 hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    itemMeta: "ml-auto text-xs tabular-nums text-[var(--brand-fg-muted)]",
    itemSubtitle: "text-xs text-[var(--brand-fg-muted)]",
    itemTitle:
      "text-sm font-semibold tracking-tight text-[var(--brand-fg)] font-[family-name:var(--brand-font-heading)]",
    list: "divide-y divide-[var(--brand-border)]",
    root: "w-full bg-[var(--brand-bg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    search:
      "h-8 w-full px-2 text-sm bg-[var(--brand-surface)] text-[var(--brand-fg)] border-b-2 border-[var(--brand-primary)] rounded-none placeholder:text-[var(--brand-fg-muted)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    skeleton: "h-4 w-full bg-[var(--brand-hover)] animate-pulse rounded-[var(--brand-radius)]",
  },
  DataTable: {
    cell: "px-3 py-1.5 align-middle text-[var(--brand-fg)] tabular-nums",
    empty: "px-3 py-10 text-center text-sm text-[var(--brand-fg-muted)] uppercase tracking-wider",
    error: "px-3 py-4 text-sm text-red-600 border-t-2 border-[var(--brand-primary)]",
    filter:
      "h-8 w-full sm:w-40 px-2 text-xs uppercase tracking-wider bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    head: "border-b-2 border-[var(--brand-primary)]",
    headCell:
      "px-3 py-2 text-left text-xs font-semibold uppercase tracking-widest text-[var(--brand-fg)] font-[family-name:var(--brand-font-heading)]",
    pageButton:
      "h-7 min-w-7 px-2 text-xs uppercase tracking-wider bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)] disabled:opacity-40",
    pagination:
      "flex flex-wrap items-center justify-end gap-2 px-3 py-2 border-t-2 border-[var(--brand-primary)] text-xs tabular-nums",
    root: "w-full bg-[var(--brand-bg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    row: "border-b border-[var(--brand-border)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    search:
      "h-8 w-full sm:w-64 px-2 text-sm bg-[var(--brand-surface)] text-[var(--brand-fg)] border-2 border-[var(--brand-primary)] rounded-[var(--brand-radius)] placeholder:text-[var(--brand-fg-muted)] hover:bg-[var(--brand-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]",
    skeleton: "h-4 w-full bg-[var(--brand-hover)] animate-pulse rounded-[var(--brand-radius)]",
    // Scoped to the table itself (no wrapper markup needed): `block` lets it scroll on its
    // own axis at 360px while the rest of the prefab (toolbar, pagination) stays put.
    table: "block w-full overflow-x-auto border-collapse text-sm tabular-nums",
    toolbar:
      "flex flex-wrap items-center justify-between gap-3 px-3 py-2 border-b-2 border-[var(--brand-primary)]",
  },
};
