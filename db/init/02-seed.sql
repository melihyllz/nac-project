-- =============================================================
-- NAC Project — Seed Data
-- File: db/init/02-seed.sql
-- =============================================================

-- ---------------------------------------------------------------
-- Groups (VLAN mappings)
-- ---------------------------------------------------------------
INSERT INTO groups (name, vlan_id) VALUES
    ('admin',    10),
    ('employee', 20),
    ('guest',    30)
ON CONFLICT (name) DO NOTHING;

-- ---------------------------------------------------------------
-- Users
-- ---------------------------------------------------------------
INSERT INTO users (username, password, is_active) VALUES
    ('admin1',    'Admin123!', TRUE),
    ('employee1', 'Emp123!',   TRUE),
    ('guest1',    'Guest123!', TRUE)
ON CONFLICT (username) DO NOTHING;

-- ---------------------------------------------------------------
-- User-Group membership (internal)
-- ---------------------------------------------------------------
INSERT INTO user_groups (user_id, group_id)
SELECT u.id, g.id FROM users u, groups g
WHERE u.username = 'admin1'    AND g.name = 'admin'
ON CONFLICT DO NOTHING;

INSERT INTO user_groups (user_id, group_id)
SELECT u.id, g.id FROM users u, groups g
WHERE u.username = 'employee1' AND g.name = 'employee'
ON CONFLICT DO NOTHING;

INSERT INTO user_groups (user_id, group_id)
SELECT u.id, g.id FROM users u, groups g
WHERE u.username = 'guest1'    AND g.name = 'guest'
ON CONFLICT DO NOTHING;

-- ---------------------------------------------------------------
-- radcheck (FreeRADIUS: Cleartext-Password)
-- ---------------------------------------------------------------
INSERT INTO radcheck (username, attribute, op, value) VALUES
    ('admin1',    'Cleartext-Password', ':=', 'Admin123!'),
    ('employee1', 'Cleartext-Password', ':=', 'Emp123!'),
    ('guest1',    'Cleartext-Password', ':=', 'Guest123!')
ON CONFLICT DO NOTHING;

-- ---------------------------------------------------------------
-- radusergroup (FreeRADIUS group membership)
-- ---------------------------------------------------------------
INSERT INTO radusergroup (username, groupname, priority) VALUES
    ('admin1',    'admin',    1),
    ('employee1', 'employee', 1),
    ('guest1',    'guest',    1)
ON CONFLICT DO NOTHING;

-- ---------------------------------------------------------------
-- radgroupreply (VLAN attributes per group via FreeRADIUS)
-- admin    → VLAN 10
-- employee → VLAN 20
-- guest    → VLAN 30
-- ---------------------------------------------------------------
INSERT INTO radgroupreply (groupname, attribute, op, value) VALUES
    ('admin',    'Tunnel-Type',            '=', '13'),
    ('admin',    'Tunnel-Medium-Type',     '=', '6'),
    ('admin',    'Tunnel-Private-Group-Id','=', '10'),

    ('employee', 'Tunnel-Type',            '=', '13'),
    ('employee', 'Tunnel-Medium-Type',     '=', '6'),
    ('employee', 'Tunnel-Private-Group-Id','=', '20'),

    ('guest',    'Tunnel-Type',            '=', '13'),
    ('guest',    'Tunnel-Medium-Type',     '=', '6'),
    ('guest',    'Tunnel-Private-Group-Id','=', '30')
ON CONFLICT DO NOTHING;

-- ---------------------------------------------------------------
-- radreply (per-user VLAN reply attributes — backup/direct)
-- ---------------------------------------------------------------
INSERT INTO radreply (username, attribute, op, value) VALUES
    ('admin1',    'Tunnel-Type',            '=', '13'),
    ('admin1',    'Tunnel-Medium-Type',     '=', '6'),
    ('admin1',    'Tunnel-Private-Group-Id','=', '10'),

    ('employee1', 'Tunnel-Type',            '=', '13'),
    ('employee1', 'Tunnel-Medium-Type',     '=', '6'),
    ('employee1', 'Tunnel-Private-Group-Id','=', '20'),

    ('guest1',    'Tunnel-Type',            '=', '13'),
    ('guest1',    'Tunnel-Medium-Type',     '=', '6'),
    ('guest1',    'Tunnel-Private-Group-Id','=', '30')
ON CONFLICT DO NOTHING;
