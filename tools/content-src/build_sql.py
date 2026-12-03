"""Пересобирает раздел SQL: учебную базу (Sql/database.json) и модули (Sql/NN-slug.json).

    python3 build_sql.py
"""
import sql_db
import sqlfw
import s01_03, s04_06, s07_09, s10_11  # noqa: F401  (модули регистрируются при импорте)

if __name__ == '__main__':
    sql_db.main()
    sqlfw.write_all()
