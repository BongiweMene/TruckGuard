-- ============================================================
-- TruckGuard AI - Phase 2: authentication, roles and RLS
-- Run once in the Supabase SQL editor (Dashboard > SQL Editor).
-- ============================================================

create extension if not exists "pgcrypto";

-- ---------- Core tables ----------

create table if not exists public.fleets (
    id            uuid primary key default gen_random_uuid(),
    fleet_code    text not null unique,          -- the human "Fleet ID"
    company_name  text not null,
    created_at    timestamptz not null default now()
);

-- One row per authenticated user. The role is set ONLY by the
-- signup trigger below, never by the client.
create table if not exists public.profiles (
    id          uuid primary key references auth.users(id) on delete cascade,
    role        text not null check (role in ('driver', 'manager')),
    full_name   text not null,
    phone       text,
    created_at  timestamptz not null default now()
);

create table if not exists public.driver_profiles (
    user_id                 uuid primary key references public.profiles(id) on delete cascade,
    driver_code             text not null unique,   -- the "Driver ID"
    licence_number          text not null,
    licence_expiry          date not null,
    licence_category        text not null,
    requested_vehicle       text,                   -- driver's claim; manager confirms
    emergency_contact_name  text,
    emergency_contact_phone text,
    fleet_id                uuid references public.fleets(id),  -- set by a manager
    employment_status       text not null default 'pending'
        check (employment_status in ('pending', 'active', 'suspended', 'terminated'))
);

create table if not exists public.fleet_managers (
    user_id        uuid primary key references public.profiles(id) on delete cascade,
    fleet_id       uuid not null references public.fleets(id),
    company_name   text not null,
    company_email  text not null,
    contact_number text
);

-- Admin-created invitations. Managers cannot self-register without one.
create table if not exists public.manager_invites (
    id          uuid primary key default gen_random_uuid(),
    email       text not null,
    fleet_id    uuid not null references public.fleets(id),
    used_at     timestamptz,
    created_at  timestamptz not null default now()
);
create unique index if not exists manager_invites_open_email
    on public.manager_invites (lower(email)) where used_at is null;

create index if not exists driver_profiles_fleet_idx on public.driver_profiles (fleet_id);
create index if not exists fleet_managers_fleet_idx  on public.fleet_managers (fleet_id);

-- ---------- Helper functions (used by RLS) ----------

create or replace function public.app_role()
returns text language sql stable security definer set search_path = public as $$
    select role from public.profiles where id = auth.uid()
$$;

create or replace function public.app_fleet_id()
returns uuid language sql stable security definer set search_path = public as $$
    select fleet_id from public.fleet_managers where user_id = auth.uid()
$$;

-- ---------- Signup trigger: this is where roles are decided ----------

create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
declare
    meta        jsonb := coalesce(new.raw_user_meta_data, '{}'::jsonb);
    wanted_role text  := meta ->> 'role';
    invite      public.manager_invites%rowtype;
begin
    if wanted_role = 'driver' then
        insert into public.profiles (id, role, full_name, phone)
        values (new.id, 'driver', meta ->> 'full_name', meta ->> 'phone');

        insert into public.driver_profiles (
            user_id, driver_code, licence_number, licence_expiry, licence_category,
            requested_vehicle, emergency_contact_name, emergency_contact_phone)
        values (
            new.id,
            meta ->> 'driver_code',
            meta ->> 'licence_number',
            (meta ->> 'licence_expiry')::date,
            meta ->> 'licence_category',
            nullif(meta ->> 'requested_vehicle', ''),
            meta ->> 'emergency_contact_name',
            meta ->> 'emergency_contact_phone');

    elsif wanted_role = 'manager' then
        select * into invite
        from public.manager_invites
        where lower(email) = lower(new.email) and used_at is null
        limit 1;

        if not found then
            raise exception 'Fleet manager registration requires an invitation from an administrator.';
        end if;

        insert into public.profiles (id, role, full_name, phone)
        values (new.id, 'manager', meta ->> 'full_name', meta ->> 'contact_number');

        insert into public.fleet_managers (user_id, fleet_id, company_name, company_email, contact_number)
        select new.id, invite.fleet_id, f.company_name, new.email, meta ->> 'contact_number'
        from public.fleets f where f.id = invite.fleet_id;

        update public.manager_invites set used_at = now() where id = invite.id;
    else
        raise exception 'Unknown account type.';
    end if;

    return new;
end $$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
    after insert on auth.users
    for each row execute function public.handle_new_user();

-- ---------- Row Level Security ----------

alter table public.fleets           enable row level security;
alter table public.profiles         enable row level security;
alter table public.driver_profiles  enable row level security;
alter table public.fleet_managers   enable row level security;
alter table public.manager_invites  enable row level security;

-- profiles: you see yourself; managers also see drivers in their fleet.
create policy profiles_self_select on public.profiles
    for select using (id = auth.uid());
create policy profiles_manager_select on public.profiles
    for select using (
        public.app_role() = 'manager'
        and exists (select 1 from public.driver_profiles d
                    where d.user_id = profiles.id and d.fleet_id = public.app_fleet_id()));
-- Name and phone may be edited by the owner; role cannot (see trigger below).
create policy profiles_self_update on public.profiles
    for update using (id = auth.uid()) with check (id = auth.uid());

-- driver_profiles: driver reads own row; manager reads drivers in own fleet.
create policy driver_self_select on public.driver_profiles
    for select using (user_id = auth.uid());
create policy driver_manager_select on public.driver_profiles
    for select using (public.app_role() = 'manager' and fleet_id = public.app_fleet_id());
-- Drivers may update only contact details (column grant below enforces which).
create policy driver_self_update on public.driver_profiles
    for update using (user_id = auth.uid()) with check (user_id = auth.uid());

-- fleet_managers: a manager sees only their own row.
create policy manager_self_select on public.fleet_managers
    for select using (user_id = auth.uid());

-- fleets: a manager sees only their own fleet.
create policy fleets_manager_select on public.fleets
    for select using (id = public.app_fleet_id());

-- manager_invites: no client access at all (admin / service role only).
-- (RLS enabled with no policy = deny all.)

-- ---------- Column-level protection ----------
-- Stop clients changing role, fleet, employment status, licence identity, etc.
revoke update on public.profiles        from authenticated, anon;
revoke update on public.driver_profiles from authenticated, anon;
grant  update (full_name, phone) on public.profiles to authenticated;
grant  update (emergency_contact_name, emergency_contact_phone, requested_vehicle)
       on public.driver_profiles to authenticated;

revoke all on public.manager_invites from anon, authenticated;
revoke insert, delete on public.profiles, public.driver_profiles,
                         public.fleet_managers, public.fleets from anon, authenticated;
