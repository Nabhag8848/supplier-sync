-- Suppliers table (starter schema for supplier-sync)
create table if not exists public.suppliers (
    id bigint generated always as identity primary key,
    name text not null,
    created_at timestamptz not null default now()
);

alter table public.suppliers enable row level security;

-- Service role bypasses RLS; add user-facing policies when you add auth.
create policy "service role full access"
    on public.suppliers
    for all
    to service_role
    using (true)
    with check (true);

create index if not exists suppliers_created_at_idx on public.suppliers (created_at desc);