# TruckGuard AI – Phase 2 setup (authentication & roles)

## 1. Create the Supabase project
1. Go to supabase.com, create a project, and wait for it to finish provisioning.
2. **SQL Editor** → paste all of `supabase/migrations/001_auth_roles.sql` → Run.
3. **Authentication → Providers → Email**: keep *Confirm email* ON (email verification).
4. **Authentication → URL Configuration**: set *Site URL* to where the app runs
   (`http://localhost:8501` while developing, your HTTPS URL when deployed).

## 2. Connect the app
Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in
**Project Settings → API**: the Project URL and the **anon public** key.
Never use the `service_role` key in this app.

## 3. Create your first fleet and invite a manager (admin step)
Fleet managers cannot self-register. In the SQL Editor:

```sql
insert into public.fleets (fleet_code, company_name) values ('FLEET-001', 'Your Company');

insert into public.manager_invites (email, fleet_id)
select 'manager@yourcompany.co.za', id from public.fleets where fleet_code = 'FLEET-001';
```
The manager then registers on the **Fleet Manager → Create account** tab using
that exact email.

## 4. Run
```
pip install -r requirements.txt
streamlit run app.py
```
No Supabase yet? Add `truckguard_demo = "true"` to secrets to use the clearly
labelled demo mode (simulated data, no real login).

## Tests
`pip install pytest` then `python -m pytest tests/test_auth_phase2.py -q`
