-- =============================================================
-- NAC Project — PostgreSQL Schema
-- File: db/init/01-schema.sql
-- =============================================================

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id          SERIAL PRIMARY KEY,
    username    VARCHAR(64) UNIQUE NOT NULL,
    password    VARCHAR(255) NOT NULL,           -- Cleartext-Password
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Groups table
CREATE TABLE IF NOT EXISTS groups (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(64) UNIQUE NOT NULL,
    vlan_id     INTEGER NOT NULL
);

-- User-Group membership
CREATE TABLE IF NOT EXISTS user_groups (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    group_id    INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    UNIQUE (user_id, group_id)
);

-- radcheck: per-user check attributes (FreeRADIUS compatible)
CREATE TABLE IF NOT EXISTS radcheck (
    id          SERIAL PRIMARY KEY,
    username    VARCHAR(64) NOT NULL,
    attribute   VARCHAR(64) NOT NULL DEFAULT 'Cleartext-Password',
    op          VARCHAR(2)  NOT NULL DEFAULT ':=',
    value       VARCHAR(255) NOT NULL
);

-- radreply: per-user reply attributes (e.g. Tunnel-Private-Group-Id)
CREATE TABLE IF NOT EXISTS radreply (
    id          SERIAL PRIMARY KEY,
    username    VARCHAR(64) NOT NULL,
    attribute   VARCHAR(64) NOT NULL,
    op          VARCHAR(2)  NOT NULL DEFAULT '=',
    value       VARCHAR(255) NOT NULL
);

-- radusergroup: FreeRADIUS compatible group membership table
CREATE TABLE IF NOT EXISTS radusergroup (
    id          SERIAL PRIMARY KEY,
    username    VARCHAR(64) NOT NULL,
    groupname   VARCHAR(64) NOT NULL,
    priority    INTEGER NOT NULL DEFAULT 1
);

-- radgroupreply: per-group reply attributes
CREATE TABLE IF NOT EXISTS radgroupreply (
    id          SERIAL PRIMARY KEY,
    groupname   VARCHAR(64) NOT NULL,
    attribute   VARCHAR(64) NOT NULL,
    op          VARCHAR(2)  NOT NULL DEFAULT '=',
    value       VARCHAR(255) NOT NULL
);

-- radacct: accounting records
CREATE TABLE IF NOT EXISTS radacct (
    radacctid           BIGSERIAL PRIMARY KEY,
    acctsessionid       VARCHAR(64) NOT NULL,
    acctuniqueid        VARCHAR(32) NOT NULL DEFAULT '',
    username            VARCHAR(64) NOT NULL,
    nasipaddress        VARCHAR(15) NOT NULL,
    nasportid           VARCHAR(15),
    nasporttype         VARCHAR(32),
    acctstarttime       TIMESTAMPTZ,
    acctupdatetime      TIMESTAMPTZ,
    acctstoptime        TIMESTAMPTZ,
    acctinterval        INTEGER,
    acctsessiontime     INTEGER NOT NULL DEFAULT 0,
    acctauthentic       VARCHAR(32),
    connectinfo_start   VARCHAR(50),
    connectinfo_stop    VARCHAR(50),
    acctinputoctets     BIGINT NOT NULL DEFAULT 0,
    acctoutputoctets    BIGINT NOT NULL DEFAULT 0,
    calledstationid     VARCHAR(50),
    callingstationid    VARCHAR(50),
    acctterminatecause  VARCHAR(32),
    servicetype         VARCHAR(32),
    framedprotocol      VARCHAR(32),
    framedipaddress     VARCHAR(15),
    acctstatustype      VARCHAR(32)
);

-- failed_logins view helper (tracking handled via Redis; table kept for audit)
CREATE TABLE IF NOT EXISTS login_audit (
    id          BIGSERIAL PRIMARY KEY,
    username    VARCHAR(64) NOT NULL,
    success     BOOLEAN NOT NULL,
    ip_address  VARCHAR(45),
    attempted_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_radcheck_username     ON radcheck(username);
CREATE INDEX IF NOT EXISTS idx_radreply_username     ON radreply(username);
CREATE INDEX IF NOT EXISTS idx_radusergroup_username ON radusergroup(username);
CREATE INDEX IF NOT EXISTS idx_radacct_username      ON radacct(username);
CREATE INDEX IF NOT EXISTS idx_radacct_sessionid     ON radacct(acctsessionid);
CREATE INDEX IF NOT EXISTS idx_login_audit_username  ON login_audit(username);
