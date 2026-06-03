-- ============================================================
-- ONE-SHOT FIX: API sees 0 rows but SQL Editor shows data
-- Run this entire file in Supabase SQL Editor, then restart backend.
-- ============================================================

-- 1) RLS policies (open read for demo API)
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE hierarchy_levels ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_nodes ENABLE ROW LEVEL SECURITY;
ALTER TABLE edges ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "organizations_select" ON organizations;
CREATE POLICY "organizations_select" ON organizations FOR SELECT TO anon, authenticated, service_role USING (true);

DROP POLICY IF EXISTS "hierarchy_select" ON hierarchy_levels;
CREATE POLICY "hierarchy_select" ON hierarchy_levels FOR SELECT TO anon, authenticated, service_role USING (true);

DROP POLICY IF EXISTS "nodes_select" ON knowledge_nodes;
CREATE POLICY "nodes_select" ON knowledge_nodes FOR SELECT TO anon, authenticated, service_role USING (true);

DROP POLICY IF EXISTS "edges_select" ON edges;
CREATE POLICY "edges_select" ON edges FOR SELECT TO anon, authenticated, service_role USING (true);

DROP POLICY IF EXISTS "users_select" ON users;
CREATE POLICY "users_select" ON users FOR SELECT TO anon, authenticated, service_role USING (true);

DROP POLICY IF EXISTS "users_insert" ON users;
CREATE POLICY "users_insert" ON users FOR INSERT TO anon, authenticated, service_role WITH CHECK (true);

DROP POLICY IF EXISTS "organizations_insert" ON organizations;
CREATE POLICY "organizations_insert" ON organizations FOR INSERT TO anon, authenticated, service_role WITH CHECK (true);

DROP POLICY IF EXISTS "hierarchy_insert" ON hierarchy_levels;
CREATE POLICY "hierarchy_insert" ON hierarchy_levels FOR INSERT TO anon, authenticated, service_role WITH CHECK (true);

DROP POLICY IF EXISTS "nodes_insert" ON knowledge_nodes;
CREATE POLICY "nodes_insert" ON knowledge_nodes FOR INSERT TO anon, authenticated, service_role WITH CHECK (true);

DROP POLICY IF EXISTS "edges_insert" ON edges;
CREATE POLICY "edges_insert" ON edges FOR INSERT TO anon, authenticated, service_role WITH CHECK (true);

-- 2) Table grants (often missing when schema.sql created tables manually)
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO service_role;

-- 3) Verify (should return counts > 0)
SELECT 'users' AS tbl, COUNT(*)::int AS n FROM users
UNION ALL SELECT 'knowledge_nodes', COUNT(*)::int FROM knowledge_nodes
UNION ALL SELECT 'hierarchy_levels', COUNT(*)::int FROM hierarchy_levels
UNION ALL SELECT 'organizations', COUNT(*)::int FROM organizations;
