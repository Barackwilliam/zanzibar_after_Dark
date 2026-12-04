"""
Kinga ya Supabase: Supabase inafungua schema ya `public` kupitia Data API yake
(anon/authenticated keys). Django haitumii API hiyo, kwa hiyo baada ya kila
migrate tunawasha RLS bila policies na kunyang'anya ruhusa za roles hizo kwenye
kila table. Django inaunganisha kama owner wa tables, kwa hiyo haiathiriki.
Kwenye Postgres isiyo ya Supabase (dev) roles hizo hazipo na hakuna kinachofanyika.
"""

from django.db import connection

API_ROLES = ("anon", "authenticated")


def lock_down_public_schema(**kwargs) -> None:
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT rolname FROM pg_roles WHERE rolname = ANY(%s)", [list(API_ROLES)])
        roles = [row[0] for row in cursor.fetchall()]
        if not roles:
            return
        cursor.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tableowner = current_user"
        )
        tables = [row[0] for row in cursor.fetchall()]
        grantees = ", ".join(connection.ops.quote_name(r) for r in roles)
        for table in tables:
            name = connection.ops.quote_name(table)
            cursor.execute(f"ALTER TABLE public.{name} ENABLE ROW LEVEL SECURITY")
            cursor.execute(f"REVOKE ALL ON TABLE public.{name} FROM {grantees}")
        cursor.execute(f"REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {grantees}")
        cursor.execute(
            f"ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM {grantees}"
        )
