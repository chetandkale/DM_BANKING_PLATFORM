# Integration tests

Need live services; excluded from the default `pytest` run (`testpaths` = `tests/unit` + this
folder is collected but empty of tests by default). Run with `make test-integration`
after `docker compose up -d mysql`.
