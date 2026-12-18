
    DECLARE

        table_count NUMBER;

    BEGIN

        -- テーブルの存在を確認
        SELECT COUNT(*)
        INTO table_count
        FROM user_tables
        WHERE table_name = 'CATEGORY_NODES';

        -- テーブルが存在する場合のみ実行（FK の逆順に落とす）

        IF table_count = 1 THEN

            EXECUTE IMMEDIATE '
            DROP TABLE category_closure
            ';

            EXECUTE IMMEDIATE '
            DROP TABLE table_category
            ';

            EXECUTE IMMEDIATE '
            DROP TABLE category_nodes
            ';

        END IF;

    END;

    BEGIN
        EXECUTE IMMEDIATE 'CREATE TABLE taglist (tag_name VARCHAR2(255) NOT NULL)';
    EXCEPTION WHEN OTHERS THEN
        IF SQLCODE != -955 THEN RAISE; END IF;
    END;
    /
    BEGIN
        EXECUTE IMMEDIATE 'CREATE TABLE table_tag (statdispid VARCHAR2(255) NOT NULL, tag_name VARCHAR2(255) NOT NULL)';
    EXCEPTION WHEN OTHERS THEN
        IF SQLCODE != -955 THEN RAISE; END IF;
    END;
    /
