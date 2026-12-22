create table payload(id bigint primary key, body text not null);
create table ticks(seq bigint generated always as identity primary key, committed_at timestamptz not null default clock_timestamp());
create table usable(id bigint generated always as identity primary key, at timestamptz default clock_timestamp());
