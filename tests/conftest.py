def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "characterization: pins current behaviour that upstream may change on purpose",
    )
