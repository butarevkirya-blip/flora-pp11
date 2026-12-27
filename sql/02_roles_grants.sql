CREATE ROLE flora_admin LOGIN PASSWORD 'admin_pass';
CREATE ROLE flora_app   LOGIN PASSWORD 'app_pass';
CREATE ROLE flora_readonly LOGIN PASSWORD 'read_pass';

GRANT CONNECT ON DATABASE flora_db TO flora_app;
GRANT USAGE ON SCHEMA public TO flora_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO flora_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO flora_app;

GRANT SELECT ON v_product_catalog TO flora_app;
GRANT INSERT ON audit_log TO flora_app;
GRANT USAGE ON SEQUENCE audit_log_audit_id_seq TO flora_app;

GRANT CONNECT ON DATABASE flora_db TO flora_readonly;
GRANT USAGE ON SCHEMA public TO flora_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO flora_readonly;