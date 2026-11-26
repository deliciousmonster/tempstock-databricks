# Reader probe, 2026-11-25 5:20 pm MST

Bootstrap at e12df7d on dev, exit 0: reader ran (SELECT on the eight v_ui_* views), live ran, readercheck done. Then, as weather-signal-reader via `python -m weather_signal.deploy.reader sql --warehouse-id 5614ef5d495acf76`:

    == CREATE TABLE workspace.dev_app.reader_write_probe AS SELECT 1 AS x
    {"statement": "CREATE TABLE workspace.dev_app.reader_write_probe AS SELECT 1 AS x", "state": "FAILED", "error_code": "BAD_REQUEST", "message": "PERMISSION_DENIED: Principal 'weather-signal-reader' doe
    rc 0
    == SELECT count(*) FROM workspace.dev_app.v_ui_outlook
    {"statement": "SELECT count(*) FROM workspace.dev_app.v_ui_outlook", "state": "SUCCEEDED", "error_code": null, "message": null}
    rc 0
    

The write is refused (PERMISSION_DENIED) and the view read succeeds. The workspace.default probe was not run (owner's call).
