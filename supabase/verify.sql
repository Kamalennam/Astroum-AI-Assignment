-- Run in Supabase SQL Editor to confirm seed data (expect users = 7, nodes = 50)
SELECT 'organizations' AS tbl, COUNT(*) AS n FROM organizations
UNION ALL SELECT 'hierarchy_levels', COUNT(*) FROM hierarchy_levels
UNION ALL SELECT 'users', COUNT(*) FROM users
UNION ALL SELECT 'knowledge_nodes', COUNT(*) FROM knowledge_nodes
UNION ALL SELECT 'edges', COUNT(*) FROM edges;
