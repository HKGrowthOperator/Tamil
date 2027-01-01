"""Eine Datenbankverbindung, viele Threads: dieselbe Abfrage zur selben Zeit darf nie scheitern. Kein Netz."""
from concurrent.futures import ThreadPoolExecutor

from news_radar.store import Store


def test_gleiche_abfrage_aus_vielen_threads(tmp_path):
    with Store(tmp_path / "r.db") as store:
        store._write("CREATE TABLE t (k INTEGER PRIMARY KEY, v TEXT)")

        def lauf(n):
            for i in range(300):
                store._write("INSERT OR REPLACE INTO t (k, v) VALUES (?,?)", (n, str(i)))
                assert store.db.execute("SELECT v FROM t WHERE k = ?", (n,)).fetchone()["v"] == str(i)
            return n

        with ThreadPoolExecutor(8) as pool:
            assert sorted(pool.map(lauf, range(8))) == list(range(8))
        cur = store.db.execute("SELECT k FROM t ORDER BY k")
        assert cur.fetchone()[0] == 0 and [r[0] for r in cur] == list(range(1, 8)) and cur.fetchone() is None
