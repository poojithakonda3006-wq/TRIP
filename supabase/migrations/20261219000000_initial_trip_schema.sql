create table if not exists public.saved_trips (
  trip_id text primary key,
  user_id uuid,
  payload jsonb not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.trip_expenses (
  expense_id text primary key,
  trip_id text not null references public.saved_trips(trip_id) on delete cascade,
  user_id uuid,
  payload jsonb not null,
  spent_at timestamptz not null default now()
);

create index if not exists trip_expenses_trip_id_idx
  on public.trip_expenses(trip_id);

alter table public.saved_trips enable row level security;
alter table public.trip_expenses enable row level security;

create policy "Users can read own saved trips"
  on public.saved_trips for select
  using (auth.uid() = user_id);

create policy "Users can write own saved trips"
  on public.saved_trips for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "Users can read own trip expenses"
  on public.trip_expenses for select
  using (auth.uid() = user_id);

create policy "Users can write own trip expenses"
  on public.trip_expenses for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);
