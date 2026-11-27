# Getting Your Supabase Anon Key

The current key in your `.env` file is a `service_role` key, which should **NEVER** be exposed on the frontend as it has full admin access.

## How to Get the Correct Anon Key

1. Go to your Supabase project dashboard: https://supabase.com/dashboard
2. Navigate to: **Settings** → **API**
3. Under **Project API keys**, copy the `anon` `public` key (NOT the `service_role` key)

## Update Your Frontend .env

Edit `frontend/.env` and replace the `VITE_SUPABASE_ANON_KEY` with your anon key:

```env
VITE_SUPABASE_URL=https://ppoytoilfnnzsrjlswuw.supabase.co
VITE_SUPABASE_ANON_KEY=<your-anon-key-here>
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## Creating a Test User

Since we removed the bypass login, you'll need to create a user in Supabase:

1. Go to **Authentication** → **Users** in your Supabase dashboard
2. Click **Add user** → **Create new user**
3. Enter email and password (e.g., `ops@override.local`)
4. After creating the user, you'll need to create a profile record:

```sql
INSERT INTO profiles (id, full_name, role)
VALUES (
  '<user-uuid-from-auth>',
  'Operations Manager',
  'operations_manager'
);
```

## Security Note

The `anon` key is safe to expose in frontend code because it respects Row Level Security (RLS) policies. The `service_role` key bypasses RLS and should only be used on the backend.
