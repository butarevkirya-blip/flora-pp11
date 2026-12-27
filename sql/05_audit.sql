CREATE TABLE audit_log (
    audit_id    SERIAL PRIMARY KEY,
    table_name  VARCHAR(100) NOT NULL,
    operation   VARCHAR(10)  NOT NULL,
    record_id   INTEGER,
    old_data    JSONB,
    new_data    JSONB,
    changed_by  VARCHAR(100) DEFAULT current_user,
    changed_at  TIMESTAMP DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION audit_stock_change()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO audit_log (table_name, operation, record_id, old_data, new_data)
    VALUES (
        TG_TABLE_NAME,
        TG_OP,
        COALESCE(NEW.stock_id, OLD.stock_id),
        to_jsonb(OLD),
        to_jsonb(NEW)
    );
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_stock
AFTER INSERT OR UPDATE OR DELETE ON stock_items
FOR EACH ROW EXECUTE FUNCTION audit_stock_change();