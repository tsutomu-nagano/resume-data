"""STATISTICS_NAME_SPEC の提供分類を階層ノード化する（v2）。

入力: Tables データ（statcode, STATDISPID,
      STATISTICS_NAME_SPEC.TABULATION_CATEGORY,
      STATISTICS_NAME_SPEC.TABULATION_SUB_CATEGORY1..5 を含む DataFrame）
出力:
  category_nodes: id, statcode, category_level, name, parent_id, path
  table_category: STATDISPID, category_node_id（末端ノード）
  category_closure: ancestor_id, descendant_id, depth（子孫検索用）

ノードの同一性は (statcode, パス全体)。名前は原文のまま保持する。
id はパスから決定的に生成するので、日次再実行でも同じ id になる。

v1 からの変更:
- 列名 level -> category_level
  （Oracle で "level" と引用符付き小文字で作ると、insert_from_df が
    生成する引用符なしの LEVEL と一致せず ORA-00904 になるため）
- 途中の階層が空の行は、空の位置で打ち切る（詰めると階層がずれるため）。
  打ち切った行数・分類が全て空の行数・同一 STATDISPID に複数の
  末端ノードが付いた件数は print で知らせる。
- statcode は文字列化して 8 桁ゼロ埋めする。
"""
import hashlib

import pandas as pd

CATEGORY_COLS = ["STATISTICS_NAME_SPEC.TABULATION_CATEGORY"] + [
    f"STATISTICS_NAME_SPEC.TABULATION_SUB_CATEGORY{i}" for i in range(1, 6)
]


def _node_id(statcode: str, path: tuple) -> str:
    key = statcode + "\x1f" + "\x1f".join(path)
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def build_category_hierarchy(tables: pd.DataFrame):
    cols = [c for c in CATEGORY_COLS if c in tables.columns]
    df = tables[["statcode", "STATDISPID"] + cols].drop_duplicates()

    nodes = {}
    links = []
    truncated = 0
    empty = 0
    for row in df.itertuples(index=False):
        statcode = str(row[0]).zfill(8)
        statdispid = str(row[1])
        values = []
        for v in row[2:]:
            if isinstance(v, str) and v.strip() != "":
                values.append(v)
            else:
                break
        if len(values) < sum(
            1 for v in row[2:] if isinstance(v, str) and v.strip() != ""
        ):
            truncated += 1
        if not values:
            empty += 1
            continue
        parent_id = None
        for level, name in enumerate(values, start=1):
            path = tuple(values[:level])
            nid = _node_id(statcode, path)
            if nid not in nodes:
                nodes[nid] = {
                    "id": nid,
                    "statcode": statcode,
                    "category_level": level,
                    "name": name,
                    "parent_id": parent_id,
                    "path": " > ".join(path),
                }
            parent_id = nid
        links.append({"STATDISPID": statdispid, "category_node_id": parent_id})

    if truncated:
        print(f"category_hierarchy: 途中の階層が空で打ち切った行 {truncated} 件")
    if empty:
        print(f"category_hierarchy: 分類が全て空で紐付けなかった行 {empty} 件")

    nodes_df = pd.DataFrame(
        nodes.values(),
        columns=["id", "statcode", "category_level", "name", "parent_id", "path"],
    ).sort_values(["statcode", "category_level", "path"])
    # ルートの parent_id は空文字にする。pandas は None を NaN に
    # 正規化してしまい、insert_from_df が NaN(float) をそのまま渡すと
    # Oracle 側で落ちる。Oracle では空文字 = NULL なので FK は通る。
    nodes_df["parent_id"] = nodes_df["parent_id"].fillna("")

    links_df = pd.DataFrame(links, columns=["STATDISPID", "category_node_id"])
    links_df = links_df.drop_duplicates()
    conflict = links_df[links_df.duplicated("STATDISPID", keep=False)]
    if len(conflict) > 0:
        print(
            "category_hierarchy: 同一 STATDISPID に複数の末端ノードが付いたため"
            f"先頭のみ残した表 {conflict['STATDISPID'].nunique()} 件"
            f"（例: {sorted(conflict['STATDISPID'].unique())[:5]}）"
        )
        links_df = links_df.drop_duplicates("STATDISPID", keep="first")

    # closure: 祖先-子孫の全ペア。Hasura で「配下の統計表」を1クエリで取るため。
    by_id = {n["id"]: n for n in nodes.values()}
    closure = []
    for n in nodes.values():
        cur, depth = n, 0
        while cur is not None:
            closure.append(
                {"ancestor_id": cur["id"], "descendant_id": n["id"], "depth": depth}
            )
            cur = by_id.get(cur["parent_id"]) if cur["parent_id"] else None
            depth += 1
    closure_df = pd.DataFrame(
        closure, columns=["ancestor_id", "descendant_id", "depth"]
    ).drop_duplicates()

    return nodes_df, links_df, closure_df
