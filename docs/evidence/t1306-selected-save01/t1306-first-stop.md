# T1306 first preflight stop

Root preparation compared the reported query.sql file SHA (including its final newline) with SHA of the SQL string (without newline), triggering AssertionError at stdin line5 before expectation/pins creation. No credentials, SQL, game or lease was reached. The following --check stopped at missing var/t1306-proof-pins.json; original traceback remains var/t1306-preflight01.log. Exact tool-result first error: Traceback (most recent call last): File "<stdin>", line 5, in <module>; AssertionError.

query.sql file SHA42c288c1ceeac8326ebf6f15e006a399daa2a9ae8851c5fc198ff84f6c08057e; actual QUERY string SHA34c873166c4d84fa7e9219227b9685b6bc71609a59b57c0b4720b0d12e291963. matcher source SHA unchanged. Corrected preparation separately checks file and string identity; no query content or acceptance rule changed.
