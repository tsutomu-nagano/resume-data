
    DECLARE

        table_count NUMBER;

    BEGIN

        -- テーブルの存在を確認
        SELECT COUNT(*)
        INTO table_count
        FROM user_tables
        WHERE table_name = 'CATEGORY_NODES';

        -- テーブルが存在しない場合のみ実行

        IF table_count = 0 THEN

            EXECUTE IMMEDIATE '
            CREATE TABLE category_nodes (
                id VARCHAR2(16) PRIMARY KEY,
                statcode VARCHAR2(8) NOT NULL REFERENCES statlist(statcode),
                category_level NUMBER(1) NOT NULL,
                name VARCHAR2(1000) NOT NULL,
                parent_id VARCHAR2(16) REFERENCES category_nodes(id),
                path VARCHAR2(4000) NOT NULL
            )
            ';

            EXECUTE IMMEDIATE '
            CREATE INDEX idx_category_nodes_parent ON category_nodes(parent_id)
            ';

            EXECUTE IMMEDIATE '
            CREATE INDEX idx_category_nodes_statcode ON category_nodes(statcode, category_level)
            ';

            EXECUTE IMMEDIATE '
            CREATE TABLE table_category (
                statdispid VARCHAR2(255) PRIMARY KEY REFERENCES tablelist(statdispid),
                category_node_id VARCHAR2(16) NOT NULL REFERENCES category_nodes(id)
            )
            ';

            EXECUTE IMMEDIATE '
            CREATE INDEX idx_table_category_node ON table_category(category_node_id)
            ';

            EXECUTE IMMEDIATE '
            CREATE TABLE category_closure (
                ancestor_id VARCHAR2(16) NOT NULL REFERENCES category_nodes(id),
                descendant_id VARCHAR2(16) NOT NULL REFERENCES category_nodes(id),
                depth NUMBER(1) NOT NULL,
                PRIMARY KEY (ancestor_id, descendant_id)
            )
            ';

            EXECUTE IMMEDIATE '
            CREATE INDEX idx_category_closure_desc ON category_closure(descendant_id)
            ';

        END IF;

    END;

    -- taglist / table_tag は階層テーブルに置き換えるため廃止
    BEGIN
        EXECUTE IMMEDIATE 'DROP TABLE table_tag';
    EXCEPTION WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
    END;
    /
    BEGIN
        EXECUTE IMMEDIATE 'DROP TABLE taglist';
    EXCEPTION WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
    END;
    /
