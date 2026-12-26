"""Dialect-safe SQL placeholder handling.

Every query in the codebase is written with canonical ``?`` placeholders and
``Store.run`` translates them for the active dialect. The translation is a
small scanner rather than ``str.replace`` so that a literal ``?`` inside a
string, a quoted identifier, a comment or a dollar-quoted block is left alone.

PostgreSQL also treats ``%`` as an interpolation marker whenever parameters
are supplied, so literal percent signs are doubled for that dialect.
"""


def postgres_placeholders(sql: str) -> str:
    """Return *sql* with canonical ``?`` placeholders rewritten to ``%s``."""
    out: list[str] = []

    def emit(text: str) -> None:
        out.append(text.replace("%", "%%"))

    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch in ("'", '"'):
            j = i + 1
            while j < n:
                if sql[j] == ch:
                    if j + 1 < n and sql[j + 1] == ch:
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            emit(sql[i:j])
            i = j
        elif ch == "-" and sql.startswith("--", i):
            end = sql.find("\n", i)
            end = n if end == -1 else end
            emit(sql[i:end])
            i = end
        elif ch == "/" and sql.startswith("/*", i):
            end = sql.find("*/", i + 2)
            end = n if end == -1 else end + 2
            emit(sql[i:end])
            i = end
        elif ch == "$":
            # PostgreSQL dollar-quoted string: $tag$ ... $tag$
            j = i + 1
            while j < n and (sql[j].isalnum() or sql[j] == "_"):
                j += 1
            if j < n and sql[j] == "$":
                tag = sql[i : j + 1]
                end = sql.find(tag, j + 1)
                end = n if end == -1 else end + len(tag)
                emit(sql[i:end])
                i = end
            else:
                emit(ch)
                i += 1
        elif ch == "?":
            out.append("%s")
            i += 1
        else:
            emit(ch)
            i += 1
    return "".join(out)
