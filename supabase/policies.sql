-- ============================================================
-- RLS Policies — allow API access with publishable key
-- Run AFTER schema.sql + seed.sql in Supabase SQL Editor
-- Safe to re-run (drops existing policies first)
-- ============================================================

ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE hierarchy_levels ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_nodes ENABLE ROW LEVEL SECURITY;
ALTER TABLE edges ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;

-- Organizations
DROP POLICY IF EXISTS "organizations_select" ON organizations;
DROP POLICY IF EXISTS "organizations_insert" ON organizations;
DROP POLICY IF EXISTS "organizations_update" ON organizations;
CREATE POLICY "organizations_select" ON organizations FOR SELECT USING (true);
CREATE POLICY "organizations_insert" ON organizations FOR INSERT WITH CHECK (true);
CREATE POLICY "organizations_update" ON organizations FOR UPDATE USING (true);

-- Hierarchy
DROP POLICY IF EXISTS "hierarchy_select" ON hierarchy_levels;
DROP POLICY IF EXISTS "hierarchy_insert" ON hierarchy_levels;
CREATE POLICY "hierarchy_select" ON hierarchy_levels FOR SELECT USING (true);
CREATE POLICY "hierarchy_insert" ON hierarchy_levels FOR INSERT WITH CHECK (true);

-- Knowledge nodes
DROP POLICY IF EXISTS "nodes_select" ON knowledge_nodes;
DROP POLICY IF EXISTS "nodes_insert" ON knowledge_nodes;
CREATE POLICY "nodes_select" ON knowledge_nodes FOR SELECT USING (true);
CREATE POLICY "nodes_insert" ON knowledge_nodes FOR INSERT WITH CHECK (true);

-- Edges
DROP POLICY IF EXISTS "edges_select" ON edges;
DROP POLICY IF EXISTS "edges_insert" ON edges;
CREATE POLICY "edges_select" ON edges FOR SELECT USING (true);
CREATE POLICY "edges_insert" ON edges FOR INSERT WITH CHECK (true);

-- Users
DROP POLICY IF EXISTS "users_select" ON users;
DROP POLICY IF EXISTS "users_insert" ON users;
CREATE POLICY "users_select" ON users FOR SELECT USING (true);
CREATE POLICY "users_insert" ON users FOR INSERT WITH CHECK (true);

-- Audit log
DROP POLICY IF EXISTS "audit_select" ON audit_log;
DROP POLICY IF EXISTS "audit_insert" ON audit_log;
CREATE POLICY "audit_select" ON audit_log FOR SELECT USING (true);
CREATE POLICY "audit_insert" ON audit_log FOR INSERT WITH CHECK (true);

-- ============================================================
-- GRANTS — required when tables were created via schema.sql
-- Without these, anon/publishable key gets 0 rows even with policies.
-- ============================================================
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO service_role;
