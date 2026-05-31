-- ============================================================
-- RLS Policies — allow API access with anon/publishable key
-- Run AFTER schema.sql in Supabase SQL Editor
-- ============================================================

ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE hierarchy_levels ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_nodes ENABLE ROW LEVEL SECURITY;
ALTER TABLE edges ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;

-- Organizations
CREATE POLICY "organizations_select" ON organizations FOR SELECT USING (true);
CREATE POLICY "organizations_insert" ON organizations FOR INSERT WITH CHECK (true);
CREATE POLICY "organizations_update" ON organizations FOR UPDATE USING (true);

-- Hierarchy
CREATE POLICY "hierarchy_select" ON hierarchy_levels FOR SELECT USING (true);
CREATE POLICY "hierarchy_insert" ON hierarchy_levels FOR INSERT WITH CHECK (true);

-- Knowledge nodes
CREATE POLICY "nodes_select" ON knowledge_nodes FOR SELECT USING (true);
CREATE POLICY "nodes_insert" ON knowledge_nodes FOR INSERT WITH CHECK (true);

-- Edges
CREATE POLICY "edges_select" ON edges FOR SELECT USING (true);
CREATE POLICY "edges_insert" ON edges FOR INSERT WITH CHECK (true);

-- Users
CREATE POLICY "users_select" ON users FOR SELECT USING (true);
CREATE POLICY "users_insert" ON users FOR INSERT WITH CHECK (true);

-- Audit log
CREATE POLICY "audit_select" ON audit_log FOR SELECT USING (true);
CREATE POLICY "audit_insert" ON audit_log FOR INSERT WITH CHECK (true);
